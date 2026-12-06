# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Plan-work-verify harness running three specialized agent roles per task.

1. The planner inspects the task's files and writes a plan describing each
   deliverable, its path and format, and how to verify it.
2. The worker executes the task using the plan; its answer becomes the final
   message.
3. The verifier starts with a fresh conversation containing only the task, the
   plan, and the worker's summary. It inspects the deliverables and replies
   `PASS` or lists specific gaps, which are sent back to the worker for up to
   `MAX_FIX_ROUNDS` rounds while sufficient time remains.

The planner and verifier receive only `bash` and `read_file` and are instructed
not to modify any files.
"""

import asyncio
import base64
import hashlib
import json
import os
import re
import zipfile

import openai
import taskbridge

import docdigest
import selfcheck

MODEL = os.environ["MODEL_NAME"]
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# a fix round wraps up this long before the time limit, and a wrap-up call may
# take as long
WRAP_UP_SEC = 240
# Runs a fix round when the reviewer's verdict lands with less than a wrap-up's
# worth of time left, instead of finalising with the named defect unfixed.
# Survey of 63 graded runs: 10 end on an unaddressed verdict; dev28b lost its
# last 200 s this way. Opt-in until it is measured on both sides.
LATE_FIX = os.environ.get("PLE_LATE_FIX") == "1"
WRAP_UP = {
    "role": "user",
    "content": "Time is up for this step. Stop and reply with your answer.",
}
# Runs that spend the whole budget reading and never write the named file score
# exactly zero: dev10-dev15 on the data-center task burned 0.05-2.6 M tokens and
# delivered nothing. So the worker is told, once, part-way through, to write what
# it has before doing any more research.
DRAFT_SHARE = 0.55
DRAFT = {
    "role": "user",
    "content": (
        "Half your time is gone. Before any further research, write a complete"
        " first version of every deliverable the task names, at its exact path,"
        " using what you already have — a written file scores, an unwritten one"
        " scores zero — then spend the remaining time improving it."
    ),
}
RESULT_CHARS = 20_000  # a longer tool result loses its middle
# Seconds between retries once the SDK's own quick retries are exhausted.
RETRY_WAITS = (5, 15, 30, 60, 120)

# Longest gap between two answered calls observed across the dev-set runs is
# 241 s; a call that has not answered in 420 s is a dropped or wedged request,
# not a slow one. Capping it there costs a retry, where leaving it to the
# task's remaining time once cost a whole run (48k tokens of a 2,400 s budget
# sat in one stalled call until the wall clock ended the task).
# How endpoints word a 400 saying the conversation no longer fits the context
# window: Claude, OpenAI and vLLM, Gemini, xAI.
CONTEXT_FULL = re.compile(
    r"context.?(length|window)|prompt is too long|maximum prompt length"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
CUT_KEEP = 1000  # characters a tool result keeps once the context is full
# A prompt is billed on every call, so a stale tool result is paid for again and
# again: pilot2-a spent 11.18 M input tokens over 149 calls, most of it re-sending
# listing and page dumps. Past TRIM_CHARS the oldest tool results are cut to
# TRIM_KEEP before the call, newest TRIM_FRESH untouched. 0 turns it off.
# Off by default, and it stays that way: on the same memo task the trim arm
# spent 9.70 M input tokens against 8.88 M for the untrimmed arm and scored
# 0.615 against 0.808. Rewriting the middle of the transcript moves the prefix
# the provider had cached, and a cached prompt token costs about a tenth of a
# fresh one, so 3.42 M tokens came back uncached against 0.63 M without it.
# Cutting context is only a saving against a provider that does not cache.
TRIM_CHARS = int(os.environ.get("PLE_TRIM_CHARS", "0"))  # 0 = off; see below
TRIM_KEEP = 600
TRIM_FRESH = 6
# times in a row an empty or cut-off reply gets a "continue" before the run
# stops
MAX_NUDGES = 3
# A call cut off at CALL_SEC that is re-sent unchanged wedges the same way: dev18
# and dev19 each lost their last 20 minutes to one such request. After two
# stalls the next call is told to answer briefly and thinks less literally; on
# the third the step ends instead of spending the rest of the budget on it.
STALL = {
    "role": "user",
    "content": (
        "Your last replies produced no answer before the call limit. Answer"
        " with at most 400 words and at most one tool call; do not restate the"
        " plan, do not write a long file in one reply."
    ),
}
MAX_STALLS = 3
STALL_OUT = 6000  # output cap for the call after two stalls
# A reply that spends its whole budget on reasoning comes back with no text at
# all: on this gateway a hard question at reasoning_effort=max returned 8,192
# reasoning tokens and zero characters of answer, twice, 199 s and 545 s apart.
# "Continue" is useless there, so ask for a direct answer with less reasoning.
DIRECT = {
    "role": "user",
    "content": (
        "Your last reply contained no text at all. Do not deliberate: answer"
        " in at most 150 words and make at most one tool call."
    ),
}
# lower it for a small context window
MAX_OUTPUT_TOKENS = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
# Ceiling on one model call; see the note above RETRY_WAITS.
CALL_SEC = int(os.environ.get("PLE_CALL_SEC", "420"))
# Asked of the planner when its plan carried no contract section.
ASK_CONTRACT = (
    "Your plan has no \"## Contract\" section. Reply with the contract alone:"
    " one numbered line per explicit requirement the task states, \"R1: ...\""
    " style, each in the task's own terms -- every deliverable part, format"
    " rule, required statement and disposition the task asks for, plus one line"
    " requiring that for every value the conclusion depends on the deliverable"
    " names each record document that states it and reconciles any difference"
    " between them. Nothing else: no plan, no preamble."
)
# Claude caches a prompt prefix only when marked with cache_control. Each call
# marks the system prompt and the latest message (using 2 of Claude's 4 cache
# breakpoints) so each turn reads the prior conversation from cache. Other
# providers cache automatically without markers.
CACHE_MARK = "claude" in MODEL.lower()
# the planner wraps up once it has used this share of the task's time
PLAN_SHARE = 0.1
# the worker wraps up when this share is left, to keep time for checking and
# fixing
CHECK_SHARE = 0.25
# a check or a fix round starts only with this long to work before its own
# wrap-up
MIN_STEP_SEC = 120
# repair rounds are capped by time as well as by count: the count is the default
# and the environment can raise it for an A/B, the clock always wins
MAX_FIX_ROUNDS = int(os.environ.get("PLE_FIX_ROUNDS") or 2)
# deliverable extensions whose text the self-check can read; a model, a
# workbook of raw numbers or a script is out of scope by construction
DOCUMENT_EXT = (".docx", ".pdf", ".doc", ".md", ".txt", ".rtf", ".eml", ".csv",
                ".xlsx", ".xls")

# The evaluator sets OPENAI_BASE_URL and OPENAI_API_KEY for every model.
# The SDK handles quick retries; recover() handles longer backoffs. Because
# calls are non-streaming, a max-effort response can take over 15 minutes
# before any bytes arrive, so the timeout matches the egress proxy's 30-minute
# idle limit.
client = openai.AsyncOpenAI(max_retries=5, timeout=1800)

PLANNER = """You plan an engineering task that another engineer will carry out in a Linux container with no internet \
access. Inspect the task's files with your tools (bash starts in {workdir}), but do not create or change any file. \
Then reply with the plan: each deliverable with its exact path and format, what it must contain, the data and method \
to use, and how to check it. End the plan with a section headed "## Contract": one numbered line per explicit \
requirement the task states ("R1: ..."), in the task's own terms -- every deliverable part, format rule, required \
statement and disposition the task asks for. List only requirements the task actually states. Engineering requirements \
that any competent reviewer would hold the work to belong too: in particular one line requiring that, for every value \
the conclusion depends on, the deliverable gives each record document that states it and reconciles any difference \
between them (which governs, and by how much)."""

# Diagnostic arm (PLE_BIAS_CHECK=1), default off. The four criteria the memo
# task missed in every arm were not missing paperwork: the deliverable withdrew
# a claim but never said which way the substitute exposure biases the result, or
# how far the finding carries. Asking the planner for that line is the cheapest
# generic test of whether the failure is missing reasoning or missing structure.
PLANNER_BIAS_EXTRA = """

Also include one line requiring that, wherever the work rests on a standard, method, exposure or scenario \
different from the one the task's own conclusion is stated against, the deliverable says which way that \
substitution biases the result (over- or under-predicts, and on which side of safety) and how far the \
finding may be carried before it stops holding."""


# Diagnostic arm (PLE_RECORD_CHECK=1), default off. The compaction task's rubric
# asks, six times, whether the record in the files settles the determination it
# needs -- and the agent never once said a required result was absent, so 87 of
# 108 points were unreachable in four runs. This asks the planner for the line
# that would have made those statements obligatory, in the task's own terms.
PLANNER_RECORD_EXTRA = """

Also include one line requiring that, for every determination, acceptance or finding the task asks for, the deliverable \
states whether the record in the task's files actually settles it: name the document that supplies each needed result, \
and where the record does not supply one -- a test not performed, a report missing, a source that differs from the one \
specified -- say so plainly as the finding, rather than filling the gap with an assumption."""


def planner_prompt():
  prompt = PLANNER
  if os.environ.get("PLE_BIAS_CHECK", "0") == "1":
    prompt += PLANNER_BIAS_EXTRA
  if os.environ.get("PLE_RECORD_CHECK", "0") == "1":
    prompt += PLANNER_RECORD_EXTRA
  return prompt

# An arm, not a shipped prompt. The compaction family loses the same 87 of 108
# points across six runs, and a planner line telling the model to audit the
# record changed nothing (0.157): the reading is done before the verifier is
# asked, and a summary that reads complete is enough to earn PASS. This arm
# makes the verifier demand the line, not the impression. Off unless
# PLE_VERIFIER_EVIDENCE=1.
VERIFIER_EVIDENCE = """

For every determination, acceptance or finding the task asks for, quote the line in the files that settles it -- the file, and the sentence itself -- before you accept it. Where the record has no such line (a test not performed, a report missing, a source different from the one the task specifies), the deliverable must report that absence as its finding; if it reports the matter settled anyway, that is a gap: name it and the criterion it breaks. A summary that reads complete is not evidence."""


def verifier_prompt():
  prompt = VERIFIER
  if os.environ.get("PLE_VERIFIER_EVIDENCE", "0") == "1":
    prompt += VERIFIER_EVIDENCE
  return prompt

WORKER = """You are an expert engineer working on a task in a Linux container with no internet access. Your tools \
act inside it, and bash starts in {workdir}. A plan for the task follows it; use it, and correct it where the files \
show it is wrong. The project files are listed with the task: search_docs returns matching passages and digest_doc a \
compact view of one file, so read whole documents only when every line matters. When the task asks for an IFC model, write a rough but complete model.ifc early -- inside the first quarter of your budget -- and run check_ifc on it at once, before polishing anything else: schema and geometry are gates, and a road crossing a building footprint, an element outside the storey it belongs to, or a missing site file zeroes the whole score however good the rest is. It tests the contract the task ships (schema, units, site/building/storey \
structure, property sets, tessellation, footprint overlap, roads through buildings, and the program's own area / aspect / GFA numbers) and names every rule you broke, in the grader's own words. Compute with code, not by hand. Write \
each deliverable exactly where and in the format the task asks, then open it again to check it. Write a long file in parts -- create it with the first part, then append the rest a few hundred lines at a time -- rather than in one reply, which a slow call can cut off and lose. When the task ships \
its own checker -- an oracle client, a validator, a scoring script -- that is the only legitimate feedback on a model \
you build: run it as documented, inside the call budget it states, and repair every item it names before you finish. \
The plan ends with \
a numbered contract: every one of its items must be satisfied by the deliverable, and your closing summary must answer \
each as "Rn: where it is satisfied" (or "Rn: not applicable because ..."). When you are done, \
reply without calling a tool: a short summary of each deliverable, where it is, and the key results."""

VERIFIER = """You check an engineer's work on a task in a Linux container. You get the task, the plan, and the \
engineer's summary of what was delivered. Open every deliverable with your tools (bash starts in {workdir}) and check \
it against the task: the path, the format, every part the task asks for, and the key numbers, recomputed -- \
including, for any value stated in more than one document, whether the deliverable reconciles the versions and says \
which one governs. When the \
task carries a contract (numbered requirements), check every one of them against the files and name the ones the \
deliverable does not satisfy, even when they look cosmetic. Do not create or change any file. If everything holds, \
reply with the single word PASS and nothing else. Otherwise reply with a numbered list of the gaps, each specific \
enough to fix."""

# An arm, not a shipped prompt: on engineers-estimate-check the memo's own
# arithmetic reconciled perfectly and it still scored 0.109, because it had
# substituted its own quantity (14 EA) for the one the schedule published (10)
# and left a schedule item out of its tables altogether. Inventions of that
# kind are invisible to a checker on the finished file, so the rule has to be
# in front of the worker while it reads. Off unless PLE_CITE=1.
CITE_RULE = """

Every number you state must be either copied from a named source -- the file, the sheet and the row or item
-- or derived by arithmetic you show in the deliverable; put the source beside the number. Where a source
publishes a quantity, a unit price or an amount, use it exactly as published, and change it only for a
reason the task itself states. Never substitute your own estimate for a published value, and when a
register, schedule or list is the spine of the job, every line of it must appear in your deliverable or be
named as out of scope with the reason."""

# The citation arm moved the memo's shape but not its score: on
# engineers-estimate-check it counted 10 manholes and still carried 14 EA,
# because it invented its own rule ("no plan dimension, so the carried quantity
# stands") and used that to overrule its own count. The quantity an extension
# belongs to is the noun its schedule line names, not the assembly around it.
# Off unless PLE_COUNT=1.
COUNT_RULE = """

When the job turns on how many of something there are, count them yourself from the source that lists them
and state the count in the deliverable, broken down by type. A schedule line is extended by the thing its
own description names -- a manhole line by manholes, a pipe line by pipe length, an inlet line by inlets --
not by the assembly the thing sits in. When your count and the carried quantity differ, show both, say
which one the line's description calls for, and extend the line by that one; the difference is a finding to
report, not a reason to keep the carried figure. Do not adopt a rule that preserves a carried quantity
(no plan dimension, quantity "as bid", conservative carry) unless the task's own documents state that
rule; where they are silent, the count you can defend governs."""

# Two arms in a row ended with nothing at the graded path while holding a full
# set of extracted numbers: dev59 stopped at its cap and dev60 wrote a post
# mortem instead of a zip ("I spent the budget on document extraction").
# Understanding is not graded; a file is. Off unless PLE_EARLY=1.
EARLY_RULE = """

Work in two passes. First pass: as soon as you know the shape of the deliverable -- the files, sheets, columns
or sections the task asks for -- write all of them at the graded path with rough or placeholder numbers. Then
read, measure and repair, re-writing those same files in place after each batch of work. A run that reads for
its whole budget and reaches the deadline with nothing written scores zero however much it understood; a rough
submission that exists is worth more than a perfect one that does not. Never leave the graded path emptier than
you found it: if you replace a file, write the replacement before you discard the old one, and keep the last
version valid at every moment you spend.
"""

RULES = (("PLE_CITE", CITE_RULE), ("PLE_COUNT", COUNT_RULE), ("PLE_EARLY", EARLY_RULE))


def worker_rules(environ=None):
  """The prompt addenda this run turns on. Empty unless a PLE_* flag is set."""
  env = os.environ if environ is None else environ
  return "".join(text for flag, text in RULES if env.get(flag) == "1")


# A plan ends with a contract: one numbered requirement per line, in the task's
# own words. Pilot 2 lost 40 of 208 points to statements the memo never made;
# naming the requirements once, up front, is the cheapest guard against that.
CONTRACT_HEAD = re.compile(r"^#{0,3}\s*(?:contract|requirements)\s*$", re.I | re.M)
CONTRACT_ITEM = re.compile(r"^\s*(?:[-*]\s*)?R(\d+)\s*[:.)\-]\s*(.+?)\s*$", re.M)


def contract_items(plan):
  """[(n, text)] from the plan's contract section, or [] if it has none."""
  head = CONTRACT_HEAD.search(plan or "")
  tail = plan[head.start():] if head else (plan or "")
  seen, out = set(), []
  for m in CONTRACT_ITEM.finditer(tail):
    n = int(m.group(1))
    if n in seen:
      continue
    seen.add(n)
    out.append((n, m.group(2).strip()))
  return out


def one_line(text, limit):
  """`text` collapsed to one line of at most `limit` characters."""
  return " ".join((text or "").split())[:limit]


def contract_block(items):
  """The contract as prompt text, or '' when the plan stated none."""
  if not items:
    return ""
  return "## Contract\n" + "\n".join(f"R{n}: {t}" for n, t in items)


def unmet_items(summary, items):
  """Contract items the summary never mentions, by number."""
  text = summary or ""
  return [(n, t) for n, t in items if not re.search(rf"\bR{n}\b", text)]


def tool(name, description, **params):
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    **params: Parameter names mapped to their JSON Schema type strings.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": {k: {"type": v} for k, v in params.items()},
              "required": list(params),
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command (120 s limit) and return its exit code and output.",
        command="string",
    ),
    tool("read_file", "Read a text file.", path="string"),
    tool(
        "write_file",
        "Create or overwrite a file; parent folders are created.",
        path="string",
        content="string",
    ),
    tool(
        "look",
        "View an image file (PNG/JPEG) as an image, for drawings, scans and"
        " rendered pages. Returns the picture to you, not text.",
        path="string",
    ),
]
SEARCH = tool(
    "search_docs",
    "Search every document in the task (PDF, Word, Excel, email, CSV, text)"
    " and return the best matching passages with their file paths. Use this"
    " instead of reading whole documents; then digest_doc the files that"
    " matter.",
    query="string",
)
DIGEST = tool(
    "digest_doc",
    "A compact digest of one document: its headings, sheets, tables and key"
    " rows, cut to a size limit. Cheaper than reading a large file whole.",
    path="string",
)
TOOLS += [SEARCH, DIGEST]
import ifccheck  # always imports: falls back to a STEP text scan

CHECK_IFC = tool(
    "check_ifc",
    "Check an IFC file against the deliverable contract the task ships:"
    " schema, exactly one project, the length unit it wants, site and"
    " building and storey aggregation, the property sets it names, whether"
    " each building's solid tessellates, and the rules that zero a site"
    " model - no two building footprints may share interior area, no"
    " DCD_Networks road may pass through a footprint, every building meets the"
    " program's minimum footprint area and aspect limit, and every storeyed"
    " building meets its minimum GFA (footprint area x storey count). Run it on"
    " your model before you finish and fix every FAIL it reports.",
    path="string",
)
TOOLS.append(CHECK_IFC)
READ_ONLY = [TOOLS[0], TOOLS[1], TOOLS[3], SEARCH, DIGEST]
SEARCH_HITS = 6
DIGEST_CHARS = 1800
MAX_INDEX_FILES = 400
MAX_INDEX_BYTES = 64 << 20
_CORPORA = {}


def clip(text):
  """Truncates `text` in the middle if it exceeds `RESULT_CHARS` characters.

  Args:
    text: Tool output string to clip.

  Returns:
    The original string if within `RESULT_CHARS`, or a middle-truncated string.
  """
  if len(text) <= RESULT_CHARS:
    return text
  half = RESULT_CHARS // 2
  return (
      f"{text[:half]}\n[... {len(text) - RESULT_CHARS} characters cut"
      f" ...]\n{text[-half:]}"
  )


def marked(messages):
  """Returns the messages a model call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control`. The stored conversation stays as it is, so each turn marks
  its own newest message.

  Args:
    messages: The conversation so far, in OpenAI chat format.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def image_part(data, path):
  """(image content part, error text) for an image file's bytes."""
  if data[:8] == b"\x89PNG\r\n\x1a\n":
    mime = "image/png"
  elif data[:3] == b"\xff\xd8\xff":
    mime = "image/jpeg"
  elif data[:6] in (b"GIF87a", b"GIF89a"):
    mime = "image/gif"
  elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
    mime = "image/webp"
  else:
    return None, f"{path} is not a PNG, JPEG, GIF or WEBP image"
  b64 = base64.b64encode(data).decode()
  return {
      "type": "image_url",
      "image_url": {"url": f"data:{mime};base64,{b64}"},
  }, None


def task_path(session, path):
  """Absolute path for a tool argument: relative paths resolve in the workdir.

  `read_file` on the bridge resolves against the harness process, not the task
  world, so a model-supplied `Firm/QA/x.pdf` would miss the file entirely.
  """
  import posixpath
  if not path.startswith("/"):
    path = posixpath.join(session.workdir, path)
  return posixpath.normpath(path)


async def corpus(session):
  """Builds (once) and returns the task's document index.

  The index holds no bytes after construction: each document is parsed into
  text chunks, so searching costs no tokens until a hit is rendered. Building
  it reads the files through the same session the agent uses; `output/` and
  dot-directories are skipped so the agent never searches its own writing.

  Args:
    session: Active `taskbridge.Session` for the task.

  Returns:
    A `docdigest.Corpus`, or None when the file listing failed.
  """
  if session.workdir in _CORPORA:
    return _CORPORA[session.workdir]
  if os.environ.get("PLE_DOC_INDEX", "1") == "0":
    # Diagnostic arm only: an empty corpus reproduces the pre-index harness
    # (tools present, nothing to search). Default stays ON.
    built = docdigest.Corpus([])
    _CORPORA[session.workdir] = built
    await session.log("doc index: disabled by PLE_DOC_INDEX=0")
    return built
  try:
    listing = await session.exec(
        "find . -type f -not -path './output/*' -not -path './.*'"
        f" -size -{(8 << 20) // 1024}k -printf '%s\\t%p\\n' 2>/dev/null"
        f" | sort -k2 | head -{MAX_INDEX_FILES}"
    )
  except taskbridge.TaskError:
    return None
  files, total = [], 0
  for line in listing["output"].splitlines():
    size, _, path = line.partition("\t")
    if not size.strip().isdigit():
      continue
    size = int(size)
    if total + size > MAX_INDEX_BYTES:
      break
    total += size
    if docdigest.suffix(path) in docdigest.IMAGE_SUFFIXES:
      files.append((path, b""))  # recorded by name only; read with `look`
      continue
    try:
      files.append((path, await session.read_file(task_path(session, path))))
    except taskbridge.TaskError:
      continue
  built = docdigest.Corpus(files)
  _CORPORA[session.workdir] = built
  await session.log(
      f"doc index: {len(built.files)} files, {len(built)} chunks,"
      f" {total} bytes"
  )
  return built


async def run_tool(session, fn):
  """Executes a single tool call in the task container and returns its output.

  Rewrites `fn["arguments"]` as canonical JSON (or `"{}"` if invalid) so the
  conversation history remains valid for strict endpoints. Any tool failure is
  returned as an error string for the model.

  Args:
    session: Active `taskbridge.Session` connected to the task container.
    fn: Function-call dictionary containing `name` and `arguments`.

  Returns:
    A `(text, image)` pair: the clipped tool output (or error string) and, for
    `look`, an OpenAI image content part to attach after the tool results.
  """
  name = fn["name"]
  try:
    args = json.loads(fn["arguments"] or "{}")
    if not isinstance(args, dict):
      raise TypeError("not a JSON object")
    fn["arguments"] = json.dumps(args, allow_nan=False)
  except (TypeError, ValueError) as exc:
    fn["arguments"] = "{}"
    return (
        f"error: the arguments are not a JSON object ({exc}); send the call"
        " again"
    ), None
  try:
    if name == "bash":
      result = await session.exec(args["command"])
      return clip(f"exit code {result['exit_code']}\n{result['output']}"), None
    if name == "read_file":
      return clip(
          (await session.read_file(args["path"])).decode("utf-8", "replace")
      ), None
    if name == "write_file":
      return (
          f"wrote {await session.write_file(args['path'], args['content'])}"
          f" bytes to {args['path']}"
      ), None
    if name == "look":
      path = args["path"]
      data = await session.read_file(task_path(session, path))
      if len(data) > 8 << 20:
        return (
            f"error: {path} is {len(data)} bytes; make a smaller copy with"
            " bash (e.g. downscale with PIL or ImageMagick) and look at that"
        ), None
      part, error = image_part(data, path)
      if error:
        return f"error: {error}", None
      return f"the image {path} is attached below", part
    if name == "check_ifc":
      path = args["path"]
      data = await session.read_file(task_path(session, path))
      return clip(ifccheck.check(path, data)), None
    if name in ("search_docs", "digest_doc"):
      if name == "digest_doc":
        path = args["path"]
        data = await session.read_file(task_path(session, path))
        return clip(docdigest.digest(path, data, DIGEST_CHARS)), None
      index = await corpus(session)
      if index is None:
        return "error: could not index the task files; use bash instead", None
      hits = index.search(args["query"], SEARCH_HITS)
      return clip(docdigest.render_hits(hits, len(index))), None
    return f"error: there is no tool named {name}", None
  # ValueError: content with an unpaired surrogate
  except (taskbridge.TaskError, KeyError, ValueError) as exc:
    return f"error: {type(exc).__name__}: {exc}", None


async def recover(session, messages, exc, waits, until):
  """Handles a failed model call and returns whether to retry.

  On a 400 context-overflow error, shortens the oldest tool results. On a rate
  limit, server error, or connection drop, sleeps for the next interval in
  `RETRY_WAITS` (capped at the step's wrap-up deadline). Errors are logged
  rather than added to the conversation.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, shortened in place when the context is full.
    exc: The `openai.APIError` the call raised.
    waits: Iterator over the remaining intervals in `RETRY_WAITS`.
    until: Seconds before the time limit at which the step wraps up.

  Returns:
    `True` to retry the call, `False` to re-raise.
  """
  status = getattr(exc, "status_code", None)  # None: no HTTP answer
  if status == 400 and CONTEXT_FULL.search(str(exc)):
    return await shorten(session, messages)
  wait = next(waits, None)
  if wait is None or not (
      status is None or status in (408, 409, 429) or status >= 500
  ):
    return False
  left = session.time_left()
  if left is not None and left > until:
    wait = min(wait, left - until)
  await session.log(
      f"model call failed ({str(exc)[:200]}); again in {wait:.0f} s"
  )
  await asyncio.sleep(wait)
  return True


async def trim(session, messages):
  """Cuts the oldest tool results once the prompt is past `TRIM_CHARS`.

  The prompt is billed on every call, so a result the worker already used is
  paid for again on each later turn. Results older than the newest
  `TRIM_FRESH` are cut to `TRIM_KEEP` characters, oldest first, until the
  conversation fits; each cut result keeps its first lines and says how to get
  the rest back. No message is added or removed, so tool calls stay paired.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, modified in place.

  Returns:
    Whether any tool result was cut.
  """
  if TRIM_CHARS <= 0:
    return False
  size = sum(len(m.get("content") or "") for m in messages)
  if size <= TRIM_CHARS:
    return False
  tools = [n for n, m in enumerate(messages) if m.get("role") == "tool"]
  cut = 0
  for n in tools[:-TRIM_FRESH] if len(tools) > TRIM_FRESH else []:
    body = messages[n].get("content") or ""
    if len(body) <= TRIM_KEEP:
      continue
    messages[n]["content"] = (
        body[:TRIM_KEEP]
        + f"\n[... {len(body) - TRIM_KEEP} characters trimmed to save context;"
        " run the tool again for the rest]"
    )
    size -= len(body) - TRIM_KEEP
    cut += 1
    if size <= TRIM_CHARS:
      break
  if cut:
    await session.log(f"trim: cut {cut} old tool results, {size} chars left")
  return bool(cut)


async def shorten(session, messages):
  """Truncates the older half of long tool results to `CUT_KEEP` characters.

  Repeated calls truncate progressively newer results. Claude's thinking blocks
  are kept intact because each block's signature is self-contained and Claude
  rejects tool loops if the latest assistant turn loses its thinking block.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: The conversation, modified in place.

  Returns:
    Whether any tool result was truncated.
  """
  long = [
      n
      for n, m in enumerate(messages)
      if m["role"] == "tool" and len(m["content"]) > 2 * CUT_KEEP
  ]
  if not long:
    return False
  cut = long[: max(1, len(long) // 2)]
  for n in cut:
    messages[n]["content"] = (
        messages[n]["content"][:CUT_KEEP]
        + "\n[... cut to save context; run the tool again if needed]"
    )
  await session.log(f"context full: cut {len(cut)} old tool results")
  return True


def conversation(system, session, prompt):
  """Creates the initial `[system, user]` message list for a role.

  Args:
    system: System prompt template containing `{workdir}`.
    session: Active `taskbridge.Session` providing `workdir`.
    prompt: Initial user message content.

  Returns:
    A two-element list of OpenAI chat message dictionaries.
  """
  return [
      {"role": "system", "content": system.format(workdir=session.workdir)},
      {"role": "user", "content": prompt},
  ]


def call_timeout(left, until, wrap_up):
  """Seconds one model call may take, given what is left of the task.

  Args:
    left: Seconds left on the task clock, or `None` when the task has no limit.
    until: Remaining-time threshold at which the step wraps up.
    wrap_up: Whether the conversation is past that threshold.

  Returns:
    The timeout in seconds, never longer than `CALL_SEC`.
  """
  if left is None:
    return CALL_SEC
  if wrap_up:
    return min(WRAP_UP_SEC, left)
  return min(left - until, CALL_SEC)


def stall_action(stalls, cap_out):
  """What a call cut off at its timeout does to the step.

  Args:
    stalls: Consecutive unanswered calls so far.
    cap_out: Output cap the last call was given.

  Returns:
    (stalls, cap_out, message, stop): the new count and cap, the message to
    append when the request should be re-sent with less on its mind, and
    whether the step should end instead of trying again.
  """
  stalls += 1
  if stalls >= MAX_STALLS:
    return stalls, cap_out, None, True
  if stalls >= 2:
    return stalls, min(cap_out, STALL_OUT), dict(STALL), False
  return stalls, cap_out, None, False


def due_draft(left, budget, messages):
  """Whether the worker should be told, once, to write a draft before the end.

  Args:
    left: Seconds left on the task clock, or None when it has no limit.
    budget: The task's whole budget in seconds, or None when unlimited.
    messages: The conversation so far.

  Returns:
    True once, when the share of the budget that `DRAFT_SHARE` leaves is spent.
  """
  if not budget or left is None or messages[-1:] == [DRAFT]:
    return False
  return left < DRAFT_SHARE * budget


async def agent(session, messages, tools, until, final=False, draft=False):
  """Runs the tool-calling loop on `messages` until the model answers.

  Prompts the model to wrap up immediately once fewer than `until` seconds
  remain on the task clock. When `final` is `True`, updates
  `session.final_message` with each non-empty response.

  Args:
    session: Active `taskbridge.Session` for the task.
    messages: Mutable conversation history list.
    tools: List of OpenAI tool definitions available to this role.
    until: Remaining task time threshold (in seconds) at which this step wraps
      up.
    final: Whether to record responses in `session.final_message`.
    draft: Whether to ask for a written first draft at `DRAFT_SHARE` of the
      budget, for a role that produces the deliverable itself.

  Returns:
    The final text response produced by this agent step.
  """
  # head: the start of an answer cut off at the output limit
  nudges, head, waits = 0, "", iter(RETRY_WAITS)
  stalls, cap_out = 0, MAX_OUTPUT_TOKENS
  effort, empties = EFFORT, 0
  while True:
    left = session.time_left()  # None when the task has no time limit
    wrap_up = left is not None and left < until
    if wrap_up and messages[-1:] != [WRAP_UP]:  # asked once, also on a retry
      messages.append(dict(WRAP_UP))
    elif draft and due_draft(left, getattr(session, "budget", None), messages):
      messages.append(dict(DRAFT))
    # A call still running when the wrap-up starts is stopped. The wrap-up call
    # itself gets at most WRAP_UP_SEC and stops at the time limit; if it takes
    # longer, the step returns head, its answer so far.
    await trim(session, messages)
    timeout = call_timeout(left, until, wrap_up)
    try:
      reply = await asyncio.wait_for(
          client.chat.completions.create(
              model=MODEL,
              messages=marked(messages),
              tools=tools,
              tool_choice="none" if wrap_up else "auto",
              reasoning_effort=effort,
              max_completion_tokens=cap_out,
          ),
          timeout,
      )
    except asyncio.TimeoutError:
      if wrap_up:
        return head
      stalls, cap_out, notice, stop = stall_action(stalls, cap_out)
      await session.log(f"stall {stalls}: no answer in {timeout}s")
      if stop:
        await session.log("stall: dropping this step")
        return head
      if notice:
        messages.append(notice)
      # A call that never answers is usually one the server will not finish:
      # resending the same bytes only burns the budget, so cut the old tool
      # results first and let the retry run on a smaller prompt.
      await shorten(session, messages)
      continue
    except openai.APIError as exc:
      if await recover(session, messages, exc, waits, until):
        continue
      raise
    waits = iter(RETRY_WAITS)
    stalls, cap_out = 0, MAX_OUTPUT_TOKENS
    if reply.usage:
      details = getattr(reply.usage, "prompt_tokens_details", None)
      await session.usage(
          MODEL,
          reply.usage.prompt_tokens,
          reply.usage.completion_tokens,
          getattr(details, "cached_tokens", 0) or 0,
      )
    message, cut = (
        reply.choices[0].message,
        reply.choices[0].finish_reason == "length",
    )
    text = head + (message.content or "")
    if final and text:
      session.final_message = text
    # sent back as returned: Gemini refuses a tool call without its thought
    # signature
    turn = message.model_dump(exclude_none=True)
    if wrap_up or not message.tool_calls:
      turn.pop("tool_calls", None)  # calls made at the wrap-up are not run
      if message.content:
        # a fix round, or the request to go on after a cut-off reply, continues
        # from this answer
        messages.append(turn)
      if wrap_up or (message.content and not cut) or nudges == MAX_NUDGES:
        if not text:
          await session.log(f"empty reply: no text after {nudges} nudge(s)")
        return text
      nudges, head = nudges + 1, text
      if not message.content:
        empties += 1
        effort = "low"  # let the answer fit in the budget reasoning left over
        await session.log(f"empty reply {empties}: retrying without deliberation")
        messages.append(dict(DIRECT))
        continue
      messages.append({
          "role": "user",
          "content": (
              "Your reply was cut off; continue where it stopped."
              if cut
              else "Continue, and finish with your answer."
          ),
      })
      continue
    nudges, head, empties, effort = 0, "", 0, EFFORT
    stalls, cap_out = 0, MAX_OUTPUT_TOKENS  # a stall is a *consecutive* miss
    messages.append(turn)
    images = []
    for call in turn["tool_calls"]:
      await session.log(
          f"{call['function']['name']} {call['function']['arguments'][:200]}"
      )
      content, image = await run_tool(session, call["function"])
      messages.append(
          {"role": "tool", "tool_call_id": call["id"], "content": content}
      )
      if image:
        images.append(image)
    # a `look` result goes in a user turn after all tool results: providers
    # that take images do not all accept them inside a tool message
    for image in images:
      messages.append({
          "role": "user",
          "content": [
              {"type": "text", "text": "The image just read with the look tool:"},
              image,
          ],
      })
    if left is not None and messages[-1].get("role") == "tool":
      messages[-1]["content"] += (
          f"\n[{int((session.time_left() - until) // 60)} minutes left for this"
          " step]"
      )


DELIVERABLE = re.compile(
    r"/?(?:[A-Za-z0-9_.\-]+/)*[A-Za-z0-9_.\-]+"
    r"\.(?:zip|py|csv|xlsx|xlsm|dxf|dwg|ifc|json|md|docx|pdf|txt|yaml|yml)\b"
)
# the sentence that names the deliverable is the one that asks for it: a bare
# filename in the body is usually an input, which is already in the world
ASK = re.compile(
    r"\b(?:save|saved|write|writes|writing|deliver|delivers|deliverable"
    r"|submit|place|produce|export|upload|output)\b",
    re.I,
)
WORLD_ROOTS = ("/filesystem/", "/app/files/")


def _in_world(session, path):
  """Absolute path for a deliverable as the instruction writes it."""
  for root in WORLD_ROOTS:
    if path.startswith(root):
      return os.path.join(session.workdir, path[len(root):])
  if path.startswith("/"):
    return path  # outside the world: nothing this harness can check
  return os.path.join(session.workdir, path)


def deliverable_paths(session, task):
  """Files the instruction asks for, in the order it asks for them.

  Args:
    session: Unused; kept so the signature matches `deliverable_gap`.
    task: The task instruction as sent to the workers.

  Returns:
    The deliverable paths as the instruction writes them.
  """
  asked = []
  for sentence in re.split(r"(?<=[.!?;])\s+|\n", task or ""):
    if not ASK.search(sentence):
      continue
    for match in DELIVERABLE.finditer(sentence):
      path = match.group(0).rstrip(".,;:")
      if path not in asked:
        asked.append(path)
  return asked


# A file this small that was already in the world when the task started is the
# task's own stub, not an answer: a run that leaves it untouched has written
# nothing, however long it worked.
STUB_MAX = 4096


def fingerprint(path):
  """Size plus a hash of the first 64 KiB, or "" when the file is unreadable."""
  try:
    with open(path, "rb") as opened:
      head = opened.read(65536)
    return f"{os.path.getsize(path)}:{hashlib.sha256(head).hexdigest()[:16]}"
  except OSError:
    return ""


# Frontier tasks hand the agent a one-line instruction ("see task ...") and put
# the actual specification in the task's own files, so the named deliverable has
# to be read from there too.
BRIEF_NAMES = (
    "Task.md", "TASK.md", "task.md", "Task.txt", "README.md", "readme.md",
    "problem.md", "brief.md", "brief.txt", "agent_view.json",
)
BRIEF_MAX = 40_000


def brief_text(session):
  """The task's own words when `session.instruction` only points at a file.

  Args:
    session: Active `taskbridge.Session`; `workdir` holds the task files.

  Returns:
    The text of the task files found, concatenated, or "" when there are none.
  """
  found = []
  for name in BRIEF_NAMES:
    path = os.path.join(session.workdir, name)
    if not os.path.isfile(path):
      continue
    try:
      with open(path, encoding="utf-8", errors="replace") as opened:
        found.append(opened.read(BRIEF_MAX))
    except OSError:
      continue
  return "\n".join(found)


def stub_files(session, task):
  """{path: fingerprint} for the named deliverables that are stubs today."""
  out = {}
  for path in deliverable_paths(session, task):
    world = _in_world(session, path)
    if os.path.exists(world) and os.path.getsize(world) < STUB_MAX:
      out[path] = fingerprint(world)
  return out


def deliverable_gap(session, task, stubs=None):
  """The first file the instruction asks for that is not there or still a stub.

  The grader reads paths, not effort: a run that names the right file and never
  writes it scores zero. Only sentences that ask for a file count — otherwise
  every input filename in the brief would look like a missing deliverable.
  Nothing here creates the file; the engineer is asked to, so the artefact
  stays its own work.

  Args:
    session: Active `taskbridge.Session`; `workdir` anchors relative paths.
    task: The task instruction as sent to the workers.
    stubs: {path: fingerprint} from `stub_files` at the start of the task.

  Returns:
    The missing path as written in the instruction, or "" when all are written.
  """
  paths = deliverable_paths(session, task)
  # A file under the usual delivery directories is the one being graded; try
  # those before a stray path the prose happens to mention.
  paths.sort(key=lambda p: 0 if p.lstrip("/").split("/", 1)[0] in
             ("submission", "output", "results", "deliverables") else 1)
  for path in paths:
    world = _in_world(session, path)
    if not os.path.exists(world):
      return path
    if stubs and path in stubs and fingerprint(world) == stubs[path]:
      return path
  return ""


# A container suffix promises a container: the grader unzips a `.docx` and reads
# `word/document.xml`, so a `.docx` holding bare XML parses as nothing and every
# section it carries scores absent. One dev run shipped six of those inside a
# valid `submission.zip` and graded 0.000 on a task that scores 0.186 when the
# same content is zipped properly. The check reads bytes only — no reader, no
# answer, and nothing here rewrites a file.
CONTAINER_MAGIC = {
    ".docx": b"PK", ".xlsx": b"PK", ".pptx": b"PK", ".zip": b"PK",
    ".odt": b"PK", ".ods": b"PK", ".pdf": b"%PDF",
}
# A corpus task can hold tens of thousands of files; this must cost seconds.
PKG_SCAN_FILES = 4000
PKG_SCAN_DEPTH = 6


def package_gaps(session, limit=6):
  """Container-suffixed files whose bytes are not that container.

  Walks the world for container suffixes and looks inside any zip it finds,
  because the usual failure is a `.docx` entry inside a valid `submission.zip`.

  Args:
    session: Active `taskbridge.Session`; `workdir` is the world.
    limit: Stop after this many offenders.

  Returns:
    Offenders as world-relative paths; a zip entry reads `zip!entry`.
  """
  bad, seen = [], 0
  root = session.workdir
  top = root.rstrip("/").count("/")
  for here, dirs, names in os.walk(root):
    dirs[:] = sorted(d for d in dirs
                     if not d.startswith(".") and d != "node_modules")
    if here.count("/") - top >= PKG_SCAN_DEPTH:
      dirs[:] = []
    for name in names:
      ext = os.path.splitext(name)[1].lower()
      magic = CONTAINER_MAGIC.get(ext)
      if magic is None:
        continue
      seen += 1
      if seen > PKG_SCAN_FILES:
        return bad[:limit]
      path = os.path.join(here, name)
      rel = os.path.relpath(path, root)
      if not _starts_with(path, magic):
        bad.append(rel)
      elif ext == ".zip":
        bad.extend(_zip_gaps(path, rel, limit - len(bad)))
      if len(bad) >= limit:
        return bad[:limit]
  return bad[:limit]


# The task ships the checker that says what its grader reads ("no buildings in
# the file", "not in metres"); across 22 data-center runs it was run zero times
# and 21 shipped a file the checker rejects. Asking in the prompt does not make
# it run: the harness runs it on the finished artefact and hands back the FAIL
# lines, so a run cannot finish on a file its own contract already rejects.
IFC_SCAN_FILES = 200
IFC_GATE_MAX = 3


def ifc_gaps(session, stubs=None, limit=IFC_GATE_MAX):
  """Shipped `.ifc` files the task's own checker rejects.

  Only files the run wrote are checked: a task fixture that is still the file
  the task shipped (same path, same fingerprint) is input, not an answer.

  Args:
    session: Active `taskbridge.Session`; `workdir` is the world.
    stubs: {path: fingerprint} for the task's own stubs, from `stub_files`.
    limit: Stop after this many files.

  Returns:
    [(relative path, [FAIL lines])] for files `ifccheck` rejects.
  """
  try:
    import ifccheck
  except ImportError:
    return []
  root = session.workdir
  seen, out = 0, []
  for here, dirs, names in os.walk(root):
    dirs[:] = sorted(d for d in dirs if not d.startswith("."))
    for name in names:
      if not name.lower().endswith(".ifc"):
        continue
      path = os.path.join(here, name)
      rel = os.path.relpath(path, root)
      if stubs and rel in stubs and fingerprint(path) == stubs[rel]:
        # An untouched stub is not "not delivered yet": every run that scores
        # 0.000 on an .ifc task shipped the stub unchanged, and silence here
        # hid that. Name it as the rejection it is.
        out.append((rel, ["[FAIL] file:unchanged_stub - this is the task's "
                          "own stub, byte for byte; nothing was built"]))
        if len(out) >= limit:
          return out
        continue
      seen += 1
      if seen > IFC_SCAN_FILES:
        return out[:limit]
      try:
        with open(path, "rb") as opened:
          data = opened.read()
      except OSError:
        continue
      try:
        report = ifccheck.check(rel, data)
      except Exception as exc:  # noqa: BLE001 - a crash is a finding
        out.append((rel, [f"checker raised {type(exc).__name__}: {exc}"]))
        continue
      fails = [line.strip() for line in report.splitlines() if "[FAIL]" in line]
      if fails:
        out.append((rel, fails))
      if len(out) >= limit:
        return out
  return out


def _starts_with(path, magic):
  """Whether `path` begins with `magic`; an unreadable file is not a claim."""
  try:
    with open(path, "rb") as opened:
      return opened.read(len(magic)) == magic
  except OSError:
    return True


def _zip_gaps(path, rel, limit=6):
  """Container-suffixed entries of `path` whose bytes are not that container."""
  out = []
  if limit < 1:
    return out
  try:
    with zipfile.ZipFile(path) as opened:
      for info in opened.infolist():
        if info.is_dir():
          continue
        ext = os.path.splitext(info.filename)[1].lower()
        magic = CONTAINER_MAGIC.get(ext)
        if magic is None or ext == ".zip":
          continue
        with opened.open(info) as entry:
          if entry.read(len(magic)) != magic:
            out.append(f"{rel}!{info.filename}")
            if len(out) >= limit:
              break
  except (OSError, zipfile.BadZipFile):
    return out
  return out


async def solve(session):
  """Executes the planner, worker, and verifier loop for `session`.

  Args:
    session: Active `taskbridge.Session` for the task.

  Returns:
    The final summary message from the worker.
  """
  total = session.time_left()

  def until(share):
    """Computes the remaining seconds when `share` of total task time is left.

    Args:
      share: Fraction of total task time remaining (`0.0` to `1.0`).

    Returns:
      Remaining seconds threshold, or `0` if the task has no time limit.
    """
    return 0 if total is None else total * share

  def time_for(wrap_up):
    """Checks whether at least `MIN_STEP_SEC` remains before `wrap_up`.

    Args:
      wrap_up: Remaining seconds threshold at which the next step wraps up.

    Returns:
      `True` if there is no deadline or at least `MIN_STEP_SEC` before
      `wrap_up`.
    """
    left = session.time_left()
    return left is None or left - wrap_up >= MIN_STEP_SEC

  task = session.instruction
  # The budget the draft nudge is a share of: `time_left` now, before planning.
  if not getattr(session, "budget", None):
    session.budget = session.time_left()
  # Frontier tasks say "see task ...": the deliverable is named in the task's
  # own files, so read those too before looking for it.
  if not deliverable_paths(session, task or ""):
    task = f"{task}\n{brief_text(session)}"
  # Which named deliverables are the task's own stubs today: a run that leaves
  # one byte-identical has delivered nothing, and the gate has to say so.
  stubs = stub_files(session, task)
  # Index the project files before the plan: the planner then works from a file
  # list instead of crawling, and the worker can search rather than `cat`.
  index = await corpus(session)
  files = docdigest.inventory(index) if index is not None else ""
  if index is not None and os.environ.get("PLE_BRIEF_ABSTRACTS", "1") == "1":
    heads = docdigest.abstracts(index)
    if heads:
      files = f"{files}\n\nWhat each one opens with:\n{heads}"
  brief = f"{task}\n\n## Project files (indexed)\n{files}" if files else task
  plan = await agent(
      session,
      conversation(planner_prompt(), session, brief),
      READ_ONLY,
      until(1 - PLAN_SHARE),
  )
  await session.log(f"plan: {plan[:1000]}")
  contract_on = os.environ.get("PLE_CONTRACT", "1") != "0"
  items = contract_items(plan) if contract_on else []
  # The planner left the contract out of 5 of the first 30 dev-set plans. Naming
  # the requirements is the cheapest guard against the failure class that cost
  # the memo 40 of 208 points, so ask for that alone, once, before the worker
  # starts.
  if contract_on and not items and time_for(until(0.4)):
    asked = [
        *conversation(planner_prompt(), session, brief),
        {"role": "assistant", "content": plan},
        {"role": "user", "content": ASK_CONTRACT},
    ]
    # No tools on this call: with tools the model answers with a tool call
    # instead of the contract, and the contract is all we are asking for.
    again = await agent(session, asked, [], until(0.4))
    items = contract_items(again)
    if not items:  # say how the planner answered, not just that it failed
      await session.log("contract: asked again, reply: " + one_line(again, 600))
  await session.log(f"contract: {len(items)} items")
  rules = worker_rules()
  work = conversation(WORKER + rules, session, f"{brief}\n\n## Plan\n{plan}")
  summary = await agent(session, work, TOOLS, until(CHECK_SHARE), final=True,
                        draft=True)
  # A deliverable the task names and the world does not have scores exactly
  # zero, whatever the work was worth: two dev runs burned 22 M and 0.14 M
  # tokens and were graded `no submission`. Ask for the file by name once.
  gap = deliverable_gap(session, task, stubs)
  if gap and time_for(until(CHECK_SHARE)):
    await session.log(f"deliverable: missing {gap}")
    work.append({
        "role": "user",
        "content": (
            f"The task requires `{gap}` and it is not written yet: the file is"
            " missing, or it is still the stub the task shipped with."
            " Create it with your tools — carrying the work you have already"
            " done — with no further research, then reply with your updated"
            " summary."),
    })
    summary = (
        await agent(session, work, TOOLS, until(CHECK_SHARE), final=True,
                    draft=True)
        or summary
    )
  # A deliverable that is not the container its name promises is unreadable: the
  # grader unzips it, gets nothing, and every item it carries scores absent — a
  # 0.000 where the same content scores 0.186. One deterministic round, only
  # when a file lies about its format.
  if os.environ.get("PLE_PKGCHECK", "1") == "1" and time_for(until(CHECK_SHARE)):
    broken = package_gaps(session)
    if broken:
      await session.log("package: not a container: " + ", ".join(broken))
      work.append({
          "role": "user",
          "content": (
              "These files are named as container formats but are not: no"
              " reader can open them, so everything they hold is read as"
              " absent.\n" + "\n".join(f"- `{path}`" for path in broken)
              + "\n\nRebuild each one with the library that writes that format"
              " (`python-docx` for `.docx`, `openpyxl` for `.xlsx`), carrying"
              " the content you already wrote, and make sure the rebuilt file"
              " is inside the archive you deliver. Reply with your updated"
              " summary."),
      })
      summary = (
          await agent(session, work, TOOLS, until(CHECK_SHARE / 2), final=True)
          or summary
      )
  # An .ifc the task's own checker rejects cannot score: 22 data-center runs
  # shipped one the checker already failed and graded 0.000, having never run
  # it. The harness runs it on the finished file and hands back the FAIL lines.
  # Time is not a gate on looking: the check costs seconds and the answer is
  # data even when no repair is possible, so it always runs -- only the repair
  # round needs budget.
  if os.environ.get("PLE_IFCGATE", "1") == "1":
    try:
      rejected = ifc_gaps(session, stubs)
    except Exception as exc:  # noqa: BLE001 - a crash is not a reason to score blind
      await session.log(f"ifc: gate crashed {type(exc).__name__}: {exc}")
      rejected = []
    if rejected:
      await session.log("ifc: rejected: " + ", ".join(
          f"{rel} ({len(fails)} FAIL)" for rel, fails in rejected))
    if rejected and time_for(until(CHECK_SHARE / 2)):
      listing = "\n".join(
          f"`{rel}`\n" + "\n".join(f"  {line}" for line in fails)
          for rel, fails in rejected)
      work.append({
          "role": "user",
          "content": (
              "The checker that ships with this task rejects the model you"
              " delivered. These are its own lines:\n\n" + listing
              + "\n\nRepair the file until `check_ifc` reports no FAIL — run it"
              " yourself after each fix and keep going while it still fails."
              " Then reply with your updated summary."),
      })
      summary = (
          await agent(session, work, TOOLS, until(CHECK_SHARE / 2), final=True)
          or summary
      )
  # One deterministic contract round before the verifier: a requirement the
  # summary never answers is checked against the file in seconds, and it is
  # the failure class that cost the memo 40 of 208 points in every run.
  if items and time_for(until(CHECK_SHARE / 2)):
    missing = unmet_items(summary, items)
    if missing:
      await session.log(
          "contract: unanswered " + ", ".join(f"R{n}" for n, _ in missing))
      listing = "\n".join(f"R{n}: {t}" for n, t in missing)
      work.append({
          "role": "user",
          "content": (
              "Your summary does not answer these contract items:\n"
              f"{listing}\n\nOpen the deliverable, satisfy each of them, and"
              " reply with an updated summary that answers every item as"
              ' "Rn: where it is satisfied".'),
      })
      summary = (
          await agent(session, work, TOOLS, until(CHECK_SHARE / 2), final=True)
          or summary
      )
  # K1 and K2 exist and are tested, but they are measured off by default: run
  # over the 29 exported artifacts (scratch/selfcheck_precision.py) they found
  # 0 arithmetic disagreements and fired only on tasks whose deliverable is not
  # a document at all. The failure these were meant to catch — a memo whose
  # figures are right in form but wrong against the plans — is a reading
  # failure, and no check on the finished file can see it. PLE_SELFCHECK=1
  # turns them on for a document-only batch.
  doc_paths = [p for p in deliverable_paths(session, task)
               if os.path.splitext(p)[1].lower() in DOCUMENT_EXT]
  if (doc_paths and os.environ.get("PLE_SELFCHECK") == "1"
      and time_for(until(CHECK_SHARE))):
    paths = [_in_world(session, path) for path in doc_paths]
    delivered, read = selfcheck.delivered_text(session, paths)
    if not delivered.strip():
      await session.log("selfcheck: no delivered text to check (" +
                        ", ".join(f"{name} {chars}" for name, chars in read) + ")")
    else:
      sums, gaps = selfcheck.findings(
          delivered, selfcheck.brief_items(task, brief_text(session)))
      await session.log(
          f"selfcheck: {len(sums)} arithmetic, {len(gaps)} coverage, "
          f"{len(delivered)} chars from {len(paths)} file(s)")
      if sums or gaps:
        work.append({"role": "user", "content": selfcheck.message(sums, gaps)})
        summary = (
            await agent(session, work, TOOLS, until(CHECK_SHARE / 2), final=True)
            or summary
        )
  for _ in range(MAX_FIX_ROUNDS):
    if not time_for(until(CHECK_SHARE / 2)):
      break
    review = (
        f"## Task\n{task}\n\n## Plan\n{plan}\n\n## The engineer's"
        f" summary\n{summary}"
    )
    verdict = await agent(
        session,
        conversation(verifier_prompt(), session, review),
        READ_ONLY,
        until(CHECK_SHARE / 2),
    )
    await session.log(f"verifier: {verdict[:1000]}")
    # PASS alone in any letter case (Markdown emphasis and a full stop aside),
    # or an empty reply, names no gaps
    if verdict.strip("*_. \r\n\t").upper() in ("", "PASS"):
      break
    if LATE_FIX:
      # A late verdict still buys a repair: give the worker what is left less a
      # step to save and report, rather than ending the run on the defect.
      left = session.time_left()
      if left is not None and left < 2 * MIN_STEP_SEC:
        break
      budget = WRAP_UP_SEC if left is None else min(WRAP_UP_SEC, left - MIN_STEP_SEC)
    else:
      if not time_for(WRAP_UP_SEC):
        break
      budget = WRAP_UP_SEC
    work.append({
        "role": "user",
        "content": (
            "A reviewer checked your files and found these"
            f" gaps:\n{verdict}\n\nFix them, then reply with your updated"
            " summary."
        ),
    })
    summary = (
        await agent(session, work, TOOLS, budget, final=True) or summary
    )
  return summary or session.final_message


if __name__ == "__main__":
  taskbridge.run(solve)

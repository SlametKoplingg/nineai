# nineai: planner, worker, and verifier

Builds on [`minimal`](../minimal/) by running the same agent loop across three
distinct roles (planner, worker, and verifier) in separate conversations. The
model is whatever `MODEL_NAME` + `OPENAI_BASE_URL` point at: development runs use
a text-only endpoint, and `submission.yaml` declares the official model id the
harness should serve. Run `diff -u ../minimal/serve.py serve.py` to see the exact
changes from `minimal`.

Reproduce any dev-set run locally with `local/run_task.py <task> --run-id <id>`
from the repository root (no container needed).

## How it works

`agent()` wraps `minimal`'s tool-calling loop (including backoff retries and
context-overflow trimming) as a reusable function that takes a message history,
a tool list, and a step deadline. `solve()` calls it across three stages:

1. The planner (`bash`, `read_file`) explores the project files and writes a
   structured plan covering each required deliverable, its path and format, the
   engineering method, and how to verify the result.
2. The worker (`bash`, `read_file`, `write_file`) takes the task instruction and the planner's plan, produces the deliverables, and writes the summary used as `final_message`.
3. The verifier (`bash`, `read_file`) starts a fresh conversation containing
   only the task instruction, the plan, and the worker's summary (without the
   worker's intermediate reasoning). It inspects the generated deliverables and
   replies either `PASS` or a numbered list of issues. Any issues are fed back
   into the worker's conversation for a fix round (up to two verify-and-fix
   rounds total).

### Time budget allocation

| Step | Wraps up when |
|---|---|
| Planner | 10% of total task time is used (`PLAN_SHARE`) |
| Worker | 25% of total task time remains (`CHECK_SHARE`) |
| Verifier | 12.5% of total task time remains |
| Fix round | 4 minutes remain (`WRAP_UP_SEC`) |

A verification or fix step only starts if at least 2 minutes remain before its
wrap-up deadline (`MIN_STEP_SEC`); otherwise it is skipped so the harness
doesn't start a toolless turn. Each step's final wrap-up call gets up to 4
minutes (`WRAP_UP_SEC`). Like `minimal`, this starter does not call task MCP
servers, so `kit check` prints a warning at the `mcp` stage.

| File | Purpose |
|---|---|
| `serve.py` | Multi-role loop, time budgeting, role prompts, requirement contract, delivery gate |
| `taskbridge.py` | Serve protocol implementation (shared across Python samples) |
| `docdigest.py` | `search_docs` / `digest_doc` tools: corpus index, keyword search, section digests |
| `requirements.txt` | Pinned `openai` and `websockets` dependencies |
| `submission.yaml` | Model declaration, build command, and server startup command |

## Two additions on top of the three-role loop

1. Requirement contract (`PLE_CONTRACT`, on by default). Before planning, the
   task instruction is mined for numbered requirements, required deliverable
   paths, and numeric thresholds; the contract is injected into the worker and
   verifier prompts and re-checked at the end, so a criterion named in the
   instruction cannot be silently dropped. `PLE_CONTRACT=0` restores the plain
   three-role loop (this is the no-contract arm of the A/B in `docs/WRITEUP.md`).
2. Delivery gate. If the worker's last turn leaves no readable deliverable where
   the task asks for one, the loop spends its remaining budget writing the file
   instead of returning a summary. Cheap insurance: a run that dies mid-task
   still leaves something a verifier can score.

Corpus tools (`search_docs`, `digest_doc`) let a text-only model read a large
document set by section instead of shelling out to `pdftotext` and `sed`.


## Customizing

You can switch `model_api` in `submission.yaml` to any model in [`docs/models.md`](../../docs/models.md). The code reads `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `MODEL_NAME`, and `MAX_OUTPUT_TOKENS` (default `32000`, configurable under `env:`). Role prompts (`PLANNER`, `WORKER`, `VERIFIER`) and time-share constants live at the top of `serve.py`.

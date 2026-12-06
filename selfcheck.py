"""Mechanical checks on a delivered document, before the model verifier runs.

Two failure classes recurred across every arm and every prompt wording: a
document whose own figures do not add up (K1), and a document that silently
skips one of the items the task listed (K2). Prompt instructions did not fix
either. These checks are arithmetic and string matching over the run's own
files, so they cost no tokens and cannot be talked out of.

Nothing here reads the grader, and nothing here writes the deliverable: a
finding becomes a message to the engineer, who does the fixing.
"""

import os
import re

import docdigest

# Figures as engineers write them: $1,234.50 · 1,234 · −1,200 · 12.5
NUM = re.compile(r"(?<![\w.$])-?\$?\d[\d,]*(?:\.\d+)?(?![\w])")
MONEY = re.compile(r"\$[\d,]+(?:\.\d+)?")
TOTAL_WORD = re.compile(r"\b(?:total|subtotal|grand total|sum|bottom line)\b",
                        re.IGNORECASE)
# A paragraph that multiplies is rate arithmetic ("$95/hr x 12 hr"), which K1
# cannot re-derive from a column of figures; it is skipped rather than guessed.
RATE = re.compile(r"\d\s*(?:[x×*]|/)\s*\$?\d|\$\s*\d[\d,.]*\s*/\s*\w", re.IGNORECASE)
PERCENT = re.compile(r"\d(?:\.\d+)?\s*%")

# Anchors for a brief item: a code the item is distinguished by, or its first
# number. Both survive paraphrase better than prose does.
ITEM_CODE = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)+\b|\b[A-Z]{2,}\d{2,}\b")
BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)]|[a-z][.)])\s+(.{8,})$")


def value(token):
    """Numeric value of a figure token, or None when it is not one."""
    text = token.replace("$", "").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def figures(text):
    """[(value, token)] for every figure in `text`, in order, deduplicated."""
    out, seen = [], set()
    for match in NUM.finditer(text):
        token = match.group(0)
        number = value(token)
        if number is None or token in seen:
            continue
        # Years, section numbers and clause ids are not quantities; a check
        # that treats "2025" as a dollar amount would only add noise.
        bare = token.lstrip("-").replace(",", "")
        if not token.startswith(("$", "-$")) and re.fullmatch(r"(?:19|20)\d\d", bare):
            continue
        seen.add(token)
        out.append((number, token))
    return out


def money_figures(text):
    """[(value, token)] for the $-prefixed figures only."""
    out = []
    for match in MONEY.finditer(text):
        number = value(match.group(0))
        if number is not None:
            out.append((number, match.group(0)))
    return out


def sum_errors(text):
    """Totals in `text` that its own line items contradict.

    Only a paragraph that (a) names a total, (b) carries at least two dollar
    figures before it, (c) carries exactly one total figure, and (d) contains
    no multiplication, is checked. Everything else is left to the model
    verifier rather than reported as an arithmetic error it may not be.

    Args:
      text: The delivered document as plain text.

    Returns:
      One string per disagreeing total, naming the claimed and the computed
      figure, in the order they appear.
    """
    errors = []
    for paragraph in re.split(r"\n\s*\n|\n(?=\s*(?:[-*\u2022]|\d+[.)])\s)", text):
        line = " ".join(paragraph.split())
        if not line or RATE.search(line) or PERCENT.search(line):
            continue
        if len(TOTAL_WORD.findall(line)) != 1:
            continue
        parts = [m for m in re.split(r"(?<=\S)\s+(?=(?:total|subtotal|grand total|"
                                     r"sum|bottom line)\b)", line, flags=re.IGNORECASE)]
        if len(parts) < 2:
            continue
        body, tail = parts[0], parts[-1]
        claimed = money_figures(tail)
        items = money_figures(body)
        if len(claimed) != 1 or len(items) < 2:
            continue
        parts_sum = sum(v for v, _ in items)
        if abs(parts_sum - claimed[0][0]) > max(0.005 * abs(claimed[0][0]), 0.5):
            errors.append(
                f"the total {claimed[0][1]} does not equal the sum of the "
                f"{len(items)} figures above it ({parts_sum:,.2f})")
    return errors


def brief_items(*texts):
    """The items a task lists, as [(anchor, item text)].

    Only list-shaped lines and coded items are taken: a numbered or bulleted
    line long enough to be a requirement, or a line naming a register/record
    code. Prose sentences are not items and are not counted.

    Args:
      *texts: The instruction and any task brief text, in any order.

    Returns:
      Items in first-seen order, each with the string that must appear in the
      delivered document for the item to count as addressed.
    """
    out, seen = [], set()
    for text in texts:
        for line in (text or "").splitlines():
            line = line.strip()
            bullet = BULLET.match(line)
            body = bullet.group(1) if bullet else line
            codes = ITEM_CODE.findall(body)
            if not (bullet or codes):
                continue
            anchor = codes[0] if codes else ""
            if not anchor:
                # No code: the item's first figure, else its first long word.
                nums = [t for _, t in figures(body) if not t.startswith("-")]
                if nums:
                    anchor = nums[0]
                else:
                    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]{5,}", body)]
                    if not words:
                        continue
                    anchor = words[0]
            if anchor in seen or len(body) < 12:
                continue
            seen.add(anchor)
            out.append((anchor, body[:240]))
    return out


def missing_items(items, delivered):
    """Items whose anchor does not appear anywhere in `delivered`."""
    flat = delivered.replace(",", "")
    return [(anchor, body) for anchor, body in items
            if anchor and anchor.replace(",", "") not in flat]


def delivered_text(session, task_paths, limit=400_000):
    """Plain text of the delivered files, in the order the task asks for them.

    Args:
      session: Active `taskbridge.Session`; `workdir` anchors relative paths.
      task_paths: The deliverable paths as the instruction writes them,
        already resolved to world paths.
      limit: Characters to read in total, so a huge spreadsheet cannot stall
        the check.

    Returns:
      (text, [(name, chars)]) — the concatenated text and what each file gave,
      so a check that found nothing can say it read nothing.
    """
    chunks, read = [], []
    for path in task_paths:
        if not os.path.isfile(path):
            read.append((os.path.basename(path), 0))
            continue
        try:
            with open(path, "rb") as opened:
                data = opened.read()
        except OSError:
            read.append((os.path.basename(path), 0))
            continue
        try:
            parts = docdigest.sections(os.path.basename(path), data)
            text = "\n".join(str(body) for _, body in parts)
        except Exception:  # a file this harness cannot parse is not a finding
            text = ""
        read.append((os.path.basename(path), len(text)))
        if text:
            chunks.append(text)
    text = "\n\n".join(chunks)
    return text[:limit], read


def findings(delivered, items):
    """The problems worth showing the engineer, cheapest first.

    Args:
      delivered: Plain text of the delivered files.
      items: [(anchor, item)] from `brief_items`.

    Returns:
      (arithmetic findings, coverage findings) as lists of strings.
    """
    return sum_errors(delivered), [
        f'"{anchor}" — {body}' for anchor, body in missing_items(items, delivered)
    ]


def message(sums, gaps):
    """The fix request for the findings, or "" when there are none."""
    if not sums and not gaps:
        return ""
    lines = []
    if sums:
        lines.append("Your figures do not agree with each other:")
        lines += [f"- {s}" for s in sums[:6]]
    if gaps:
        lines.append("The task lists these items and your document does not name "
                     "any of them:")
        lines += [f"- {g}" for g in gaps[:8]]
    lines.append(
        "Open the deliverable, correct each figure so the arithmetic holds, and "
        "add a line for every listed item (or say why it is out of scope). Then "
        "reply with your updated summary.")
    return "\n".join(lines)

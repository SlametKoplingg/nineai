"""docdigest.py -- read a project's documents without dumping them into context.

Pilot 2 (fire-test-validation-memo) burned 11.2 M input tokens, 61 % of them
in calls already over 100 k tokens, because the worker `cat`-ed 52 files
(16 PDF, 6 DOCX, 6 XLSX, 5 EML, 7 CSV, 7 TXT) straight into the
conversation. This module turns each file into a compact structured digest
and lets the worker *search* the corpus instead of reading it.

Two operations, both stdlib-only, no network, no model call:

    digest(name, data)          -> str   headings, sheets, tables, key rows
    Corpus(...).search(query)   -> hits  path + section + snippet (BM25)

Nothing here reads a grader, a reference answer or the network. It only
reformats bytes the harness already has.
"""

from __future__ import annotations

import csv
from pathlib import Path
import email
import email.policy
import io
import math
import re
import shutil
import subprocess
import zipfile
import zlib

MAX_DOC_BYTES = 20 << 20
TEXT_SUFFIXES = {".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml",
                 ".toml", ".log", ".dic", ".cfg", ".ini", ".py", ".eml"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".tif", ".tiff",
                  ".bmp", ".svg"}
ZIP_SUFFIXES = {".docx", ".xlsx", ".pptx", ".fcstd", ".odt", ".ods"}

_TAG = re.compile(r"<[^>]+>")


def suffix(name):
    m = re.search(r"(\.[A-Za-z0-9]{1,8})$", name)
    return m.group(1).lower() if m else ""


def kind_of(name, data):
    """Best-effort document kind from the suffix, then from magic bytes."""
    s = suffix(name)
    if s == ".pdf" or data[:5] == b"%PDF-":
        return "pdf"
    if s in (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".fcstd"):
        return s.lstrip(".")
    if s == ".eml":
        return "eml"
    if s in (".csv", ".tsv"):
        return "csv"
    if s in IMAGE_SUFFIXES:
        return "image"
    if data[:4] == b"PK\x03\x04":
        return "zip"
    if s in TEXT_SUFFIXES or (data and _printable(data[:2048]) > 0.9):
        return "text"
    return "binary"


def _printable(chunk):
    if not chunk:
        return 0.0
    ok = sum(1 for b in chunk if 9 <= b <= 13 or 32 <= b <= 126)
    return ok / len(chunk)


# ---------------------------------------------------------------- pdf -----

def _pdf_streams(data):
    """Yields decompressed stream payloads (Flate, else raw) from a PDF."""
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        raw = data[start:end]
        head = data[max(0, m.start() - 400):m.start()]
        if b"/FlateDecode" in head:
            try:
                yield zlib.decompress(raw)
            except zlib.error:
                try:
                    yield zlib.decompressobj().decompress(raw)
                except zlib.error:
                    continue
        else:
            yield raw


_PDF_OP = re.compile(
    rb"\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]*>|(?<![A-Za-z])(?:BT|ET|T\*|Td|TD|Tm|Tj|TJ|'|\")(?![A-Za-z])"
)
_ESC = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b",
        b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\"}


def _pdf_unescape(body):
    out, i = bytearray(), 0
    while i < len(body):
        b = body[i:i + 1]
        if b == b"\\" and i + 1 < len(body):
            nxt = body[i + 1:i + 2]
            out += _ESC.get(nxt, nxt)
            i += 2
        else:
            out += b
            i += 1
    return bytes(out)


def _pdftotext(data):
    """Text via poppler's pdftotext when the image has it (best quality)."""
    exe = shutil.which("pdftotext")
    if not exe:
        return ""
    try:
        done = subprocess.run([exe, "-q", "-layout", "-", "-"], input=data,
                              capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.decode("utf-8", "replace")


def _pdfium_text(data):
    """Text via pypdfium2, whose wheel bundles libpdfium (no system poppler needed)."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return ""
    try:
        doc = pdfium.PdfDocument(data)
    except Exception:  # noqa: BLE001 - a broken file must not stop the sweep
        return ""
    try:
        return "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    except Exception:  # noqa: BLE001
        return ""
    finally:
        doc.close()


def pdf_text(data, use_binary=True):
    """Tolerant text extraction: pdftotext, then pdfium, else a stdlib parser."""
    if use_binary:
        text = _pdftotext(data)
        if len(text.strip()) <= 200:
            alt = _pdfium_text(data)
            if len(alt.strip()) > len(text.strip()):
                text = alt
        if len(text.strip()) > 200:
            return text
    pages = []
    for payload in _pdf_streams(data):
        if b"Tj" not in payload and b"TJ" not in payload:
            continue
        out, pending = [], []
        for m in _PDF_OP.finditer(payload):
            tok = m.group(0)
            if tok[:1] in (b"(", b"<"):
                if tok[:1] == b"(":
                    pending.append(_pdf_unescape(tok[1:-1]))
                else:
                    hexs = re.sub(rb"\s+", b"", tok[1:-1])
                    if len(hexs) % 2:
                        hexs += b"0"
                    try:
                        raw = bytes.fromhex(hexs.decode())
                    except ValueError:
                        continue
                    if raw[:2] == b"\xfe\xff":
                        pending.append(raw[2:].decode("utf-16-be", "replace").encode("latin-1", "replace"))
                    else:
                        pending.append(bytes(b for b in raw if b))
                continue
            if tok in (b"Tj", b"'"):
                if pending:
                    out.append(pending[-1])
                pending = []
            elif tok == b"TJ":
                out.append(b"".join(pending))
                pending = []
            elif tok in (b"T*", b"ET", b'"'):
                out.append(b"\n")
                pending = []
            else:  # BT, Td, TD, Tm: a position move, not a line break
                out.append(b" ")
                pending = []
        text = b"".join(out).decode("latin-1", "replace").replace("\x00", "")
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
        text = "\n".join(ln for ln in lines if ln)
        text = re.sub(r"(?<=[a-z,;:])(?=[A-Z])", " ", text)
        if text:
            pages.append(text)
    return "\n".join(pages)


# --------------------------------------------------------------- docx -----

def _xml_text(xml):
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"</w:tc>", " | ", xml)
    xml = re.sub(r"</w:tr>", "\n", xml)
    xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
    xml = re.sub(r"<w:br[^>]*/>", "\n", xml)
    xml = re.sub(r"<[^>]+>", "", xml)
    import html
    return html.unescape(xml)


def docx_parts(data):
    """(headings, body text, table count) for a .docx."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    heads, paras, tables = [], [], 0
    for m in re.finditer(r"<w:p[ >].*?</w:p>", xml, re.S):
        block = m.group(0)
        text = _xml_text(block).strip()
        if not text:
            continue
        style = re.search(r'w:pStyle w:val="([^"]+)"', block)
        if style and re.search(r"(?i)heading|title", style.group(1)):
            heads.append(text)
        else:
            paras.append(text)
    tables = len(re.findall(r"<w:tbl>", xml))
    body = "\n".join(paras)
    body = body.replace("\n | ", " | ")
    return heads, body, tables


# --------------------------------------------------------------- xlsx -----

def _col(ref):
    m = re.match(r"([A-Z]+)", ref or "")
    if not m:
        return 0
    n = 0
    for ch in m.group(1):
        n = n * 26 + ord(ch) - 64
    return n - 1


def xlsx_parts(data):
    """[(sheet name, dimension, rows as list of cells)] for a .xlsx."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            sx = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
            for si in re.findall(r"<si>(.*?)</si>", sx, re.S):
                shared.append("".join(re.findall(r"<t[^>]*>(.*?)</t>", si, re.S)))
        titles = []
        if "xl/workbook.xml" in names:
            wx = z.read("xl/workbook.xml").decode("utf-8", "replace")
            titles = re.findall(r'<sheet[^>]*name="([^"]+)"', wx)
        import html
        out = []
        sheets = sorted(n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        for i, sheet in enumerate(sheets):
            xml = z.read(sheet).decode("utf-8", "replace")
            dim = re.search(r'<dimension ref="([^"]+)"', xml)
            rows = []
            for rm in re.finditer(r"<row[^>]*>(.*?)</row>", xml, re.S):
                cells = {}
                for cm in re.finditer(r'<c r="([A-Z]+\d+)"([^>]*)>(.*?)</c>', rm.group(1), re.S):
                    ref, attrs, inner = cm.group(1), cm.group(2), cm.group(3)
                    v = re.search(r"<v>(.*?)</v>", inner, re.S)
                    if v is None:
                        t = re.search(r"<t[^>]*>(.*?)</t>", inner, re.S)
                        val = t.group(1) if t else ""
                    else:
                        val = v.group(1)
                        if 't="s"' in attrs:
                            try:
                                val = shared[int(val)]
                            except (ValueError, IndexError):
                                val = ""
                    cells[_col(ref)] = html.unescape(val).strip()
                if cells:
                    width = max(cells) + 1
                    rows.append([cells.get(k, "") for k in range(width)])
            out.append((titles[i] if i < len(titles) else sheet, 
                        dim.group(1) if dim else "", rows))
        return out


# ---------------------------------------------------------------- csv -----

def csv_parts(text):
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        rows = [ln.split(",") for ln in text.splitlines()]
    rows = [r for r in rows if any(c.strip() for c in r)]
    return rows


def eml_parts(text):
    msg = email.message_from_string(text, policy=email.policy.default)
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body += part.get_content() or ""
    else:
        body = msg.get_content() or ""
    head = {k: str(v) for k, v in msg.items() if k.lower() in
            ("from", "to", "cc", "date", "subject")}
    return head, re.sub(r"\n{3,}", "\n\n", body)


# ------------------------------------------------------------- sections ---

def sections(name, data):
    """[(label, text)] -- the document as retrievable pieces."""
    kind = kind_of(name, data)
    if kind == "pdf":
        return [("page content", pdf_text(data))]
    if kind == "docx":
        heads, body, tables = docx_parts(data)
        return [(f"headings: {' / '.join(heads[:12])}" if heads else "body", body)]
    if kind == "xlsx":
        out = []
        for title, dim, rows in xlsx_parts(data):
            lines = [" | ".join(c for c in r) for r in rows]
            out.append((f"sheet {title} ({dim or 'no dim'}, {len(rows)} rows)",
                        "\n".join(lines)))
        return out
    if kind == "eml":
        head, body = eml_parts(data.decode("utf-8", "replace"))
        label = " / ".join(f"{k}: {v}" for k, v in head.items() if k != "subject")
        return [(label or "email", body)]
    if kind == "csv":
        rows = csv_parts(data.decode("utf-8", "replace"))
        return [("table", "\n".join(" | ".join(r) for r in rows))]
    if kind == "text":
        return [("text", data.decode("utf-8", "replace"))]
    return []


# -------------------------------------------------------------- digest ----

def _clip(text, chars):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    if len(text) <= chars:
        return text
    head = text[: int(chars * 0.7)]
    tail = text[-int(chars * 0.25):]
    return f"{head}\n[... {len(text) - len(head) - len(tail)} chars cut ...]\n{tail}"


def digest(name, data, chars=1800):
    """A compact, structured view of one document."""
    kind = kind_of(name, data)
    head = f"{name}  [{kind}, {len(data)} bytes]"
    if kind == "image":
        return f"{head}\nimage file -- use `look` (drawings/scans need vision)"
    if kind == "binary" or kind == "zip" or not sections(name, data):
        ext = suffix(name)
        return (f"{head}\nno text layer extracted for {ext or 'this type'}; "
                f"inspect with bash (e.g. `strings`/`file`) if it matters")
    parts = []
    for label, text in sections(name, data):
        parts.append(f"-- {label}\n{_clip(text, chars)}")
    return head + "\n" + "\n".join(parts)


def outline(name, data):
    """One line per document: kind, size, and the first heading-ish line."""
    kind = kind_of(name, data)
    first = ""
    if kind in ("docx", "pdf", "eml", "text", "csv", "xlsx"):
        try:
            secs = sections(name, data)
        except Exception:  # malformed file: never fail the inventory
            secs = []
        for _, text in secs[:1]:
            for line in text.splitlines():
                if len(line.strip()) > 3:
                    first = re.sub(r"\s+", " ", line.strip())[:90]
                    break
    return f"{name} [{kind}, {len(data) // 1024} kB] {first}"


def abstracts(corpus, chars=1600, per_doc=120):
    """One line per document: what it opens with, and the subject if it is mail.

    `inventory` names the files; this says what is in them. The point is
    document coverage: a worker that sees only 55 paths opens the two it thinks
    of, and the requirements live in the correspondence and the test records it
    never opened. Built from the chunk text already parsed for search, so no
    file is read twice, and cut at `chars` like the inventory.
    """
    first = {}
    for name, label, text in corpus.chunks:
        if name not in first:
            first[name] = (label, text)
    lines = []
    for name in sorted(corpus.files):
        kind = corpus.files[name]
        if kind == "image" or name not in first:
            continue
        label, text = first[name]
        line = None
        for cand in (label + "\n" + text).splitlines()[:24]:   # mail headers first
            i = cand.lower().find("subject:")
            if i >= 0:
                line = cand[i:]
                break
        if line is None:
            for cand in text.splitlines():
                if len(cand.strip()) > 12:
                    line = cand
                    break
        if not line:
            continue
        line = re.sub(r"\s+", " ", line.strip())[:per_doc]
        lines.append(f"{name} — {line}")
    out, used = [], 0
    groups = {}
    for line in lines:
        name = line.split(" — ", 1)[0]
        groups.setdefault(str(Path(name).parent), []).append(line)
    # Breadth before depth: one line per folder, then second lines, and so on.
    # The failure this fixes is a worker that never opens the folder holding the
    # directive, so an alphabetical cut that stops inside 02_Structural is the
    # one thing this list must not do.
    order = sorted(groups, key=lambda d: (len(d), d))
    queue = [g for g in order]
    idx = 0
    while queue:
        nxt = []
        for g in queue:
            if idx < len(groups[g]):
                line = groups[g][idx]
                if used + len(line) + 1 > chars:
                    left = sum(len(groups[x]) - idx for x in queue)
                    out.append(f"... {left} more documents (search_docs finds them)")
                    return "\n".join(out)
                out.append(line)
                used += len(line) + 1
                if idx + 1 < len(groups[g]):
                    nxt.append(g)
        queue = nxt
        idx += 1
    return "\n".join(out)


def inventory(corpus, chars=3600):
    """A compact file list for the prompt: path, kind, size, first line.

    This is the whole point of indexing before the plan: a worker that starts
    from a file list does not spend its first turns on `ls -laR` and `head`,
    and a planner can name the two or three documents that matter. The list
    is cut at `chars` so a 300-file project cannot flood the prompt.
    """
    lines = [f"{name} [{kind}]" if kind != "image" else f"{name} [image: use look]"
             for name, kind in sorted(corpus.files.items())]
    out, used = [], 0
    for line in lines:
        if used + len(line) + 1 > chars:
            out.append(f"... {len(lines) - len(out)} more files (search_docs finds them)")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


# --------------------------------------------------------------- search ---

_TOKEN = re.compile(r"[a-z0-9][a-z0-9._%+\-/]*")


def tokens(text):
    return _TOKEN.findall(text.lower())


class Corpus:
    """Chunked corpus with BM25 retrieval. Built from bytes, never from disk."""

    def __init__(self, files, chunk=900, stride=600):
        self.files = {}
        self.chunks = []  # (path, label, text)
        for name, data in files:
            if len(data) > MAX_DOC_BYTES:
                continue
            try:
                secs = sections(name, data)
            except Exception:
                secs = []
            if not secs:
                self.files[name] = kind_of(name, data)
                continue
            self.files[name] = kind_of(name, data)
            for label, text in secs:
                text = text.strip()
                if not text:
                    continue
                for i in range(0, max(1, len(text)), stride):
                    piece = text[i:i + chunk]
                    if len(piece) < 40 and i:
                        break
                    self.chunks.append((name, label, piece))
        self.doc_freq = {}
        self.lens = []
        for _, _, text in self.chunks:
            toks = tokens(text)
            self.lens.append(len(toks))
            for t in set(toks):
                self.doc_freq[t] = self.doc_freq.get(t, 0) + 1
        self.avg = (sum(self.lens) / len(self.lens)) if self.lens else 0.0

    def __len__(self):
        return len(self.chunks)

    def search(self, query, hits=6):
        q = [t for t in tokens(query) if len(t) > 1]
        if not q or not self.chunks:
            return []
        n = len(self.chunks)
        scored = []
        for idx, (name, label, text) in enumerate(self.chunks):
            toks = tokens(text)
            if not toks:
                continue
            counts = {}
            for t in toks:
                if t in q:
                    counts[t] = counts.get(t, 0) + 1
            if not counts:
                continue
            score = 0.0
            for t, tf in counts.items():
                df = self.doc_freq.get(t, 0) or 1
                idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
                denom = tf + 1.2 * (1 - 0.75 + 0.75 * len(toks) / (self.avg or 1))
                score += idf * tf * 2.2 / denom
            scored.append((score, idx))
        scored.sort(reverse=True)
        out = []
        for score, idx in scored[:hits]:
            name, label, text = self.chunks[idx]
            out.append((round(score, 3), name, label, _snippet(text, q)))
        return out


def _snippet(text, q, width=320):
    """The window of `text` with the most query hits, whitespace-collapsed."""
    flat = re.sub(r"\s+", " ", text)
    low = flat.lower()
    pos, best = 0, -1
    for t in q:
        p = low.find(t)
        if p >= 0:
            hits = low.count(t)
            if hits > best:
                best, pos = hits, p
    start = max(0, pos - width // 4)
    body = flat[start:start + width]
    return ("..." if start else "") + body + ("..." if start + width < len(flat) else "")


def render_hits(hits, total):
    if not hits:
        return "no match; try other terms, or digest_doc a likely file"
    lines = [f"{len(hits)} hit(s) of {total} chunks:"]
    for score, name, label, body in hits:
        lines.append(f"\n{name}  [{label}]  score={score}\n  {body}")
    return "\n".join(lines)

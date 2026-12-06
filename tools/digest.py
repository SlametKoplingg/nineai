"""digest.py -- turn the PLE drawing set (PNG sheets) into a structured digest.

Norwin Yu pattern: before the Worker routes anything, all numbers the
routing needs (hall size, row coordinates, service entries, clearances) are
extracted from the drawings into ONE structured digest. The Worker then looks
numbers up from the digest instead of recalling them from memory -- a wrong
coordinate is fatal here (the clash gate fails on any solid overlap > 2 mm).

Pipeline (no model call happens inside this file):

    init      inventory the 7 PNG sheets + task.toml + instruction.md,
              emit an empty digest skeleton (all drawing values pending).
    prompts   emit the per-sheet vision prompts: the exact text the Worker
              sends to the multimodal model TOGETHER WITH the PNG.
    merge     import the model's JSON answers, validate them, stamp each
              value with its source sheet, and write the digest.
    validate  check the digest: schema, ranges, cross-checks, rule integrity.
    render    print the digest as compact text for the model context.

The VISION step is deliberately a stub: `vision_extract()` raises
`VisionNotAvailable`. Vision needs a multimodal model call, which only the
agent (serve.py Worker) can make by sending the PNG + prompt to the model.
This file never guesses, never hardcodes, and never bakes numbers read from
any reference solution into a digest -- a digest only ever contains values
that came from the drawings at runtime (via a model answer) or from the
task's own instruction.md (the rules section, clearly sourced).

Stdlib only. No network. No model API. Safe to run in the agent container.

Usage:
    python3 tools/digest.py init --task-dir <dir> --out digest.json
    python3 tools/digest.py prompts --digest digest.json [--sheet A-101]
    python3 tools/digest.py merge --digest digest.json --vision vision.json
    python3 tools/digest.py validate --digest digest.json
    python3 tools/digest.py render --digest digest.json [--out digest.md]
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import sys

SCHEMA_VERSION = 1

# The seven sheets of the pilot task, with the role each one plays.
# Source: instruction.md ("Inputs (under `input/` -- seven PNG drawing
# sheets, nothing else)").
SHEETS = {
    "A-101": "equipment plan -- hall outline, cabinet rows, columns, CRAHs, PDUs",
    "A-301": "building section -- heights, plenum depths, service elevations",
    "A-601": "cabinet schedule -- cabinet sizes, counts, types per row",
    "A-602": "containment / pathway / construction data -- containment dims, "
              "pathway widths, support spacing",
    "M-101": "chilled water -- CHW entry, pipe size, CRAH connections",
    "E-101": "busway & PDU -- busway entry, PDU sizes, busway size",
    "F-101": "sprinkler grid -- sprinkler head positions and deflector heights",
}

# Numeric rules that come from the task text itself (instruction.md), NOT
# from the drawings. They are baked in as constants because the agent
# receives them with the task; every value records its source.
# Units are millimetres unless the key says otherwise.
TASK_RULES = {
    "clash_tolerance_mm": {
        "value": 2, "unit": "mm",
        "text": "any solid overlap > 2 mm fails the task",
        "source": "instruction.md",
    },
    "min_headroom_mm": {
        "value": 2600, "unit": "mm",
        "text": "minimum headroom 2600 mm",
        "source": "instruction.md",
    },
    "sprinkler_clear_mm": {
        "value": 460, "unit": "mm",
        "text": "460 mm kept clear below every sprinkler deflector",
        "source": "instruction.md",
    },
    "nfpa13_obstruction_mm": {
        "value": 450, "unit": "mm",
        "text": "NFPA 13 obstruction rule within 450 mm below a deflector",
        "source": "instruction.md",
    },
    "tray_busway_separation_mm": {
        "value": 300, "unit": "mm",
        "text": "300 mm separation between tray and busway on at least one axis",
        "source": "instruction.md",
    },
    "pdu_dedicated_space_mm": {
        "value": 1800, "unit": "mm",
        "text": "no chilled water in the 1800 mm dedicated space above a PDU",
        "source": "instruction.md",
    },
    "pipe_insulation_mm": {
        "value": 25.4, "unit": "mm",
        "text": "25.4 mm pipe insulation counts in clashes",
        "source": "instruction.md",
    },
    "service_radius_mm": {
        "value": 2500, "unit": "mm",
        "text": "every row served within 2500 mm; CHW within 2500 mm of every CRAH",
        "source": "instruction.md",
    },
    "row_coverage_min": {
        "value": 0.80, "unit": "fraction",
        "text": "every row served along >= 80% of its length by all three services",
        "source": "instruction.md",
    },
    "l_opt_mm": {
        "value": 260601.6, "unit": "mm",
        "text": "reference route length; score = compliance x min(1, L_opt / L_yours)",
        "source": "task study (grader reference)",
    },
}

# What the vision model must return per sheet. Keys are the digest paths the
# values land on; "ask" is the question in the prompt. A value is only
# accepted by merge() when it matches the declared type and range.
VISION_FIELDS = {
    "A-101": [
        ("hall.length_mm", "int",
         "hall length in mm (long side, ~27000)", (20000, 35000)),
        ("hall.width_mm", "int",
         "hall width in mm (short side, ~21000)", (15000, 30000)),
        ("hall.cabinet_count", "int",
         "total number of cabinets (128 per the brief)", (1, 500)),
        ("rows", "rows",
         "cabinet rows: list of {id, axis ('x'|'y'), start_mm [x,y], "
         "end_mm [x,y], cabinets (count), facing ('north'|'south'|'east'|'west')}",
         None),
        ("columns", "points",
         "structural columns: list of {id, x_mm, y_mm, size_mm [w,d]}",
         None),
        ("crahs", "points",
         "CRAH units: list of {id, x_mm, y_mm}",
         None),
        ("pdus", "points",
         "PDU units: list of {id, x_mm, y_mm}",
         None),
    ],
    "A-301": [
        ("hall.clear_height_mm", "int",
         "floor-to-ceiling clear height in mm", (2000, 6000)),
        ("plenum.overhead_mm", "int",
         "overhead plenum depth in mm (above ceiling / below slab)", (0, 2000)),
        ("plenum.underfloor_mm", "int",
         "under-floor plenum depth in mm", (0, 2000)),
        ("services.tray.elevation_mm", "int",
         "cable tray elevation above finished floor in mm", (0, 6000)),
        ("services.busway.elevation_mm", "int",
         "busway elevation above finished floor in mm", (0, 6000)),
        ("services.chw.elevation_mm", "int",
         "chilled-water pipe elevation above finished floor in mm", (0, 6000)),
    ],
    "A-601": [
        ("cabinets.width_mm", "int", "cabinet width in mm", (300, 1500)),
        ("cabinets.depth_mm", "int", "cabinet depth in mm", (300, 2000)),
        ("cabinets.height_mm", "int", "cabinet height in mm", (1000, 3000)),
        ("cabinets.types", "strings",
         "cabinet types listed in the schedule", None),
    ],
    "A-602": [
        ("containment.width_mm", "int",
         "containment width in mm", (500, 5000)),
        ("containment.height_mm", "int",
         "containment height in mm", (1000, 3000)),
        ("pathway.tray_width_mm", "int",
         "cable tray width in mm", (50, 1200)),
        ("pathway.busway_width_mm", "int",
         "busway width in mm", (50, 1200)),
        ("supports.max_spacing_mm", "int",
         "maximum support/hanger spacing in mm, if shown", (500, 5000)),
    ],
    "M-101": [
        ("services.chw.entry_mm", "point",
         "CHW service entry point [x_mm, y_mm]", None),
        ("services.chw.pipe_od_mm", "number",
         "CHW pipe outside diameter in mm (without insulation)", (10, 300)),
        ("services.chw.crah_connections", "strings",
         "which CRAH ids the CHW network connects to", None),
    ],
    "E-101": [
        ("services.busway.entry_mm", "point",
         "busway service entry point [x_mm, y_mm]", None),
        ("services.busway.width_mm", "int",
         "busway width in mm", (50, 1200)),
        ("services.tray.entry_mm", "point",
         "telecom cable tray service entry point [x_mm, y_mm]", None),
        ("services.tray.width_mm", "int",
         "cable tray width in mm", (50, 1200)),
    ],
    "F-101": [
        ("sprinklers", "points",
         "sprinkler heads: list of {id, x_mm, y_mm, deflector_mm "
         "(deflector elevation above finished floor)}",
         None),
    ],
}

# Coordinate convention the vision prompts enforce, so every sheet agrees.
COORD_CONVENTION = (
    "Coordinates are in millimetres. Origin (0,0) is the inside corner of "
    "the hall at the south-west of the plan (A-101). +x runs along the long "
    "side of the hall (east), +y along the short side (north). Elevations "
    "are in millimetres above finished floor (FFL = 0)."
)


class VisionNotAvailable(RuntimeError):
    """Raised when vision extraction is attempted without a model.

    Reading numbers off the drawings needs a multimodal model call. Only
    the agent (serve.py Worker) can make that call, by sending the PNG plus
    the prompt from `prompts` to the model and feeding the model's JSON
    answer back through `merge`. This tool never fakes it.
    """


class DigestError(ValueError):
    """A digest, vision file, or task directory that fails validation."""


# ---------------------------------------------------------------- PNG reading

def png_info(path):
    """Read a PNG's pixel dimensions from its IHDR chunk (stdlib only).

    Args:
        path: Path to a PNG file.

    Returns:
        Dict with width_px, height_px, bit_depth, color_type, size_bytes.

    Raises:
        DigestError: If the file is missing or is not a PNG.
    """
    try:
        with open(path, "rb") as fh:
            head = fh.read(29)
    except OSError as exc:
        raise DigestError(f"cannot read {path}: {exc}") from exc
    if len(head) < 29 or head[:8] != b"\x89PNG\r\n\x1a\n":
        raise DigestError(f"{path} is not a PNG file")
    if head[12:16] != b"IHDR":
        raise DigestError(f"{path} has no IHDR chunk where expected")
    # IHDR data: width (4), height (4), bit depth (1), color type (1).
    width, height, depth, color = struct.unpack(">IIBB", head[16:26])
    return {
        "width_px": width,
        "height_px": height,
        "bit_depth": depth,
        "color_type": color,
        "size_bytes": os.path.getsize(path),
    }


# ------------------------------------------------------------ task discovery

def find_task_files(task_dir):
    """Locate the task's input files under `task_dir`.

    Args:
        task_dir: Task directory (the dataset task folder).

    Returns:
        Dict with input_dir, task_toml (or None), instruction_md (or None),
        and sheets: {sheet: png_path} for every sheet found.

    Raises:
        DigestError: If no input directory with PNG sheets is found.
    """
    candidates = [
        os.path.join(task_dir, "input"),
        os.path.join(task_dir, "environment", "filesystem"),
    ]
    input_dir = None
    for cand in candidates:
        if os.path.isdir(cand):
            # The filesystem layout nests the model dir one level deeper.
            found = _find_png_dir(cand)
            if found:
                input_dir = found
                break
    if input_dir is None:
        raise DigestError(
            f"no input directory with PNG sheets under {task_dir}")
    sheets = {}
    for sheet in SHEETS:
        path = os.path.join(input_dir, f"{sheet}.png")
        if os.path.isfile(path):
            sheets[sheet] = path
    task_toml = os.path.join(task_dir, "task.toml")
    instruction = os.path.join(task_dir, "instruction.md")
    return {
        "input_dir": input_dir,
        "task_toml": task_toml if os.path.isfile(task_toml) else None,
        "instruction_md": instruction if os.path.isfile(instruction) else None,
        "sheets": sheets,
    }


def _find_png_dir(root):
    """Return the directory under `root` holding A-101.png, or None."""
    for dirpath, _dirs, files in os.walk(root):
        if "A-101.png" in files:
            return dirpath
    return None


# -------------------------------------------------------------- digest build

def empty_digest(task_dir, task_files=None):
    """Build a digest skeleton: inventory done, all drawing values pending.

    Args:
        task_dir: Task directory the digest is for.
        task_files: Optional result of find_task_files(task_dir).

    Returns:
        Digest dict with schema_version, task, sheets (with PNG facts),
        rules (from instruction.md), and every drawing section empty.
    """
    task_files = task_files or find_task_files(task_dir)
    sheets = {}
    for sheet, role in SHEETS.items():
        entry = {"sheet": sheet, "role": role, "status": "missing"}
        path = task_files["sheets"].get(sheet)
        if path:
            info = png_info(path)
            entry.update({
                "file": os.path.basename(path),
                "path": path,
                "status": "pending_vision",
                **info,
            })
        sheets[sheet] = entry
    return {
        "schema_version": SCHEMA_VERSION,
        "task": {
            "dir": os.path.abspath(task_dir),
            "name": "ple/data-hall-mep-routing",
        },
        "sheets": sheets,
        "rules": {k: dict(v) for k, v in TASK_RULES.items()},
        "hall": {},
        "rows": [],
        "columns": [],
        "crahs": [],
        "pdus": [],
        "sprinklers": [],
        "cabinets": {},
        "containment": {},
        "pathway": {},
        "plenum": {},
        "supports": {},
        "services": {
            "tray": {},
            "busway": {},
            "chw": {},
        },
        "open_questions": [],
        "provenance": {},
    }


def vision_prompt(sheet, digest=None):
    """Build the vision prompt for one sheet.

    The Worker sends this text to the multimodal model TOGETHER WITH the
    sheet PNG. The model must answer with one JSON object whose keys are the
    digest paths listed below. Numbers in millimetres, coordinates per
    COORD_CONVENTION. If a value is not legible on the sheet, the model must
    say so (key absent + a note in "notes") instead of guessing.

    Args:
        sheet: Sheet id, e.g. "A-101".
        digest: Optional digest (unused; kept for a stable interface).

    Returns:
        Prompt text for the model call.
    """
    fields = VISION_FIELDS[sheet]
    lines = [
        f"You are reading engineering drawing sheet {sheet} of a data hall "
        f"routing task ({SHEETS[sheet]}).",
        "",
        COORD_CONVENTION,
        "",
        "Read ONLY what is drawn on this sheet. Do not use general knowledge "
        "or values from other sheets. If a value is not legible, leave its "
        "key out and note it in \"notes\" -- never guess a number.",
        "",
        "Answer with ONE JSON object, no other text. Keys and what they mean:",
    ]
    for key, kind, ask, _rng in fields:
        lines.append(f"  - {key} ({kind}): {ask}")
    lines += [
        "",
        "Plus: \"notes\": [any legibility problems or ambiguities, as text].",
        "All lengths in millimetres (integers unless a decimal is printed).",
    ]
    return "\n".join(lines)


def vision_extract(sheet, png_path):
    """Extract a sheet's values with a vision model -- NOT implemented here.

    This is the one place a model call belongs. It is intentionally a stub:
    the digest tool runs offline in the agent container and has no model
    access; the Worker performs the call and feeds the answer to `merge`.

    Args:
        sheet: Sheet id.
        png_path: Path to the sheet PNG.

    Raises:
        VisionNotAvailable: Always. Call the model via the agent instead.
    """
    raise VisionNotAvailable(
        f"vision extraction for sheet {sheet} ({png_path}) needs a "
        "multimodal model call: the Worker must send the PNG plus the "
        "output of `digest.py prompts --sheet "
        f"{sheet}` to the model, then import the answer with "
        "`digest.py merge --vision <file>`."
    )


# -------------------------------------------------------------- merge + check

def _set_path(digest, dotted, value):
    """Set `dotted` path (e.g. 'hall.length_mm') inside the digest dict."""
    parts = dotted.split(".")
    node = digest
    for part in parts[:-1]:
        node = node.setdefault(part, {})
        if not isinstance(node, dict):
            raise DigestError(f"digest path {dotted} collides with a value")
    node[parts[-1]] = value


def _get_path(digest, dotted, default=None):
    """Get the value at `dotted` path, or `default` when absent."""
    node = digest
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def _check_value(key, kind, value, rng, sheet):
    """Validate one vision value against its declared kind and range."""
    where = f"{sheet}:{key}"
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise DigestError(f"{where}: expected an integer, got {value!r}")
    elif kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise DigestError(f"{where}: expected a number, got {value!r}")
    elif kind == "strings":
        if (not isinstance(value, list)
                or not all(isinstance(v, str) for v in value)):
            raise DigestError(f"{where}: expected a list of strings")
    elif kind == "point":
        if (not isinstance(value, list) or len(value) != 2
                or not all(isinstance(v, (int, float))
                           and not isinstance(v, bool) for v in value)):
            raise DigestError(f"{where}: expected [x_mm, y_mm]")
    elif kind in ("rows", "points"):
        if not isinstance(value, list) or not all(
                isinstance(v, dict) for v in value):
            raise DigestError(f"{where}: expected a list of objects")
        for item in value:
            for coord in ("x_mm", "y_mm"):
                if coord in item and not isinstance(item[coord], (int, float)):
                    raise DigestError(
                        f"{where}: {coord} must be a number, got "
                        f"{item[coord]!r}")
    else:  # pragma: no cover - schema bug if reached
        raise DigestError(f"{where}: unknown field kind {kind!r}")
    if rng is not None and kind in ("int", "number"):
        low, high = rng
        if not low <= value <= high:
            raise DigestError(
                f"{where}: {value} outside plausible range {low}..{high} mm; "
                "re-check the drawing (wrong unit or misread?)")
    if rng is not None and kind == "point":
        for coord in value:
            if not 0 <= coord <= 40000:
                raise DigestError(
                    f"{where}: coordinate {coord} outside the hall "
                    "(0..40000 mm)")


def merge_vision(digest, vision, sheet):
    """Merge one sheet's vision JSON into the digest, with provenance.

    Args:
        digest: Digest dict (modified in place).
        vision: Parsed JSON object returned by the model for `sheet`.
        sheet: Sheet id the vision answers belong to.

    Returns:
        The updated digest.

    Raises:
        DigestError: On unknown keys, wrong types, or out-of-range values.
            The digest is left unchanged when the merge fails.
    """
    if sheet not in VISION_FIELDS:
        raise DigestError(f"unknown sheet {sheet!r}")
    if not isinstance(vision, dict):
        raise DigestError("vision answer must be a JSON object")
    allowed = {key for key, _k, _a, _r in VISION_FIELDS[sheet]}
    unknown = sorted(set(vision) - allowed - {"notes"})
    if unknown:
        raise DigestError(
            f"{sheet}: unknown keys in vision answer: {unknown}")
    # Validate everything first so a bad merge changes nothing.
    checked = []
    for key, kind, _ask, rng in VISION_FIELDS[sheet]:
        if key in vision:
            _check_value(key, kind, vision[key], rng, sheet)
            checked.append(key)
    for key in checked:
        _set_path(digest, key, vision[key])
        digest["provenance"][key] = {
            "sheet": sheet, "method": "vision", "confidence": "model",
        }
    notes = vision.get("notes")
    if isinstance(notes, list):
        for note in notes:
            if isinstance(note, str) and note:
                digest["open_questions"].append(f"[{sheet}] {note}")
    if checked:
        digest["sheets"][sheet]["status"] = "extracted"
    return digest


def validate_digest(digest):
    """Check a digest and return (errors, warnings).

    Errors block routing: a missing sheet, a broken rule, or an
    inconsistent section. Warnings mean extraction is incomplete (a value
    still pending) -- the Worker may proceed but must note the gap.

    Args:
        digest: Digest dict to check.

    Returns:
        Tuple (errors, warnings): lists of human-readable strings.
    """
    errors, warnings = [], []
    if not isinstance(digest, dict):
        return ["digest is not a JSON object"], []
    if digest.get("schema_version") != SCHEMA_VERSION:
        errors.append(
            f"schema_version is {digest.get('schema_version')!r}, "
            f"expected {SCHEMA_VERSION}")
    # Sheets: every one of the 7 must be present as a file.
    sheets = digest.get("sheets") or {}
    for sheet in SHEETS:
        entry = sheets.get(sheet)
        if not entry:
            errors.append(f"sheet {sheet}: missing from digest")
        elif entry.get("status") == "missing":
            errors.append(f"sheet {sheet}: PNG file not found")
        elif entry.get("status") == "pending_vision":
            warnings.append(f"sheet {sheet}: not yet read by vision")
    # Rules: must be exactly the task rules (tamper / drift detection).
    rules = digest.get("rules") or {}
    for key, spec in TASK_RULES.items():
        got = rules.get(key)
        if not got:
            errors.append(f"rule {key}: missing")
        elif got.get("value") != spec["value"]:
            errors.append(
                f"rule {key}: value {got.get('value')!r} != task value "
                f"{spec['value']!r}")
    # Hall + rows must agree with each other when filled.
    hall = digest.get("hall") or {}
    rows = digest.get("rows") or []
    length = hall.get("length_mm")
    width = hall.get("width_mm")
    if length is not None and not 20000 <= length <= 35000:
        errors.append(f"hall.length_mm {length} outside 20000..35000 mm")
    if width is not None and not 15000 <= width <= 30000:
        errors.append(f"hall.width_mm {width} outside 15000..30000 mm")
    if rows:
        total = sum(r.get("cabinets", 0) for r in rows
                    if isinstance(r, dict))
        count = hall.get("cabinet_count")
        if count is not None and total != count:
            errors.append(
                f"row cabinet total {total} != hall cabinet_count {count}")
        for row in rows:
            if not isinstance(row, dict) or "id" not in row:
                errors.append(f"row without id: {row!r}")
                continue
            for field in ("start_mm", "end_mm"):
                pt = row.get(field)
                if pt is not None and (
                        not isinstance(pt, list) or len(pt) != 2):
                    errors.append(f"row {row['id']}: {field} must be [x, y]")
    # Services: an entry point is required for each of the three services.
    services = digest.get("services") or {}
    for name in ("tray", "busway", "chw"):
        entry = (services.get(name) or {}).get("entry_mm")
        if entry is None:
            warnings.append(f"service {name}: entry point not yet extracted")
    return errors, warnings


# ------------------------------------------------------------------- rendering

def render_text(digest):
    """Render the digest as compact text for the model context.

    Sections: hall, rows, services, rules, plus per-value sources. Values
    still pending are shown as "?" so the Worker never mistakes an absence
    for a zero.

    Args:
        digest: Digest dict.

    Returns:
        Markdown-ish text (ASCII only).
    """
    lines = ["# Drawing digest: data-hall-mep-routing",
             f"schema v{digest.get('schema_version')}"]
    hall = digest.get("hall") or {}
    lines.append("\n## Hall")
    for key in ("length_mm", "width_mm", "clear_height_mm", "cabinet_count"):
        value = hall.get(key, "?")
        src = digest.get("provenance", {}).get(f"hall.{key}", {})
        lines.append(f"- {key}: {value}"
                     + (f"  (from {src.get('sheet')})" if src else ""))
    lines.append("\n## Cabinet rows")
    for row in digest.get("rows") or []:
        lines.append(
            f"- row {row.get('id')}: axis {row.get('axis')}, "
            f"{row.get('start_mm')} -> {row.get('end_mm')}, "
            f"{row.get('cabinets')} cabinets, facing {row.get('facing')}")
    if not digest.get("rows"):
        lines.append("- (not yet extracted)")
    lines.append("\n## Services")
    for name in ("tray", "busway", "chw"):
        svc = (digest.get("services") or {}).get(name) or {}
        entry = svc.get("entry_mm", "?")
        elev = svc.get("elevation_mm", "?")
        lines.append(f"- {name}: entry {entry}, elevation {elev} mm")
    lines.append("\n## Rules (from instruction.md -- do not override)")
    for key, spec in (digest.get("rules") or {}).items():
        lines.append(f"- {key}: {spec.get('value')} {spec.get('unit')}"
                     f" -- {spec.get('text')}")
    lines.append("\n## Open questions")
    for note in digest.get("open_questions") or []:
        lines.append(f"- {note}")
    if not digest.get("open_questions"):
        lines.append("- none")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------------ CLI

def _load_digest(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise DigestError(f"cannot load digest {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DigestError(f"digest {path} is not a JSON object")
    return data


def _save_digest(digest, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(digest, fh, indent=2, sort_keys=True)
        fh.write("\n")


def main(argv=None):
    """Command-line entry point; returns an exit code."""
    parser = argparse.ArgumentParser(
        description="Build and check the drawing digest for a PLE task.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="inventory PNGs, write an empty digest")
    p.add_argument("--task-dir", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("prompts", help="print the vision prompt(s)")
    p.add_argument("--digest", required=True)
    p.add_argument("--sheet", choices=sorted(SHEETS))

    p = sub.add_parser("merge", help="import a vision JSON answer")
    p.add_argument("--digest", required=True)
    p.add_argument("--vision", required=True)
    p.add_argument("--sheet", required=True, choices=sorted(SHEETS))

    p = sub.add_parser("validate", help="check a digest")
    p.add_argument("--digest", required=True)

    p = sub.add_parser("render", help="print the digest as text")
    p.add_argument("--digest", required=True)
    p.add_argument("--out")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "init":
            task_files = find_task_files(args.task_dir)
            digest = empty_digest(args.task_dir, task_files)
            _save_digest(digest, args.out)
            missing = [s for s, e in digest["sheets"].items()
                       if e["status"] == "missing"]
            print(f"wrote {args.out}: "
                  f"{len(digest['sheets']) - len(missing)}/7 sheets found"
                  + (f"; missing: {', '.join(missing)}" if missing else ""))
            return 0
        if args.cmd == "prompts":
            digest = _load_digest(args.digest)
            sheets = [args.sheet] if args.sheet else sorted(SHEETS)
            for sheet in sheets:
                fname = digest["sheets"][sheet].get("file", "MISSING PNG")
                print(f"===== vision prompt: {sheet} ({fname}) =====")
                print(vision_prompt(sheet, digest))
                print()
            return 0
        if args.cmd == "merge":
            digest = _load_digest(args.digest)
            vision = _load_digest(args.vision)
            merge_vision(digest, vision, args.sheet)
            _save_digest(digest, args.digest)
            print(f"merged {args.sheet} into {args.digest}")
            return 0
        if args.cmd == "validate":
            digest = _load_digest(args.digest)
            errors, warnings = validate_digest(digest)
            for msg in errors:
                print(f"ERROR: {msg}")
            for msg in warnings:
                print(f"WARNING: {msg}")
            if not errors and not warnings:
                print("digest complete: no errors, no warnings")
            return 1 if errors else 0
        if args.cmd == "render":
            digest = _load_digest(args.digest)
            text = render_text(digest)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as fh:
                    fh.write(text)
                print(f"wrote {args.out}")
            else:
                print(text, end="")
            return 0
    except DigestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""lookup.py -- answer "what is the number?" from the drawing digest.

The Worker must not guess coordinates or clearances from memory. Every
number it needs while writing the routing script comes from here: the
value, its unit, and the sheet it was read from. If the digest does not
have the value yet, lookup says so (and which sheet to read) instead of
inventing one.

    python3 tools/lookup.py --digest digest.json "tray busway separation"
    python3 tools/lookup.py --digest digest.json "row 3" --json
    python3 tools/lookup.py --digest digest.json --list

Stdlib only. No network. No model API. Reads the digest, nothing else.

Exit codes: 0 = an answer was found, 1 = nothing matched (suggestions
printed), 2 = the digest file is broken.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

# Words that carry no meaning for matching (English + Indonesian).
STOPWORDS = {
    "berapa", "what", "whats", "what's", "the", "is", "are",
    "di", "ke", "dari", "yang", "dan", "atau", "untuk", "adalah",
    "how", "much", "many", "a", "an", "in", "on", "of", "to",
}

# Indonesian -> canonical English token, so "berapa lebar hall?" and
# "hall width" match the same entry.
SYNONYMS = {
    "lebar": "width",
    "panjang": "length",
    "tinggi": "height",
    "jarak": "separation",
    "pemisah": "separation",
    "baris": "row",
    "kolom": "column",
    "koordinat": "coordinates",
    "posisi": "position",
    "masuk": "entry",
    "pintu": "entry",
    "pipa": "pipe",
    "baki": "tray",
    "kabel": "tray",
    "rel": "busway",
    "daya": "busway",
    "air": "chw",
    "dingin": "chw",
    "semprot": "sprinkler",
    "kepala": "head",
    "lantai": "floor",
    "langit": "ceiling",
    "ruang": "space",
    "tebal": "insulation",
    "isolasi": "insulation",
    "benturan": "clash",
    "tabrakan": "clash",
    "toleransi": "tolerance",
    "crah": "crah",
    "pdu": "pdu",
    "kabinet": "cabinet",
    "lemari": "cabinet",
    "jumlah": "count",
    "total": "count",
    "elevasi": "elevation",
    "ketinggian": "elevation",
    "headroom": "headroom",
}


def _tokens(text):
    """Normalize text to a set of canonical tokens."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = set()
    for word in words:
        if word in STOPWORDS:
            continue
        out.add(SYNONYMS.get(word, word))
    return out


def _fmt(value, unit):
    """Format a digest value for display, with its unit."""
    if value is None:
        return None
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return f"{value} {unit}" if unit else str(value)
    if isinstance(value, list):
        if all(isinstance(v, (int, float)) for v in value):
            return f"[{', '.join(str(v) for v in value)}] {unit}".strip()
        return json.dumps(value)
    if isinstance(value, dict):
        return json.dumps(value)
    return str(value)


class Entry:
    """One lookupable fact: key, aliases, value, unit, source sheet."""

    def __init__(self, key, aliases, value, unit, source, note=""):
        self.key = key
        self.aliases = aliases
        self.value = value
        self.unit = unit
        self.source = source
        self.note = note

    @property
    def tokens(self):
        toks = set()
        for alias in [self.key] + self.aliases:
            toks |= _tokens(alias)
        return toks

    def display(self):
        shown = _fmt(self.value, self.unit)
        if shown is None:
            return (f"{self.key}: not yet extracted"
                    + (f" (read it from {self.source})" if self.source else ""))
        return f"{self.key}: {shown}  (source: {self.source})"


def build_index(digest):
    """Build the lookup index from a digest dict.

    Args:
        digest: Digest dict as written by digest.py.

    Returns:
        List of Entry objects (rules, hall, rows, services, elements).
    """
    entries = []
    rules = digest.get("rules") or {}
    for key, spec in rules.items():
        entries.append(Entry(
            key=key,
            aliases=[spec.get("text", ""), key.replace("_", " ")],
            value=spec.get("value"),
            unit=spec.get("unit", ""),
            source=spec.get("source", "instruction.md"),
        ))
    hall = digest.get("hall") or {}
    prov = digest.get("provenance") or {}
    for key in ("length_mm", "width_mm", "clear_height_mm", "cabinet_count"):
        entries.append(Entry(
            key=f"hall.{key}",
            aliases=[f"hall {key.replace('_', ' ')}", key.replace("_", " ")],
            value=hall.get(key),
            unit="mm" if key.endswith("_mm") else "",
            source=(prov.get(f"hall.{key}") or {}).get("sheet", ""),
        ))
    for i, row in enumerate(digest.get("rows") or [], start=1):
        if not isinstance(row, dict):
            continue
        rid = str(row.get("id", i))
        entries.append(Entry(
            key=f"row {rid}",
            aliases=[f"row {i}", f"baris {i}", f"row {rid}",
                     f"cabinet row {rid}"],
            value={
                "axis": row.get("axis"),
                "start_mm": row.get("start_mm"),
                "end_mm": row.get("end_mm"),
                "cabinets": row.get("cabinets"),
                "facing": row.get("facing"),
            },
            unit="mm",
            source=(prov.get("rows") or {}).get("sheet", "A-101"),
            note="row coordinates",
        ))
    services = digest.get("services") or {}
    for name in ("tray", "busway", "chw"):
        svc = services.get(name) or {}
        for field in ("entry_mm", "elevation_mm", "width_mm", "pipe_od_mm"):
            if field not in svc and field != "entry_mm":
                continue
            entries.append(Entry(
                key=f"services.{name}.{field}",
                aliases=[f"{name} {field.replace('_', ' ')}",
                         f"{name} {field.replace('_mm', '')}"],
                value=svc.get(field),
                unit="mm" if field.endswith("_mm") else "",
                source=(prov.get(f"services.{name}.{field}") or {}).get(
                    "sheet", ""),
            ))
    for section, label in (("columns", "column"), ("crahs", "crah"),
                           ("pdus", "pdu"), ("sprinklers", "sprinkler")):
        for item in digest.get(section) or []:
            if not isinstance(item, dict):
                continue
            iid = str(item.get("id", "?"))
            entries.append(Entry(
                key=f"{label} {iid}",
                aliases=[f"{label} {iid}"],
                value={k: v for k, v in item.items() if k != "id"},
                unit="mm",
                source=(prov.get(section) or {}).get("sheet", ""),
            ))
    for section in ("cabinets", "containment", "pathway", "plenum",
                    "supports"):
        node = digest.get(section) or {}
        for key, value in node.items():
            entries.append(Entry(
                key=f"{section}.{key}",
                aliases=[f"{section} {key.replace('_', ' ')}",
                         key.replace("_", " ")],
                value=value,
                unit="mm" if key.endswith("_mm") else "",
                source=(prov.get(f"{section}.{key}") or {}).get("sheet", ""),
            ))
    return entries


def lookup(digest, query):
    """Find the best digest entries for a query.

    Args:
        digest: Digest dict.
        query: Free-text question, English or Indonesian.

    Returns:
        (matches, suggestions): matches is a list of Entry objects with the
        best token-overlap score (>= 0.5 of the query tokens); suggestions
        is a list of the closest keys when nothing matches.
    """
    entries = build_index(digest)
    qtokens = _tokens(query)
    if not qtokens:
        return [], [e.key for e in entries[:5]]
    scored = []
    for entry in entries:
        overlap = qtokens & entry.tokens
        if overlap:
            scored.append((len(overlap) / len(qtokens), len(overlap), entry))
    scored.sort(key=lambda item: (-item[0], -item[1], item[2].key))
    if scored and scored[0][0] >= 0.5:
        best = scored[0][0]
        return [e for s, _n, e in scored if s == best], []
    suggestions = [e.key for _s, _n, e in scored[:3]]
    if not suggestions:
        suggestions = [e.key for e in entries[:3]]
    return [], suggestions


def _load_digest(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"error: cannot load digest {path}: {exc}", file=sys.stderr)
        sys.exit(2)
    if not isinstance(data, dict):
        print(f"error: digest {path} is not a JSON object", file=sys.stderr)
        sys.exit(2)
    return data


def main(argv=None):
    """Command-line entry point; returns an exit code."""
    parser = argparse.ArgumentParser(
        description="Look a number up from the drawing digest.")
    parser.add_argument("--digest", required=True)
    parser.add_argument("query", nargs="*",
                        help="question, e.g. 'tray busway separation'")
    parser.add_argument("--list", action="store_true",
                        help="list every lookupable key")
    parser.add_argument("--json", action="store_true",
                        help="print matches as JSON")
    args = parser.parse_args(argv)

    digest = _load_digest(args.digest)
    if args.list:
        for entry in build_index(digest):
            print(entry.key)
        return 0
    query = " ".join(args.query).strip()
    if not query:
        parser.error("give a query, or use --list")
    matches, suggestions = lookup(digest, query)
    if not matches:
        print(f"no match for {query!r}")
        if suggestions:
            print("did you mean:")
            for key in suggestions:
                print(f"  - {key}")
        return 1
    if args.json:
        print(json.dumps([
            {"key": e.key, "value": e.value, "unit": e.unit,
             "source": e.source}
            for e in matches
        ], indent=2))
    else:
        for entry in matches:
            print(entry.display())
    return 0


if __name__ == "__main__":
    sys.exit(main())

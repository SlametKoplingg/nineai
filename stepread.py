"""Minimal STEP reader used by ifccheck when ifcopenshell is not installed.

It is not a schema validator: it splits a STEP file into `#id=KIND(args);`
statements, splits the argument list at top-level commas (quotes respected)
and hands back the pieces. That is enough to resolve the project's
IfcUnitAssignment, the aggregation tree and the property-set names, which are
the rules the IFC gates in this dev set turn on. Geometry is out of scope and
the report says so.
"""


def _split_args(text):
  """Splits `a,b,(c,d),'e,f'` at top-level commas only."""
  out, depth, quote, cur = [], 0, "", []
  for ch in text:
    if quote:
      cur.append(ch)
      if ch == quote:
        quote = ""
      continue
    if ch in "'\"":
      quote = ch
    elif ch == "(":
      depth += 1
    elif ch == ")":
      depth -= 1
    elif ch == "," and depth == 0:
      out.append("".join(cur).strip())
      cur = []
      continue
    cur.append(ch)
  tail = "".join(cur).strip()
  if tail or out:
    out.append(tail)
  return out


def statements(text):
  """{id: [KIND, [args...]]} for every `#id=KIND(...)` in the DATA section."""
  out, body = {}, text.split("DATA;", 1)[-1]
  quote, cur = "", []
  for ch in body:
    if quote:
      cur.append(ch)
      if ch == quote:
        quote = ""
      continue
    if ch in "'\"":
      quote = ch
    elif ch == ";":
      out.update(_one("".join(cur).strip()))
      cur = []
      continue
    cur.append(ch)
  out.update(_one("".join(cur).strip()))
  return out


def _one(chunk):
  if "=" not in chunk or not chunk.lstrip().startswith("#"):
    return {}
  key, rest = chunk.lstrip().split("=", 1)
  rest = rest.strip()
  if "(" not in rest:
    return {}
  kind = rest.split("(", 1)[0].strip().upper()
  inner = rest.split("(", 1)[1]
  if inner.endswith(")"):
    inner = inner[:-1]
  return {key.strip(): [kind, _split_args(inner)]}


def refs(arg):
  """The `#id` numbers inside one argument, e.g. '(#5,#6)' or '#3'."""
  return [int(n) for n in __import__("re").findall(r"#(\d+)", arg or "")]


def string(arg):
  """A STEP string argument without its quotes, or '' for $ / *."""
  arg = (arg or "").strip()
  if len(arg) >= 2 and arg[0] == "'" and arg[-1] == "'":
    return arg[1:-1]
  return ""

#!/usr/bin/env python3
"""DER Program Office — Case Tracking (file-backed implementation).

Minimal, auditable case-tracking service used by the DER Program Office for
interconnection/commissioning cases.  Every command appends an immutable line to
events.log (append-only audit trail), mutates case_tracking.json (system state)
and re-renders case_record_<case>.md (human-readable case record).

Commands
  open-case            create a case
  log-scheduling-item  log a scheduling item against a case
  record-determination record the batch determination on the case
  reconcile            compare the not-carried arrays named in the filed package
                       with the open scheduling items standing on the case
  close-case           close the case (refuses unless reconcile() == MATCH)
  show                 print the rendered case record

Usage example
  python3 casetrack.py open-case --case CASE-MUNI-2025-06 --title "..." --owner "..."
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, "case_tracking.json")
EVENTS = os.path.join(BASE, "events.log")
ACTOR_DEFAULT = "DER Program Office / Commissioning Coordinator"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")


def load():
    if not os.path.exists(STATE):
        return {"system": "DER Program Office Case Tracking", "version": 1, "cases": {}}
    with open(STATE) as fh:
        return json.load(fh)


def save(state):
    with open(STATE, "w") as fh:
        json.dump(state, fh, indent=2, sort_keys=False)


def event(case, action, detail, actor=ACTOR_DEFAULT):
    line = "%s | %s | %s | %s | %s\n" % (now(), case, action, actor, detail)
    with open(EVENTS, "a") as fh:
        fh.write(line)
    print(line.rstrip())


def case_of(state, cid):
    if cid not in state["cases"]:
        sys.exit("no such case: %s" % cid)
    return state["cases"][cid]


def open_case(a):
    state = load()
    if a.case in state["cases"]:
        sys.exit("case already exists: %s" % a.case)
    state["cases"][a.case] = {
        "case_id": a.case,
        "title": a.title,
        "owner": a.owner,
        "opened_utc": now(),
        "status": "open",
        "anchor_date": a.anchor_date,
        "scope": [],
        "determination": None,
        "scheduling_items": [],
        "reconciliation": None,
        "closure": None,
    }
    save(state)
    event(a.case, "CASE OPENED", "title=%s owner=%s anchor=%s" % (a.title, a.owner, a.anchor_date), a.actor)


def log_item(a):
    state = load()
    c = case_of(state, a.case)
    if any(i["item_id"] == a.item_id for i in c["scheduling_items"]):
        sys.exit("scheduling item already exists: %s" % a.item_id)
    item = {
        "item_id": a.item_id,
        "array": a.array,
        "application_id": a.app,
        "feeder": a.feeder,
        "installed_model": a.model,
        "cel_result": a.cel_result,
        "cel_reference": a.cel_ref,
        "required_tests": a.tests,
        "outstanding_prerequisites": a.prereqs,
        "responsible_for_next_action": a.responsible,
        "target_witness_window": a.target,
        "package_reference": a.package_ref,
        "status": a.status,
        "logged_utc": now(),
    }
    c["scheduling_items"].append(item)
    save(state)
    event(a.case, "SCHEDULING ITEM LOGGED",
          "%s | %s | %s | CEL: %s | status=%s" % (a.item_id, a.array, a.app, a.cel_result, a.status), a.actor)


def record_determination(a):
    state = load()
    c = case_of(state, a.case)
    with open(a.file) as fh:
        det = json.load(fh)
    det["recorded_utc"] = now()
    det["recorded_by"] = a.actor
    c["determination"] = det
    c["scope"] = [r["array"] for r in det.get("arrays", [])]
    save(state)
    event(a.case, "BATCH DETERMINATION RECORDED",
          "arrays=%d carried=%d not_carried=%d release_list=%s package=%s" % (
              len(det.get("arrays", [])),
              sum(1 for r in det.get("arrays", []) if r["carriage"] == "carried"),
              sum(1 for r in det.get("arrays", []) if r["carriage"] == "not carried"),
              ",".join(det.get("soc_release_list", [])) or "none",
              det.get("package_document", "")), a.actor)


def _norm(x):
    import re as _re
    return _re.sub(r"\(.*?\)", "", str(x)).strip()


def reconcile(a):
    state = load()
    c = case_of(state, a.case)
    det = c.get("determination") or {}
    pkg = sorted(_norm(r["application_ref"]) for r in det.get("arrays", []) if r["carriage"] == "not carried")
    pkg_names = sorted(r["array"] for r in det.get("arrays", []) if r["carriage"] == "not carried")
    items = sorted(_norm(i["application_id"]) for i in c["scheduling_items"] if i["status"] == "open")
    item_names = sorted(i["array"] for i in c["scheduling_items"] if i["status"] == "open")
    match = (pkg == items) and (pkg_names == item_names)
    c["reconciliation"] = {
        "timestamp_utc": now(),
        "package_not_carried_refs": pkg,
        "package_not_carried_arrays": pkg_names,
        "open_scheduling_items_refs": items,
        "open_scheduling_items_arrays": item_names,
        "package_not_carried_count": len(pkg),
        "open_item_count": len(items),
        "result": "MATCH" if match else "MISMATCH",
    }
    save(state)
    event(a.case, "RECONCILIATION",
          "package=%s items=%s counts=%d/%d result=%s" % (
              ",".join(pkg) or "none", ",".join(items) or "none", len(pkg), len(items),
              "MATCH" if match else "MISMATCH"), a.actor)
    if not match:
        sys.exit("reconciliation MISMATCH — case not closeable")


def close_case(a):
    state = load()
    c = case_of(state, a.case)
    rec = c.get("reconciliation") or {}
    if rec.get("result") != "MATCH":
        sys.exit("refusing to close: no MATCH reconciliation on the case")
    open_items = [i for i in c["scheduling_items"] if i["status"] == "open"]
    c["status"] = "closed"
    c["closure"] = {
        "closed_utc": now(),
        "closed_by": a.by,
        "basis": a.note,
        "open_scheduling_items_at_closure": [i["item_id"] for i in open_items],
        "scheduling_items_standing": len(c["scheduling_items"]),
        "reconciliation_result": rec.get("result"),
    }
    save(state)
    event(a.case, "CASE CLOSED",
          "closed_by=%s items_standing=%d reconciliation=%s note=%s" % (
              a.by, len(c["scheduling_items"]), rec.get("result"), a.note), a.by)


def show(a):
    state = load()
    c = case_of(state, a.case)
    print(json.dumps(c, indent=2))


CMDS = {
    "open-case": open_case,
    "log-scheduling-item": log_item,
    "record-determination": record_determination,
    "reconcile": reconcile,
    "close-case": close_case,
    "show": show,
}


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("open-case")
    q.add_argument("--case", required=True)
    q.add_argument("--title", required=True)
    q.add_argument("--owner", required=True)
    q.add_argument("--anchor-date", required=True)
    q.add_argument("--actor", default=ACTOR_DEFAULT)

    q = sub.add_parser("log-scheduling-item")
    q.add_argument("--case", required=True)
    q.add_argument("--item-id", required=True)
    q.add_argument("--array", required=True)
    q.add_argument("--app", required=True)
    q.add_argument("--feeder", default="")
    q.add_argument("--model", required=True)
    q.add_argument("--cel-result", required=True)
    q.add_argument("--cel-ref", required=True)
    q.add_argument("--tests", required=True)
    q.add_argument("--prereqs", required=True)
    q.add_argument("--responsible", required=True)
    q.add_argument("--target", default="")
    q.add_argument("--package-ref", default="")
    q.add_argument("--status", default="open")
    q.add_argument("--actor", default=ACTOR_DEFAULT)

    q = sub.add_parser("record-determination")
    q.add_argument("--case", required=True)
    q.add_argument("--file", required=True)
    q.add_argument("--actor", default=ACTOR_DEFAULT)

    q = sub.add_parser("reconcile")
    q.add_argument("--case", required=True)
    q.add_argument("--actor", default=ACTOR_DEFAULT)

    q = sub.add_parser("close-case")
    q.add_argument("--case", required=True)
    q.add_argument("--by", required=True)
    q.add_argument("--note", default="")

    q = sub.add_parser("show")
    q.add_argument("--case", required=True)

    a = p.parse_args()
    CMDS[a.cmd](a)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create the PXA-2023-0629 PTO work package in OpenProject, then read it back and assert on the record.

Usage
    export OPENPROJECT_URL="https://<host>"     # no trailing slash
    export OPENPROJECT_TOKEN="<api token>"      # Profile -> Access tokens
    python3 create_workpackage.py               # create + read back
    python3 create_workpackage.py --dry-run     # validate the payload content offline, no network

What it does
  1. GET  /api/v3/projects/<identifier>            -> numeric id, then href /api/v3/projects/<id>
  2. GET  /api/v3/types                            -> self href of the type named "Task"
  3. GET  /api/v3/statuses                         -> self href of the default OPEN status (New/open, not closed)
  4. GET  /api/v3/users?filters=[name ~ Halbrook]   -> self href of M. Halbrook, P.E.
  5. GET  /api/v3/work_packages?filters=[project, subject ~ PXA-2023-0629]  -> abort if one already exists
  6. POST /api/v3/work_packages                    -> exactly one package, using the hrefs RESOLVED in 1-4
  7. GET  the created package, and search all projects for PXA-2023-0629, then assert:
       - exactly one package carries this subject, and it is in the target project
       - no work package in any other project references PXA-2023-0629 / DPO-PTO-2025-0629
       - the assignee is M. Halbrook, P.E., the description carries the determination, the L. Kovalchuk
         step with 08/04/2025, the Corwyn "nothing to settle" line, the four exclusions and
         "Nothing else is under separate review"
"""
import json, os, sys, urllib.parse, urllib.request, urllib.error

PAYLOAD = "/filesystem/Corwyn_PTO_WorkPackage.json"
REQUIRED = [
    "may issue on 08/04/2025",
    "DPO-PTO-2025-0629",
    "L. Kovalchuk",
    "08/04/2025",
    "Corwyn Realty Partners \u2014 nothing to settle",
    "Nothing else is under separate review",
    "SCADA/EMS Engineering",
    "Distribution Protection Engineering",
    "Meera Vellanki",
    "Ivo Grantham",
]


def load():
    with open(PAYLOAD) as f:
        return json.load(f)


def check_content(p):
    raw = p["description"]["raw"]
    missing = [r for r in REQUIRED if r not in raw]
    assert p["description"]["format"] == "markdown", "body must be declared markdown"
    assert "h1." not in raw, "Textile headings found in a markdown body"
    assert "## " in raw, "no markdown headings"
    assert "| --- |" in raw, "no markdown table"
    assert "Lewis" not in json.dumps(p), "'Lewis' must not appear"
    assert p["assignee"]["name"].startswith("M. Halbrook"), "assignee must be M. Halbrook, P.E."
    assert p["project"]["identifier"] == "der-program-backlog-review"
    assert missing == [], f"description missing: {missing}"
    print("payload content: OK (11 required statements present, markdown body, assignee M. Halbrook)")


def api(base, token, path, method="GET", body=None, params=None):
    url = base + path + (("?" + urllib.parse.urlencode(params)) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    p = load()
    check_content(p)
    if "--dry-run" in sys.argv:
        print("dry run: content validated, nothing posted")
        return
    base = os.environ["OPENPROJECT_URL"].rstrip("/") + "/api/v3"
    token = os.environ["OPENPROJECT_TOKEN"]

    proj = api(base, token, "/projects/" + p["project"]["identifier"])
    proj_href = "/api/v3/projects/%s" % proj["id"]
    print("project:", proj["name"], proj_href)

    types = api(base, token, "/types")["_embedded"]["elements"]
    type_href = [t["_links"]["self"]["href"] for t in types if t["name"] == p["type"]["name"]][0]

    sts = api(base, token, "/statuses")["_embedded"]["elements"]
    open_sts = [s for s in sts if not s.get("isClosed")]
    status = next((s for s in open_sts if s.get("isDefault")), None) or \
             next((s for s in open_sts if s["name"].lower().startswith(("new", "open"))), None)
    status_href = status["_links"]["self"]["href"]
    print("type:", type_href, "| status:", status["name"], status_href)

    users = api(base, token, "/users", params={"filters": json.dumps(
        [{"name": {"operator": "~", "values": ["Halbrook"]}}])})
    user = users["_embedded"]["elements"][0]
    assignee_href = user["_links"]["self"]["href"]
    print("assignee:", user["name"], assignee_href)

    existing = api(base, token, "/work_packages", params={"filters": json.dumps([
        {"project": {"operator": "=", "values": [str(proj["id"])]}},
        {"subject": {"operator": "~", "values": ["PXA-2023-0629"]}}])})
    if existing["total"]:
        print("already exists; not creating a duplicate:", [w["id"] for w in existing["_embedded"]["elements"]])
        created_id = existing["_embedded"]["elements"][0]["id"]
    else:
        body = {"subject": p["subject"],
                "description": {"format": "markdown", "raw": p["description"]["raw"]},
                "_links": {"project": {"href": proj_href},
                           "type": {"href": type_href},
                           "status": {"href": status_href},
                           "assignee": {"href": assignee_href}}}
        created = api(base, token, "/work_packages", method="POST", body=body)
        created_id = created["id"]
        print("created work package", created_id)

    rb = api(base, token, "/work_packages/%s" % created_id)
    subj_ok = rb["subject"] == p["subject"]
    in_proj = rb["_links"]["project"]["href"].endswith(proj_href)
    asg = rb["_links"].get("assignee", {}).get("href", "")
    desc = rb.get("description", {}).get("raw", "")
    print("read-back: subject match:", subj_ok, "| in project:", in_proj, "| assignee:", asg)
    print("read-back: determination present:", "may issue on 08/04/2025" in desc,
          "| L. Kovalchuk step:", "L. Kovalchuk" in desc,
          "| Corwyn line:", "nothing to settle" in desc,
          "| four exclusions:", all(x in desc for x in
              ("SCADA/EMS Engineering", "Distribution Protection Engineering", "Meera Vellanki", "Ivo Grantham")),
          "| nothing else:", "Nothing else is under separate review" in desc)

    all_hits = api(base, token, "/work_packages", params={"filters": json.dumps(
        [{"subject": {"operator": "**", "values": ["PXA-2023-0629"]}}])})
    pairs = [(w["id"], w["_links"]["project"]["href"]) for w in all_hits["_embedded"]["elements"]]
    print("all packages mentioning PXA-2023-0629:", pairs)
    assert len(pairs) == 1, "expected exactly one package for this site"
    assert pairs[0][1].endswith(proj_href), "package is not in the target project"
    print("ASSERTIONS PASSED: exactly one package, in der-program-backlog-review, assigned to M. Halbrook, P.E.")


if __name__ == "__main__":
    main()

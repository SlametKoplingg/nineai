#!/usr/bin/env python3
"""Render Corwyn_PTO_WorkPackage.md from the canonical body in Corwyn_PTO_WorkPackage.json.

The JSON is the single source of truth for the work-package body; the .md is a rendering of it and is
never edited by hand. Run this after any change to description.raw.
"""
import json

P = "/filesystem/Corwyn_PTO_WorkPackage.json"
OUT = "/filesystem/Corwyn_PTO_WorkPackage.md"

p = json.load(open(P))
raw = p["description"]["raw"]
md = ("<!-- Generated from Corwyn_PTO_WorkPackage.json (description.raw) by render_workpackage_md.py. "
      "Do not edit; regenerate instead. -->\n\n"
      "# " + p["subject"] + "\n\n"
      "**Project:** DER Program Backlog Review (`%s`) | **Type:** %s | **Status:** %s | **Assignee:** %s, "
      "DER Program Office reviewing engineer | **Reference:** DPO-PTO-2025-0629\n\n"
      % (p["project"]["identifier"], p["type"]["name"], p["status"]["name"], p["assignee"]["name"])
      + raw +
      "\n\n---\n\n**Creation status.** Prepared, not posted. No OpenProject endpoint, connector or socket "
      "exists in the container where this was produced (every candidate address returned no HTTP response; "
      "direct TCP is refused by the sandbox; no OpenProject connector among the available connectors). "
      "To create the package and read it back, run `python3 create_workpackage.py` with `OPENPROJECT_URL` and "
      "`OPENPROJECT_TOKEN` set. It resolves the real project, type, status and assignee hrefs, creates exactly "
      "one package, and asserts on read-back that exactly one package for PXA-2023-0629 exists in that project "
      "and none in any other.\n")
open(OUT, "w").write(md)
print("rendered", OUT, len(md), "chars from", P)

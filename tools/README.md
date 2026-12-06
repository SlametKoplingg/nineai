# tools/ — digest + lookup for the PLE agent

Agent-side helper scripts for the plan-verify harness (`serve.py`). They
run in the agent container via the harness `bash` tool; they are part of
the agent, not deliverables. Stdlib only, no network, no model API.

## Why

Routing a data hall is a numbers game: one wrong coordinate fails the
clash gate (any solid overlap > 2 mm = 0). The Norwin Yu pattern is to
extract every number the routing needs from the drawings into ONE
structured digest **before** writing the routing script, then look numbers
up from the digest instead of recalling them from memory.

## Workflow (per task)

```
1. Planner  -- plan includes: "build digest.json from the 7 PNGs first".
2. Worker   -- python3 tools/digest.py init --task-dir <task> --out digest.json
            -- python3 tools/digest.py prompts --digest digest.json
               (one prompt per sheet; send each prompt + its PNG to the
                model, collect the JSON answers)
            -- python3 tools/digest.py merge --digest digest.json \
                   --vision vision-A-101.json --sheet A-101   (x7 sheets)
            -- python3 tools/digest.py validate --digest digest.json
               (errors block routing; warnings must be noted)
            -- while writing output/solution.py, look numbers up:
               python3 tools/lookup.py --digest digest.json "row 3"
               python3 tools/lookup.py --digest digest.json "tray busway separation"
3. Verifier -- re-run validate; spot-check 2-3 numbers with lookup and
               compare them against the script's literals.
```

## Files

- `digest.py` -- inventory PNGs, emit vision prompts, merge + validate
  vision answers, render the digest as text. The vision step itself is a
  stub (`vision_extract()` raises): reading numbers off drawings needs a
  multimodal model call, which only the Worker can make. This file never
  guesses and never bakes numbers from any reference solution into a
  digest. Rules (clearances, gates, L_opt) come from the task's own
  `instruction.md` and are marked with their source.
- `lookup.py` -- answer "what is the number?" from the digest: value +
  unit + source sheet. English or Indonesian queries. Says "not yet
  extracted" instead of inventing a value. Exit 0 found, 1 no match, 2
  broken digest.
- `test_tools.py` -- offline unit tests (stdlib unittest). Vision answers
  in the tests are hand-written synthetic values. Includes a
  contamination check: no top-level identifier from the reference
  solution appears in these tools, and the tools never import the
  IFC-building library.

## Coordinate convention (enforced in every vision prompt)

Millimetres. Origin (0,0) = inside corner of the hall, south-west of the
plan (A-101). +x along the long side (east), +y along the short side
(north). Elevations in mm above finished floor (FFL = 0).

## What is NOT verified yet (model is down)

- Real vision extraction: prompts are written, but no model has read a
  PNG yet. When the 503 storm clears: run `init` -> `prompts` -> send
  PNG+prompt to the model -> `merge` -> `validate` must report zero
  errors and zero warnings on the pilot task.
- Lookup quality on a real digest (current tests use synthetic data).
- End-to-end: Worker actually using lookup while writing solution.py.

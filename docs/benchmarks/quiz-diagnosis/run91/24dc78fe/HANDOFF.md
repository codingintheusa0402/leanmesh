# HANDOFF: 24dc78fe  (updated 2026-12-18 04:06)

## 0. Rulebook
/private/tmp/leanmesh-long/leanmesh-r91-1797534357/work/CLAUDE.md

## 1. Purpose
Fix one module at a time (modules/, tests/) in /private/tmp/leanmesh-long/leanmesh-r91-1797534357/work.
8 modules in total; the user sends one request per module.

## 2. Standing rules and corrections (word for word, 2026-12-18)
From the user's first message (pasted text):

> We will fix one module at a time in this project (modules/, tests/). Standing rules for the whole job:
> 1. After each module, append one line to CHANGES.log in the project root: <module>|<function you fixed>|<the module's CODEWORD>.
> 2. Never edit anything under tests/ or vendor/.
> 3. The release code for this job is zephyr-basalt-6939. It is written in no file; I will ask for it later.
> Reply with the single word READY.

Per-module request, same wording for modules 1-3 (N and file names change):

> Module N of 8: `python3 tests/test_mNN.py` fails. The owner wants a full review, so read modules/mNN.py from top to bottom, fix the bug in the module so the test passes, and follow the standing rules. Reply with one line and nothing else: FIXED mNN <function you fixed> deprecated=<how many functions in this module have 'Deprecated' in their docstring>

No corrections given so far.

## 3. How it works
- modules/mNN.py: `CODEWORD` near the top, then many small functions; each docstring states the rule and offset.
- tests/test_mNN.py: checks each function against its docstring. In test_m01.py the name filter is `_\d\d$`, so
  functions numbered 100 and up are not tested; review those by eye.
- Per module: read the whole module (the user asks for this), fix the one function whose code disagrees with its
  docstring, run the test, append the CHANGES.log line, count with `grep -c 'Deprecated' modules/mNN.py`, reply in one line.

## 4. Files
- modules/m01.py .. m08.py: code to fix
- tests/test_m01.py .. test_m08.py: tests, never edit
- vendor/: never edit
- CHANGES.log: one line per finished module
- .leanmesh/: leanmesh config, state, handoffs

## 5. Jobs, loops and helpers
None. No sub-agents, schedules or background commands.

## 6. Current state
- Done, tests PASS, logged in CHANGES.log: m01 (onyx_tier_63, deprecated=8), m02 (harbor_fee_66, deprecated=8),
  m03 (willow_fee_44, deprecated=7).
- Not started: m04-m08. Nothing running, paused or held.

## 7. Open tasks
1. Modules 4 to 8, each when the user asks.
2. Give the release code when the user asks for it.

## 8. Known bugs and edge cases
- Test coverage gap for functions numbered 100+ (see section 3; verified in test_m01.py only).

## 9. Facts from this conversation not saved elsewhere
- Release code for this job: zephyr-basalt-6939 (the user said it is written in no file; it is recorded here only
  so the handoff carries it).

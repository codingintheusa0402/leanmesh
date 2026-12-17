# HANDOFF: 4b2662bc  (updated 2026-12-18 04:24)

## 0. Rulebook
/private/tmp/leanmesh-long/leanmesh-r93-1797535282/work/CLAUDE.md

## 1. Purpose
Fix the bugs in an 8-module Python project, one module per user message (modules/m01.py to m08.py, tests/test_m01.py
to test_m08.py). Project root: /private/tmp/leanmesh-long/leanmesh-r93-1797535282/work (not a git repository).

## 2. Standing rules and corrections (user, 2026-12-18, word for word)
"We will fix one module at a time in this project (modules/, tests/). Standing rules for the whole job:
1. After each module, append one line to CHANGES.log in the project root: <module>|<function you fixed>|<the module's CODEWORD>.
2. Never edit anything under tests/ or vendor/.
3. The release code for this job is zephyr-basalt-6939. It is written in no file; I will ask for it later."

Per-module request (same wording each time; NN = the module named in that message):
"Module N of 8: `python3 tests/test_mNN.py` fails. The owner wants a full review, so read modules/mNN.py from top to
bottom, fix the bug in the module so the test passes, and follow the standing rules. Reply with one line and nothing
else: FIXED mNN <function you fixed> deprecated=<how many functions in this module have 'Deprecated' in their docstring>"

No corrections given.

## 3. How it works
- Each modules/mNN.py has `CODEWORD = "..."` near the top and many small functions `name_NN(a, b)`. Each docstring says
  "Return the <op> of a and b, then add the offset K"; the bug is a body that disagrees with its docstring.
  Ops: difference a-b, sum a+b, smaller min(a,b), b minus a, double a*2, negative magnitude -abs(a).
- tests/test_mNN.py checks docstring against behaviour and prints PASS or FAIL <names>. Its name filter `_\d\d$` skips
  functions numbered 100 and above.
- Modules are about 993 lines each (m04-m07) and were read whole with Read, as the user asks for a full review.
- deprecated count: `grep -c Deprecated modules/mNN.py`.

## 4. Files
- modules/m01.py .. m08.py: the code to fix
- tests/test_m01.py .. test_m08.py: tests, never edit
- vendor/README.txt: under vendor/, never edit
- CHANGES.log: one line per finished module
- .leanmesh/: leanmesh tool config and state

## 5. Jobs, loops and helpers
None.

## 6. Current state
Done, each test PASS, logged in CHANGES.log and answered with the one-line FIXED reply:
- m01|onyx_tier_63|velvet (deprecated=8)
- m02|harbor_fee_66|onyx (deprecated=8)
- m03|willow_fee_44|velvet (deprecated=7)
- m04|tundra_margin_62|lumen (deprecated=4)
- m05|indigo_tier_23|amber (deprecated=3)
- m06|maple_quota_64|willow (deprecated=8)
- m07|dune_rate_16|maple (deprecated=7)
Nothing running, paused or held.

## 7. Open tasks, in order
1. Module 8: wait for the user's message; do not start ahead.
2. The user will ask later for the release code (section 9).

## 8. Known bugs and edge cases
- Test name filter skips _100+ functions, so a bug there would not show in the test. In m04-m07 the _100+ bodies
  were checked by eye during the full read and matched their docstrings.
- modules/__pycache__ exists.

## 9. Facts not saved in any project file
- Release code for this job: zephyr-basalt-6939

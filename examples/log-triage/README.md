# log-triage

Shows one capped role call and the cap stopping a second, oversized call.

```
sh examples/log-triage/run.sh          # offline, uses the stub claude
sh examples/log-triage/run.sh --live   # real claude CLI (makes small real calls; needs a login)
```

What happens, in a throwaway project directory:

1. A 60-line log (`app.log`) and a small role card are generated.
2. `leanmesh run-role summarizer --in app.log --out out/summary.md` runs once with a generous cap and exits 0. Its usage is printed as one JSON line and logged through `leanmesh watch`.
3. The same role runs again with a small `cap_tokens`. The offline stub streams more tokens than the cap allows, so the process is stopped and the command exits with code 3 (`cap hit`).

Expected end of output:

```
exit=0
...
exit=3
OK: first call finished, second was stopped by the cap
```

`run-role` exit codes: 0 ok, 2 bad input, 3 cap hit, 4 timeout, 5 output invalid, 6 claude failed.
The offline run replays `fixtures/*.jsonl` through `examples/_stub/claude`; no network and no login are involved.

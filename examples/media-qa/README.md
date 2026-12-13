# media-qa

Shows `leanmesh gate media` on two generated clips: a clean one (PASS) and one with a two-second silent gap (FAIL on `dead_air`).

```
sh examples/media-qa/run.sh
```

Needs `ffmpeg` and `ffprobe`; without them the script prints `SKIP` and exits 0. No network, no Claude login.

Expected output (abridged):

```
== good clip (expect PASS)
...
PASS /tmp/.../good.mp4
== clip with a 2 s silent gap (expect FAIL on dead_air)
dead_air  FAIL ...
FAIL /tmp/.../bad.mp4
OK: good clip passed, defective clip failed
```

Exit codes of the gate: 0 pass, 1 fail, 2 could not run. Thresholds are flags (`--silence-db`, `--silence-min`,
`--black-min`, `--lufs`, `--lufs-tol`, `--peak`, `--min-duration`, `--max-duration`) or the `gates` list in the config.

`--live` is accepted for consistency with the other examples and changes nothing.

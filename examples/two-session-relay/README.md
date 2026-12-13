# two-session-relay

Shows `leanmesh relay` between two panes: it types a line into a named pane only when that pane's input box is empty, and refuses when someone has an unsent draft there.

```
sh examples/two-session-relay/run.sh
```

What happens:

1. `demo.py` starts two panes (`alpha`, `beta`) on a private tmux socket named `leanmesh-demo-<pid>`. Each pane runs `fake_session.py`, a small stand-in that shows a prompt and reports each submitted line.
2. `leanmesh relay -L <socket> -t beta "hello from alpha"` is accepted (exit 0) and beta reports `got: hello from alpha`.
3. Unsent text is typed into beta; the next relay is refused (exit 3) and the draft is untouched.
4. The script shuts down only its own private socket, never the default tmux server.

Expected output ends with `OK`. Needs `tmux`; without it the script prints `SKIP` and exits 0. No network, no Claude login.
`--live` is accepted for consistency and changes nothing: the panes never run a real session.

To use it for real, run `leanmesh relay -t <pane> "<prompt>"` with a pane you name explicitly (add `-L <socket>` for a non-default tmux server, `--wait N` to wait for the box to clear).

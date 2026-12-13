Output docs/assets/hero.gif
Set Shell "bash"
Set FontSize 22
Set Width 1200
Set Height 600
Set Padding 24
Set Framerate 12
Set TypingSpeed 15ms
Set Theme "Dracula"

Hide
Type "export PS1='$ ' TMPDIR=/tmp && cd /private/tmp/leanmesh-demo/leanmesh && clear"
Enter
Sleep 500ms
Show

Type "python3 docs/benchmarks/history/refresh_bars.py"
Sleep 150ms
Enter
Wait+Screen@8s /\+39%/
Sleep 1100ms

Hide
Type "clear"
Enter
Sleep 400ms
Show
Type "sh examples/log-triage/run.sh 2>&1 | tail -n 6"
Sleep 150ms
Enter
Wait+Screen@8s /stopped by the cap/
Sleep 1300ms

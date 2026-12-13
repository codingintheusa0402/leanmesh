# Security policy

## Reporting a vulnerability

Please report security problems through GitHub private vulnerability reporting:
open the repository's **Security** tab and choose **Report a vulnerability**.
Do not open a public issue for a suspected vulnerability.

Include what you found, how to reproduce it, and the version (`leanmesh --version`).
You will get an acknowledgement in the advisory thread; fixes are released as a patch version and noted in the changelog.

## Scope

LeanMesh is a local command-line preset. It makes no network calls of its own and collects no telemetry.
Reports that matter most:

- a way the tmux guard hook can be bypassed unintentionally
- secret-shaped text escaping `secretmask`
- `init` or `uninstall` changing files that are not listed in the install manifest
- the installer or a gate running unexpected commands

## Supported versions

Only the latest release receives fixes.

#!/usr/bin/env python3
"""secretmask: copy stdin to stdout with token-shaped strings masked.

  some-command | leanmesh secretmask

Masks provider API keys, cloud access keys, repository tokens, chat-bot tokens, JSON web tokens, bearer headers,
private key blocks and `name=value` pairs whose name says secret/token/password/key. The first four characters stay
visible so a reader can tell which credential it was.
"""
import re
import sys

PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    re.compile(r"\bxox[abposr]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)(?<=\bbearer )[A-Za-z0-9._\-~+/]{16,}=*"),
]
# name=value / name: value pairs whose name marks a credential
KV = re.compile(r"(?i)((?:secret|token|password|passwd|api[_-]?key|access[_-]?key)[\"']?\s?[=:]\s?[\"']?)([^\s\"',;]{8,})")


def _mask(s):
    return s[:4] + "*" * 8 if len(s) > 8 else "*" * 8


def mask(text):
    for p in PATTERNS:
        text = p.sub(lambda m: _mask(m.group(0)), text)
    return KV.sub(lambda m: m.group(1) + _mask(m.group(2)), text)


def main():
    data = sys.stdin.read()
    sys.stdout.write(mask(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())

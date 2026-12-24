User: Here's the parser I'm working on and the prompt I feed its output into to get release notes.

```python
def parse_commits(log):
    out = []
    for line in log.splitlines():
        sha, _, msg = line.partition(" ")
        out.append({"sha": sha, "msg": msg})
    return out
```

Prompt:
Turn these commits into release notes. Group by feature, fix and chore. Skip merge commits. {{COMMITS}}

User: /enhance
[skill loaded from SKILL_PATH]

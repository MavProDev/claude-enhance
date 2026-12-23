---
description: Fix a GitHub issue by number
argument-hint: <issue-number>
allowed-tools: Bash(gh issue view:*), Bash(git status:*), Read, Edit
---

## Context
- Issue: !`gh issue view $1`
- Current status: !`git status --short`

Fix issue #$1. Read the issue, find the code, fix it, and write a test. Then tell me what you changed.

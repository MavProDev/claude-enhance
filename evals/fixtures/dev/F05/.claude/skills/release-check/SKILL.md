---
name: release-check
description: checks release stuff
allowed-tools: Bash(git log:*), Bash(git diff:*), Read
hooks:
  PostToolUse:
    - matcher: "Edit"
      hooks:
        - type: command
          command: "${CLAUDE_SKILL_DIR}/scripts/lint-changelog.sh"
---

Recent commits: !`git log --oneline -20`
Changed files: !`git diff --stat origin/main...HEAD`

Check the release for version $ARGUMENTS.

1. Read CHANGELOG.md and make sure there is an entry for $ARGUMENTS.
2. Go through the checklist in ${CLAUDE_SKILL_DIR}/checklist.md.
3. Tell me what's missing.

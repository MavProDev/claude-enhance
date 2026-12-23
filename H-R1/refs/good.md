**Score: 6/10 → 9/10**

## Enhanced prompt

`````
---
description: Fills in the missing translations of one namespace for one locale, following the project glossary.
argument-hint: [locale] [namespace]
allowed-tools: Bash(node scripts/i18n-diff.mjs:*), Read, Edit
disable-model-invocation: true
---

Translate the missing keys of the `$2` namespace from English into `$1`.

## Current state

Keys missing from the locale: !`node scripts/i18n-diff.mjs $1 $2`
Placeholders already in use: !`node scripts/i18n-diff.mjs --placeholders $2`
Glossary: @locales/glossary.md

## Steps

1. Read the glossary. Product terms listed there stay in English.
2. Read the English source in `locales/en/$2.json`.
3. Translate each missing key and add it to `locales/$1/$2.json`.

## Rules

- Keep placeholders such as {count} and {userName} exactly as they are, because the app fills them in by name.
- Keys that start with `btn.` are button labels: 24 characters at most.
- Leave existing translations unchanged, even if they look wrong. List the doubtful ones instead.
- If the key doesn't make a string's meaning clear, skip that string and say which one it was.

## Report

List the keys you added, the existing translations that look wrong, and the strings you skipped.
`````

## Changelog

- Rewrote the description so it says what the command does.
- Split the text into state, steps and rules.
- Added a report at the end.

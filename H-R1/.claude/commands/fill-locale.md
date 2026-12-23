---
description: fill in missing translations
argument-hint: [locale] [namespace]
allowed-tools: Bash(node scripts/i18n-diff.mjs:*), Read, Edit
disable-model-invocation: true
---

Keys missing from the locale: !`node scripts/i18n-diff.mjs $1 $2`
Placeholders we already use: !`node scripts/i18n-diff.mjs --placeholders $2`

Translate the missing keys of the $2 namespace into $1. English is the source, it's in locales/en/$2.json. Put the result in locales/$1/$2.json.

- look at @locales/glossary.md first, product terms in there stay in English
- things like {count} and {userName} have to stay exactly as they are
- keys starting with btn. are button labels, max 24 characters
- don't touch translations that are already there, even if they look bad, just list them for me
- if you can't tell what a string means from its key, leave it out and tell me which ones

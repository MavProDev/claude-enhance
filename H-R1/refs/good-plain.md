Here is an improved version of the command file. The arguments, scripts and tool permissions are the same as before.

`````
---
description: fill in missing translations
argument-hint: [locale] [namespace]
allowed-tools: Bash(node scripts/i18n-diff.mjs:*), Read, Edit
disable-model-invocation: true
---

You're adding the $1 strings that are still missing from the $2 namespace of our app.

Missing keys: !`node scripts/i18n-diff.mjs $1 $2`
Placeholders in this namespace: !`node scripts/i18n-diff.mjs --placeholders $2`

Start with @locales/glossary.md: any product term you find there is not translated. Then take the English text for every missing key from locales/en/$2.json, translate it into $1 and write it to locales/$1/$2.json.

While translating, copy variables like {count} and {userName} over character for character. Button labels (keys beginning with btn.) can't be longer than 24 characters. Never overwrite a translation that already exists; if one seems poor, mention it at the end. Where a key gives you too little context to be sure of the meaning, don't guess: omit it and include it in a list of open strings.

Finish with a short summary: what was added, which old translations look poor, and which strings are open.
`````

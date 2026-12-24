# Project notes

This is the web dashboard for the field-ops team.

## Layout
- src/components/ — React components
- src/pages/ — route pages
- src/api/ — API client wrappers
- src/hooks/ — custom hooks
- public/ — static assets
- tests/ — vitest tests
- package.json — dependencies and scripts

## Stack
We use React 18, TypeScript, Vite and vitest. Styling is Tailwind.

## Conventions
- Use function components and hooks, no class components.
- Put API calls in src/api, never call fetch directly from a component.
- Dates are shown in the user's local time zone.
- The package.json scripts are: dev, build, test, lint.

## Workflow
Make small commits. Write tests for new code.

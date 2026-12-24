---
paths: ["src/api/**/*.ts", "src/server/routes/**/*.ts"]
---

# API rules

- All endpoints validate input with zod schemas from src/api/schemas.
- Return errors as { error: { code, message } } with the right HTTP status.
- NEVER log request bodies, they can contain personal data.
- New endpoints need a test in tests/api.
- Use the shared `withAuth` wrapper for anything that is not public.

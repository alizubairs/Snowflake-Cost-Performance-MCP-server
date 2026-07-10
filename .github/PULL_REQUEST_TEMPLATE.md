## What does this change?

<!-- One or two sentences. -->

## Why?

<!-- The problem this solves, or the gap it fills. -->

## Checklist

- [ ] Tests added/updated for the change
- [ ] `pytest -q` passes locally
- [ ] `ruff check src tests` passes locally
- [ ] Any new tool uses parameterized SQL (no string-built queries from user input)
- [ ] Any new write-capable behavior defaults to disabled, with a documented opt-in
- [ ] README / CHANGELOG updated if user-facing behavior changed

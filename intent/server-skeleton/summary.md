# server-skeleton: current state

## Decisions in force
- Single repo: `xq-test-mcp`.
- An agent developed and tested the skeleton so David could watch (2027-01-02).
- SDK: `mcp<2` (1.30.0) with `FastMCP`.
- Keep the implementation simple and easy to understand (David, 2027-01-02).
- Differs from spec slice 5: there is no `@enveloped` decorator. Each tool calls `respond(...)` in `tools/envelope.py`, and `register` takes the two services directly.
- `ContextStore.end_scenario` returns `bool`, so two processes cannot both end a scenario.

## Done
- All seven plan steps.
- Simplification pass: tool schemas unchanged, same tests.
- Verify 2027-01-02 after simplification: build, lint and test pass (23 tests), each under 10 s, 1 round.
- The four SDK v1 points in the spec held in tests.

## Open
- David's review of the pull request.
- `.squad/MEMORY.md` no longer exists, so `README.md` and `CONTRIBUTING.md` carry the description.
- `guide.md` is historical and says so at the top.

## Next
- David reviews the pull request.

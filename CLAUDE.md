# CLAUDE.md

Keep this file short. Update it when repo layout or commands change.

## Repo map

MCP server in Python 3.13, managed with `uv`. Agent roles and rules: `AGENTS.md`.

| Path | Purpose |
|------|---------|
| `src/xq_test_mcp/` | Package source |
| `tests/` | Tests |
| `intent/` | xq-sdlc feature artifacts |
| `.squad/` | XQ Squad workflows and memory |

## Feature work (xq-sdlc)

For any feature, read **`intent/<feature-slug>/summary.md` first** for current state in this repo.

| Path | Purpose |
|------|---------|
| `intent/<feature-slug>/intent.md` | Single-repo intent only (not used for cross-repo) |
| `intent/<feature-slug>/spec.md` | Spec or sub-spec for this repo |
| `intent/<feature-slug>/plan.md` | Implementation plan after spec approval |
| `intent/<feature-slug>/summary.md` | Living summary (no approval field) |

Stage order: **intent → spec → plan → build**. Canonical rules: `.claude/xq-sdlc/docs/artifacts.md`.

**Approval:** You may set artifact `status` to `draft` or `in-review` only — **never** set `status: approved`. A human sets approval and fills `approved_by` / `approved_at`.

Cross-repo features use a parent issue in `ExperienceQuality/.github` (intent on the body; shared spec and whole-feature summary in marked comments). Sub-specs need the shared spec approved first.

## Verify your work

```bash
# Build
uv build

# Test
uv run pytest

# Lint
uv run ruff check && uv run ruff format --check && uv run pyrefly check
```

## Maintaining this file

Anthropic’s **claude-md-management** plugin can help keep `CLAUDE.md` accurate without growing it; prefer editing the repo map and commands above when they change.
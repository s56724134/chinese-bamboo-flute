# 中國笛 AI 自動編譜

專案背景與 MVP 規劃見 `docs/chinese-bamboo-flute-mvp.md`（與 `docs/chinese-bamboo-flute-project.md` 衝突時以 MVP 文件為準）。

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`, committed to git (the repo is public). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix), recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

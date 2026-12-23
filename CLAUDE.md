# 中國笛 AI 自動編譜

專案背景與 MVP 規劃見 `docs/chinese-bamboo-flute-mvp.md`（與 `docs/chinese-bamboo-flute-project.md` 衝突時以 MVP 文件為準）。

## 開發環境

所有 Python 指令都在開發容器內執行（Python 3.11、FFmpeg、LilyPond、uv、GPU），主機不需要安裝 Python 套件。

```bash
docker compose build                              # 建置映像檔（修改 Dockerfile 後重跑）
docker compose run --rm dev uv run pytest         # 執行測試
docker compose run --rm dev uv add <套件>          # 新增 Python 套件（更新 pyproject.toml 與 uv.lock）
docker compose run --rm dev bash                  # 進入容器
docker compose run --rm dev uv run python -m dizi_score.vocadito                 # 下載評估資料 vocadito
docker compose run --rm dev uv run python -m dizi_score.benchmark all            # 人類上限加所有辨識方法的評分報告，輸出到 output/reports/
docker compose run --rm dev uv run pytest -m "not slow"  # 略過需要載入模型的慢速測試（-m "not gpu" 略過需要 GPU 的測試）
```

- 專案資料夾掛載在容器的 `/workspace`，以 UID 1000 執行，產生的檔案屬於主機使用者。
- `.venv/` 建在專案資料夾內，不進版控；uv 快取放在名為 `uv-cache` 的 Docker volume。
- 正式程式碼放在 `src/dizi_score/`，測試放在 `tests/`；實驗腳本放在 `poc/`。

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`, committed to git (the repo is public). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix), recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

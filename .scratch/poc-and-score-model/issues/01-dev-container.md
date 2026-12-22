# 01: 開發容器與測試骨架

**What to build:** 一個指令就能建好並進入開發容器：容器內有 Python 3.11、FFmpeg、LilyPond 與 uv，能使用 GTX 1650 GPU，以使用者 ID 1000 執行並掛載專案資料夾。Python 套件由 uv 管理並鎖定版本。在容器內執行 pytest，至少一個測試通過。

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Dockerfile 與 docker compose 設定可成功建置
- [ ] 容器內 `ffmpeg`、`lilypond`、`uv` 皆可執行，Python 版本為 3.11
- [ ] 容器內可偵測到 NVIDIA GPU
- [ ] 容器內產生的檔案在主機上屬於使用者，而非 root
- [ ] `pyproject.toml` 與 `uv.lock` 已進版控；`.gitignore` 排除虛擬環境、評估資料與私人資料夾
- [ ] 一個指令即可在容器中執行測試，至少一個測試通過
- [ ] 說明如何建置與執行的簡短文件（可寫在 CLAUDE.md）

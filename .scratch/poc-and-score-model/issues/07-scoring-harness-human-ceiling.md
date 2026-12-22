# 07: 評分工具與人類上限報告

**What to build:** 不碰任何辨識模型，先用人類標記打通「評估資料 → 音符事件 → 兩層評分 → 報告」整條路徑：以 vocadito 標記者 1 為參考譜、標記者 2 當作辨識結果評分（標記者 2 對標記者 1），產出人類上限報告。

**Blocked by:** 01 開發容器與測試骨架

**Status:** resolved

- [x] 下載腳本取得 vocadito 並驗證檔案完整性；資料不進版控
- [x] 片段固定分成「調參用」與「評分用」兩組，分組記錄在版控中
- [x] 兩位標記者的參考譜皆讀成音符事件（音高為浮點 MIDI 音高編號）；讀取器以小型人工 CSV 測試
- [x] 第 1 層：以編輯距離比對音高序列、不看時間，±50 cents 內視為同音
- [x] 第 2 層：mir_eval note F-measure，onset ±50 ms、音高 ±50 cents、不計 offset，並回報 precision 與 recall
- [x] 評分以手寫小清單測試：完全相同、onset 差 40/60 ms、音高差 40/60 cents、漏一個音、多一個音
- [x] 報告列出每個片段與平均，存成 CSV 與 Markdown，可重複執行得到相同結果
- [x] 若 vocadito 實際格式與 spec 的推測不同，記錄在 spec 的 Further Notes

## Comments

2026-12-22 完成（TDD，測試介面為 seam 2：音符事件清單）。容器內 88 個測試全數通過；報告重跑兩次逐位元相同。

- 加入依賴 mir_eval 0.8.2（MIT，連帶 scipy）。
- vocadito 實際格式與 spec 推測不同：第三欄是長度而非結束時間，音高為 Hz；已記錄在 spec 的 Further Notes。
- 分組：依歌手每 5 位取 1 位 → 調參用 11 段、評分用 29 段；有測試依 metadata 驗證規則（需先下載資料）。
- 人類上限（標記者 2 對標記者 1，29 段）：音高序列相似度 0.74、note F-measure 0.74（precision 0.82、recall 0.68）。
- 經雙軸 code review 後修正：讀取函式改名為 `load_note_events`（避開術語表未標單位的 note）、`TrackResult.reference_annotator`、報告中的容許值改由常數產生、指標欄位改由 `Scores` 推導、移除尚未使用的 `audio_path` 與 `ANNOTATORS`（08 需要時再加）、平均列的秒數改為平均、`benchmark` 依 target 分派；統一「標記者 2 對標記者 1」的說法，並記錄人工標記有重疊的事實；GLOSSARY 新增「標記者」「人類上限」。

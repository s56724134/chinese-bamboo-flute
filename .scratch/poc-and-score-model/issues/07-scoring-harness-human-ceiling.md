# 07: 評分工具與人類上限報告

**What to build:** 不碰任何辨識模型，先用人類標記打通「評估資料 → 音符事件 → 兩層評分 → 報告」整條路徑：以 vocadito 標記者 1 對標記者 2 評分，產出人類上限報告。

**Blocked by:** 01 開發容器與測試骨架

**Status:** ready-for-agent

- [ ] 下載腳本取得 vocadito 並驗證檔案完整性；資料不進版控
- [ ] 片段固定分成「調參用」與「評分用」兩組，分組記錄在版控中
- [ ] 兩位標記者的參考譜皆讀成音符事件（音高為浮點 MIDI 音高編號）；讀取器以小型人工 CSV 測試
- [ ] 第 1 層：以編輯距離比對音高序列、不看時間，±50 cents 內視為同音
- [ ] 第 2 層：mir_eval note F-measure，onset ±50 ms、音高 ±50 cents、不計 offset，並回報 precision 與 recall
- [ ] 評分以手寫小清單測試：完全相同、onset 差 40/60 ms、音高差 40/60 cents、漏一個音、多一個音
- [ ] 報告列出每個片段與平均，存成 CSV 與 Markdown，可重複執行得到相同結果
- [ ] 若 vocadito 實際格式與 spec 的推測不同，記錄在 spec 的 Further Notes

# 09: 切音模組與 pYIN 加入評分

**What to build:** 把 f0 曲線切成音符事件的共用切音模組，以及使用它的 pYIN；pYIN 的分數出現在報告中。

**Blocked by:** 07 評分工具與人類上限報告

**Status:** resolved

- [x] 切音流程：估算並扣除整體音準偏移 → 逐點取最接近半音 → 合併連續相同半音 → 丟棄短於最短長度（預設約 60 ms）的片段 → 於無聲處切斷
- [x] 所有門檻皆為參數
- [x] 以合成 f0 曲線測試：偏高 30 cents 仍切出正確半音；夾 40 ms 雜訊的長音不被切斷；無聲片段分開兩個同音高的音
- [x] 參數只在調參用片段上調整，最終數值記錄下來
- [x] pYIN 實作辨識介面，可另外存下 f0 曲線供診斷
- [x] 報告新增 pYIN 的分數與執行時間

## Comments

2026-12-22 完成（TDD，切音模組以合成 f0 曲線測試，pYIN 以合成旋律做慢速測試）。容器內 104 個測試通過、1 個略過。

- 切音模組是純函式 `segment(f0 曲線, 參數)`，CREPE（ticket 10）可直接沿用；參數為 `min_note_seconds` 與 `correct_tuning`，無聲判定交給各辨識方法（pYIN 的 voicing，CREPE 之後可在辨識方法那層加信心門檻）。
- 為了讓「夾 40 ms 雜訊的長音不被切斷」成立，丟掉短片段後，兩側同一個半音會接回同一個音。
- 輸出音高為「半音＋整體偏移」而非整數半音，理由與實測數字記在 spec。
- 調參只用調參用片段（`poc/tune_segmentation.py`）：最終值 `min_note_seconds=0.08`、`correct_tuning=True`；掃描數字記在 spec 的 Further Notes。
- 結果（29 段平均）：pYIN note F 0.51 / 0.46、音高序列相似度 0.59 / 0.62（對標記者 1 / 2），每段約 3 秒；與 Basic Pitch 相近但慢約 10 倍。f0 曲線存在 `output/transcriptions/pyin/*.f0.csv`。
- `benchmark.run_transcriber` 改為每段只辨識一次並同時存診斷檔（pYIN 較慢，不再為了存檔多跑一次）。
- 已知弱點：抖音跨半音交界時整個音可能消失，記在 spec，未處理。
- GLOSSARY 新增「辨識」一節：f0 曲線、切音。

# 10: CREPE 加入評分

**What to build:** 以 GPU 執行 CREPE，透過共用的切音模組產生音符事件；CREPE 的分數出現在報告中。

**Blocked by:** 09 切音模組與 pYIN 加入評分

**Status:** resolved

- [x] CREPE 實作辨識介面並使用 GPU
- [x] 使用與 pYIN 相同的切音模組；若需不同參數，在調參用片段上另外調整並記錄
- [x] 可另外存下 f0 曲線供診斷
- [x] 報告新增 CREPE 的分數與執行時間

## Comments

2026-12-23 完成。容器內 107 個測試通過、1 個略過（笛子冒煙測試）；需要 GPU 的測試標記為 `gpu`。

- 使用 torchcrepe（full 模型）在 GPU 上執行；套件選擇、CUDA 版本與驅動限制記在 spec 的 Further Notes。
- 自寫無隨機成分的解碼（Viterbi＋局部加權平均），報告可重現：調參與完整評分各跑兩次，分數逐位元相同。
- 與 pYIN 共用切音模組（`segment_with_diagnostics`）；CREPE 另外在調參用片段上調整：`min_note_seconds=0.06`、有聲門檻 0.6（`poc/tune_segmentation.py crepe`），數字記在 spec。
- 結果（29 段平均）：note F 0.50 / 0.45、音高序列相似度 0.59 / 0.61（對標記者 1 / 2），每段約 2.9 秒（GPU）。f0 曲線存在 `output/transcriptions/crepe/*.f0.csv`。
- Code review 抓到解碼器對模型機率重複套用 sigmoid（使加權平均失效）；已修正並加上次格音高精度的測試。修正後調參用片段的 note F 由 0.53 降到 0.51（錯誤版本碰巧較高），保留正確版本。

# 08: Basic Pitch 加入評分

**What to build:** 定義辨識方法的共同介面（音檔進、音符事件清單出），並以 Basic Pitch 實作；它在評分用片段上的兩層分數與執行時間出現在報告中。

**Blocked by:** 07 評分工具與人類上限報告

**Status:** resolved

- [x] 辨識介面可讓之後的 pYIN、CREPE、RMVPE 直接加入
- [x] Basic Pitch 同時輸出多個重疊的音時，只保留每個時間點最主要的一個
- [x] 報告新增 Basic Pitch 對兩位標記者的分數與執行時間
- [x] 若笛子冒煙測試錄音存在，能在上面跑出合理數量的音符事件（慢速測試，可單獨略過）

## Comments

2026-12-22 完成。容器內 96 個測試通過、1 個略過（笛子冒煙測試，等 ticket 11 錄音放到 `data/smoke/dizi.wav`）；`slow` 標記的測試可用 `-m "not slow"` 略過。

- 辨識介面 `Transcriber`：`transcribe(音檔, diagnostics_dir=None) -> 音符事件清單`。diagnostics_dir 用來存原始輸出（Basic Pitch 為多聲部音符；09/10 可存 f0 曲線），供分數不好時診斷。
- 多聲部整理成單一聲部：每個時間點只保留信心值最高的音，殘段短於 50 ms 丟掉。Basic Pitch 的 amplitude 實際上是模型信心值，不是音量。
- 依賴：basic-pitch 0.4.0（Apache 2）連帶 TensorFlow 2.15，numpy 因此降到 1.26（現有測試全過；09/10 若有套件要求 numpy≥2 會衝突）。resampy 0.4.2 仍匯入 pkg_resources，因此鎖 setuptools<81。TensorFlow 在容器內看不到 GPU（目前 CPU 已夠快，不處理）。
- 計時不含模型載入，正式計時前先暖機一次。
- 結果（29 段，平均）：F-measure 對標記者 1 為 0.48、對標記者 2 為 0.49（人類上限 0.74）；音高序列相似度 0.57 / 0.63；每段約 0.3 秒。單一聲部整理改成逐時間點前後分數幾乎不變，差距主要來自模型本身。
- 指令：`python -m dizi_score.benchmark basic-pitch`、`python -m dizi_score.benchmark all`（人類上限加所有方法）；各片段辨識結果存在 `output/transcriptions/<方法>/`。

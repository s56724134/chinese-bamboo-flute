# 08: Basic Pitch 加入評分

**What to build:** 定義辨識方法的共同介面（音檔進、音符事件清單出），並以 Basic Pitch 實作；它在評分用片段上的兩層分數與執行時間出現在報告中。

**Blocked by:** 07 評分工具與人類上限報告

**Status:** ready-for-agent

- [ ] 辨識介面可讓之後的 pYIN、CREPE、RMVPE 直接加入
- [ ] Basic Pitch 同時輸出多個重疊的音時，只保留每個時間點最主要的一個
- [ ] 報告新增 Basic Pitch 對兩位標記者的分數與執行時間
- [ ] 若笛子冒煙測試錄音存在，能在上面跑出合理數量的音符事件（慢速測試，可單獨略過）

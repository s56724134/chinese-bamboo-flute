# Score Model 使用自訂 dataclass，而非 music21 Stream 或 MusicXML

Score Model 是 PDF、MIDI、MP3 共用的核心資料結構。我們以自訂的精簡 Python dataclass 實作它，再透過轉換器輸出到 music21、MIDI 與 jianpu-ly，不直接採用 music21 Stream，也不以 MusicXML 作為內部格式。原因：music21 Stream 龐大、不易單元測試，也沒有存放笛調、筒音、指法等中國笛專用資訊的位置；自訂模型小而可控，未來也容易序列化成 JSON，交給 ASP.NET Core 或前端使用。MusicXML 只作為輸出格式之一。

模型內容的兩個關鍵選擇：

- 音符儲存**實際音高**（MIDI 音高編號），不存簡譜音級；簡譜的 1～7、八度與升降記號在渲染時依譜調換算。如此 MIDI 與示範音檔可直接使用，更換筒音或笛調時只需重新換算。
- 音符只記錄起始拍與時值（以分數表示的拍數），**不儲存小節線**；渲染時依拍號切分小節，跨小節的音自動拆分並加連音線。

決定日期：2026-12-22

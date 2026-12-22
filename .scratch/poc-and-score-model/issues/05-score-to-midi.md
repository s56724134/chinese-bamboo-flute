# 05: 樂譜輸出 MIDI

**What to build:** 同一份樂譜可輸出 MIDI，讓簡譜與 MIDI（以及日後的示範音檔）永遠來自同一份編譜結果。

**Blocked by:** 02 最小樂譜到簡譜 PDF

**Status:** resolved

- [x] 拍依 BPM 換算成秒，音高照實際音高寫入
- [x] 單一音軌，使用固定的長笛類音色作為暫時的示範
- [x] 寫出後讀回，每個音的音高與起訖秒數符合預期（有測試）

## Comments

2026-12-22 完成（TDD，測試介面為 seam 1：樂譜 → MIDI，寫出後以 pretty_midi 讀回）。容器內 78 個測試全數通過。

- 加入依賴 pretty_midi 0.2.11（MIT，連帶 mido、numpy）。
- 拍 × 60 / BPM 換算成秒；單一音軌、GM Flute 音色（第 6 步改用笛子 SoundFont）、固定力度 100；BPM 與拍號都寫進檔案。
- 經雙軸 code review 後修正：MIDI 原本一律標成 4/4（pretty_midi 的預設），改為寫入樂譜的拍號；補上同音高首尾相接的測試；力度改為具名常數。
- 未處理：兩個測試檔各有一份 `make_score`，等第三個輸出模組出現時再移到 `tests/conftest.py`。

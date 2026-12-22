# 中國笛 AI 自動編譜系統 — MVP 開發規劃

更新日期：2026-12-22

## 1. 需求與產品定位

使用者聽到一首喜歡的歌曲，只知道曲名，沒有樂譜，希望系統自動搜尋歌曲、取得主旋律，生成適合中國笛演奏的數字簡譜與示範音檔。

這是最終的產品願景。MVP 先從本機音檔做起，以免授權、平台條款與工具穩定性擋住核心 Pipeline 的開發：

- MVP 主要輸入：本機音檔（MP3 / WAV）、笛子調性、筒音設定。
- MVP 後段選配輸入：歌曲名稱、歌手（選填），透過搜尋取得音源（見第 4 節）。
- 初期演奏設定：G 調梆笛、筒音作 2（對應譜調 1 = C，已於 2026-12-22 確認）。
- 輸出：數字簡譜 PDF、MIDI、笛聲 MP3。
- 定位：先完成可自用的 AI Engineering Project，後續延伸至 Applied Machine Learning 與中國笛專用模型研究。
- 本文件為原始專案 Source 的補充規劃；以下技術選型與架構仍屬提案，尚未經實驗驗證。

## 2. MVP 系統流程

虛線為 MVP 後段的選配功能；主要入口是本機音檔。

```mermaid
flowchart TD
    A[輸入曲名與演奏設定] -.-> B[YouTube 歌曲搜尋與版本選擇]
    B -.-> C[取得允許使用的音訊]
    L[本機 MP3 / WAV 與演奏設定] --> D[FFmpeg 音訊處理]
    C -.-> D
    D --> E[Demucs 人聲與伴奏分離]
    E --> F[音符辨識：Basic Pitch 或 f0 追蹤]
    D --> T[節拍偵測：BPM、拍點、拍號]
    F --> G[Music Processing 樂理與節奏修正]
    T --> G
    G --> H[中國笛適配引擎]
    H --> I[統一 Score Model]
    I --> J[數字簡譜 PDF]
    I --> K[MIDI]
    K --> M[FluidSynth + Dizi SoundFont]
    M --> N[FFmpeg 轉換 MP3]
```

## 3. 技術選型

| 功能 | 初步候選技術 | 說明 |
|---|---|---|
| 歌曲搜尋 | YouTube、yt-dlp | 初期可不整合 YouTube Data API |
| 音訊取得 | yt-dlp、本機音檔 | 僅限平台及權利人允許的情況 |
| 音訊處理 | FFmpeg | 格式轉換與前處理 |
| 音源分離 | Demucs | 分離人聲與伴奏 |
| 音符辨識 | Basic Pitch | 取得音高、起始時間、長度；為多音設計 |
| 單音旋律 f0 追蹤 | CREPE、pYIN、RMVPE | 與 Basic Pitch 比較；對滑音、轉音可能較穩，需自行切分音符 |
| 節拍偵測 | librosa beat tracking、beat_this | BPM、拍點、小節線、拍號；節奏量化的前提 |
| 樂理分析 | music21 | 調性、拍號、節奏等分析 |
| MIDI 處理 | pretty_midi | 讀寫與修改 MIDI |
| 中國笛適配 | 自行開發 | 移調、音域、筒音、指法 |
| 簡譜渲染 | 候選：jianpu-ly（基於 LilyPond） | 八度點、減時線、附點、連音線、休止符與 PDF；排版複雜，需及早評估 |
| 辨識評估 | mir_eval、vocadito | 以公開清唱資料集 vocadito 的參考譜評分，計算 note F-measure |
| 笛聲合成 | FluidSynth + Dizi SoundFont | 使用取樣音源合成示範音檔 |
| 未來 AI 合成 | MIDI-DDSP | 研究遷移學習與中國笛專用模型 |
| 初期開發語言 | Python | 先完成 CLI 與核心 Pipeline |
| 開發環境（已確認） | Docker + docker compose、uv | 容器內含 Python 3.11、FFmpeg、LilyPond 並啟用 GPU；Python 套件於容器內以 uv 管理，`pyproject.toml` 與 `uv.lock` 納入版控 |
| 後續 Web 系統 | ASP.NET Core、React | 核心功能穩定後再導入 |

## 4. 歌曲取得策略

歌曲搜尋與音訊取得是不同責任。YouTube 可作為主要搜尋來源，但官方搜尋 API 不提供完整音檔下載能力。

- 初期研究 yt-dlp 的搜尋與音訊取得能力，不依賴多個平台 API。
- 僅在平台及權利人允許的情況下取得音訊；保留本機音檔輸入，避免外部來源阻塞開發。
- 後續可加入合法可用的 MIDI、MusicXML 來源；若已有可靠樂譜，可跳過音訊辨識。
- 不假設任意歌曲都能自動取得完整音檔；授權、平台條款與工具穩定性是未解問題。

## 5. 核心模組責任

| 模組 | 責任 |
|---|---|
| Music Acquisition | 搜尋歌曲、選擇版本、取得可用資料 |
| Music Transcription | 音源分離與音符辨識 |
| Music Processing | 主旋律提取、節奏量化、調性分析、錯誤修正 |
| Dizi Arrangement Engine | 移調、音域檢查、筒音及指法適配 |
| Score Model | 統一音高、節奏、調號、拍號及樂譜資訊 |
| Score Renderer | 輸出數字簡譜 |
| Audio Synthesizer | 根據編譜後 MIDI 生成示範音檔 |

簡譜與示範音檔必須共用同一份編譜結果，避免音高、節奏或移調不一致。

Score Model 是所有輸出共用的核心資料結構，應在實作其他模組前最先定義。已決定採用自訂的精簡 dataclass，再轉換輸出至 music21、MIDI 與 jianpu-ly（見 `docs/adr/0001-custom-score-model.md`）。至少需涵蓋：音高、時值、休止符、調號（1 = 某音）、拍號、BPM、小節及笛子設定（調性、筒音）。音訊合成介面應能替換 SoundFont 與未來 AI 模型，但初期不必過度抽象化。

## 6. 第一版 CLI 使用情境

以下為預期介面，並非已實作指令：

MVP 主要入口（本機音檔）：

```bash
python main.py \
    --input chorus.wav \
    --dizi G \
    --tongyin 2
```

MVP 後段選配入口（曲名搜尋）：

```bash
python main.py \
    --song "Beyond 海闊天空" \
    --dizi G \
    --tongyin 2
```

筒音參數命名為 `--tongyin`，與未來的指法（fingering）標示區分。參數名稱仍屬提案。

預期輸出：

```text
output/
├── source.wav
├── vocals.wav
├── original.mid
├── arranged.mid
├── score.pdf
└── dizi.mp3
```

其中 source.wav、vocals.wav 屬中間產物，是否保留與保存期限需另行決定。

## 7. 開發順序

> **設計狀態（2026-12-22）**：第 1 步（單旋律 PoC）與第 2 步（Score Model、簡譜渲染）的設計已與使用者逐項確認，見下方標示「已確認」的項目、`GLOSSARY.md` 與 `docs/adr/`。第 3 步以後（人聲處理、節拍偵測、笛子適配規則、笛聲合成）刻意暫緩，待 PoC 實驗結果出來再討論，以免在沒有實測數據時做決定。

1. **單旋律 PoC**：以無伴奏的清唱音訊，不經音源分離，比較 Basic Pitch 與 f0 追蹤模型，並以參考譜評估。這樣可以先把「辨識誤差」和「音源分離造成的雜訊」分開。
   - 素材（已確認，2026-12-22 修訂）：正式評分使用公開資料集 vocadito（Zenodo record 5578807，CC BY 4.0）：40 段多語言無伴奏清唱，每段有兩位標記者的音符標記。系統實際辨識的是人聲而非笛聲，笛聲較純、較易辨識，以笛聲評分會高估準確度，也可能選錯方法。使用者吹奏的笛子錄音降級為冒煙測試，只確認流程能跑通，不計分。
   - 附加試跑（已確認，不計分）：另選一首想吹的歌（含伴奏），直接跑 Demucs、辨識與簡譜，只以聽覺與目視檢查效果，作為第 3 步的預習。
   - 完成條件（已確認）：不設準確率門檻；評估工具能以 `mir_eval` 重複計算 note F-measure、各方法皆有分數，並寫下決策紀錄說明第 3 步採用的辨識方式。
   - 比較方法（已確認）：Basic Pitch、pYIN、CREPE；RMVPE 留待第 3 步處理人聲時加入。
   - 評估（已確認）：分兩層。(1) 只比對音高序列、不看時間；(2) 以 `mir_eval` 計算 note F-measure。兩層都以 vocadito 的參考譜為準；兩位標記者之間的分數，作為人類一致程度的參考上限。
   - 音符切分（已確認）：pYIN、CREPE 的 f0 曲線先估算整體音準偏移並校正，再逐點取最接近的半音、合併連續相同半音、丟棄短於約 60 ms 的片段，並於無聲處切斷；參數以 vocadito 的部分片段調整、其餘片段評分，避免過度擬合，效果不足再改進（如加入音量變化偵測起音）。
   - 資料與程式位置（已確認）：vocadito 以下載腳本取得，放在 `data/eval/`，不納入版控；笛子冒煙測試錄音可納入版控；附加試跑的歌曲放在 `data/private/`，以 `.gitignore` 排除。實驗用腳本放在 `poc/`；Score Model、簡譜渲染與評估工具一開始就放在正式套件 `src/dizi_score/` 並撰寫單元測試。
   - 範圍：MVP 的主旋律僅指人聲軌中最主要的單一聲部，不含前奏、間奏的器樂旋律（術語見 `GLOSSARY.md`）。
2. 定義 Score Model，並評估簡譜渲染方案（如 jianpu-ly）。
   - 渲染驗證（已確認）：手寫一份測試譜，涵蓋高低音點、減時線（八分、十六分）、附點、跨小節連音線、休止符、升降記號，以及 2/4、3/4、4/4 拍號；全部正確即採用 jianpu-ly，否則再評估替代方案。
   - 升降記號規則（已確認）：#1、#2、#4、#5 使用升記號，7 降半音寫作 b7。
   - MVP 範圍限制（已確認）：最短到十六分音符，不支援三連音（以最接近的節奏近似）；休止符不儲存，由音符間的空隙於渲染時補上；不記錄滑音、倚音、打音等裝飾音，辨識出的零碎音於後處理時併回主要音符。
3. 選一段真正想吹奏的歌曲副歌，使用合法可用的音源，加入 Demucs，驗證人聲主旋律的辨識效果。
   - 評估資料候選：MIR-ST500 測試集（第 401～500 首中文流行歌，依實際演唱標記音符）。資料集不含音檔，需自 YouTube 取得完整歌曲並分離人聲，部分連結可能失效，授權條件未載明；以實際取得的子集回報分數，並與第 1 步的 vocadito 分數比較，量出音源分離造成的落差。
4. 完成節拍偵測、節奏量化、調性分析與數字簡譜生成。
5. 實作中國笛適配引擎，優先支援 G 調梆笛與筒音作 2。
6. 使用 FluidSynth 與中國笛 SoundFont 合成示範音檔。
7. 整合歌曲名稱搜尋、版本選擇與音源取得；可與核心 Pipeline 驗證分開進行。
8. 核心 CLI 穩定後，再導入 API、前端與必要的資料儲存。
9. 長期研究 MIDI-DDSP、遷移學習與中國笛專用 AI 合成模型。

## 8. 初步難度與風險

| 項目 | 預估難度 |
|---|---|
| 歌曲搜尋 | 2/5 |
| 自動選擇正確版本 | 3/5 |
| 音源分離 | 2/5 |
| 主旋律精準辨識 | 4/5 |
| 節拍與拍號偵測 | 4/5 |
| 節奏與樂理修正 | 4/5 |
| 簡譜排版與 PDF 渲染 | 3/5 |
| 中國笛自動編譜 | 5/5 |
| 基礎笛聲合成 | 2/5 |
| AI 真人笛聲合成 | 5/5 |
| Web 系統整合 | 2/5 |

以上為初步評估，並非實測結果。歌曲搜尋的難度不包含音訊取得與授權問題。

## 9. 下一步：正式定義需求與驗收標準

尚未開始實作。PoC 與 Score Model 的驗收方向已於第 7 節確認；下列整體驗收方向仍待第 3 步以後討論：

- 能找到使用者指定的歌曲版本，無法取得音源時提供明確替代流程。
- 能從測試音訊取得主旋律，並以人工核對的音符與節奏作為參考。
- 簡譜應正確呈現調號、八度、升降音、節奏及休止符。
- 編譜結果應符合指定笛子的音域及筒音設定，並經實際試吹確認。
- PDF、MIDI、MP3 應對應同一份編譜結果。
- 辨識準確率、允許的節奏誤差、演奏難度門檻及效能目標尚待定義。

量化指標提案（數值待實驗後校正）：

| 指標 | 提案 |
|---|---|
| 音符辨識 | 使用 `mir_eval` 計算 note F-measure：onset 容許 ±50 ms、音高容許 ±50 cents；與參考譜比較 |
| 評估資料 | 第 1 步使用 vocadito（無伴奏清唱）；第 3 步候選 MIR-ST500 測試集（需分離人聲）；作為固定的回歸測試集 |
| 演奏可行性 | 試吹時記錄錯音、節奏偏差與不易演奏的位置，作為定性回饋 |

固定的評估資料與指標，可讓每次調整模型或後處理時都有可比較的數字。

## 10. 長期研究方向與限制

第一版不自行訓練中國笛 AI 模型。先使用 SoundFont 驗證功能，再研究 MIDI-DDSP 與中國笛資料集。

目前尚未確認有可直接部署的開源中國笛專用 MIDI-to-audio 模型。SoundFont 的完整授權、音色品質、模型訓練資料及硬體需求也尚待確認。

相關候選工具：
- https://github.com/yt-dlp/yt-dlp
- https://github.com/facebookresearch/demucs
- https://github.com/spotify/basic-pitch
- https://github.com/marl/crepe
- https://github.com/CPJKU/beat_this
- https://github.com/craffel/mir_eval
- https://github.com/ssb22/jianpu-ly
- https://github.com/FluidSynth/fluidsynth
- https://github.com/magenta/midi-ddsp
- https://www.polyphone.io/en/soundfonts/flutes/532-dizi-from-freesound

## 11. 文件維護原則

區分使用者已確認的產品需求、候選技術、架構提案及實驗結果。優先討論設計理由與 trade-offs，再進行實作；不得將未驗證的模型能力或樂理規則視為已確認事實。

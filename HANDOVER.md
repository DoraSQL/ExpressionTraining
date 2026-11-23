# HANDOVER：表達特訓網站改版

- 專案資料夾：`C:\Users\doraw\Desktop\VibeProject\ExpressionTraining`
- 專案內容：一個練表達能力的網站，現在有三種練習：
  1. 「接話練習」：4 個不好接的場面，AI 會批改你的回答。
  2. 「長話短說」：把一段職場狀況寫進 150 格稿紙。
  3. 「三句話說清楚」：用剛好三句話（發生什麼／為什麼重要／要對方做什麼）講完一件事，紅筆標出哪一句沒做到。（2026-11-23 新增）
- 這次的任務：把原本半成品的 Streamlit 網站改成可以放進作品集的版本。改用 FastAPI 後端加純 HTML 前端，版面整個重新設計（紅筆批改、稿紙、暖色）。
- 本檔依 2026-11-23 的實際狀態撰寫。

## 1. 已經完成的部分

所有改版工作都在 git 分支 `redesign` 上。改版前的狀態在 `248f5bc`，打了 tag `backup-before-redesign`。`main` 分支沒有動過。

| 階段 | 內容 |
|---|---|
| 第一階段 | FastAPI 後端（`backend/main.py`、`coach.py`、`llm.py`、`content.py`）和 pytest 測試 |
| 第二階段 | 首頁 `web/index.html`，加上共用的 `web/assets/site.css`、`common.js`、`icon.svg` |
| 第三階段 | 接話練習頁 `web/reply.html` |
| 第四階段 | 長話短說頁 `web/short.html`（150 格稿紙） |
| 第五階段 | 我的紀錄頁 `web/record.html`、`README.md`、`LICENSE`（MIT）、`render.yaml`、`.env.example`、`docs/screenshots/` |
| 2026-11-23（一） | 舊檔整理：舊 Streamlit 版與舊設計文件搬到本機備份資料夾，`requirements.txt` 拿掉 `streamlit`（commit 645f344） |
| 2026-11-23（二） | 新練習「三句話說清楚」後端 + 51 個測試（commit 74ebc76）；前端 `web/three.html`、首頁新區塊、紀錄頁支援、導覽列加「三句話」、README 更新（與本檔一起 commit） |

### 三句話說清楚：怎麼運作

- 後端：`backend/coach.py` 的 `count_sentences`、`evaluate_three`、`next_topic`；題庫 `THREE_TOPICS`（4 題）與提示詞 `THREE_PROMPT` 在 `backend/content.py`；API 是 `POST /api/three`、`POST /api/three/topic`，`/api/meta` 多了 `first_topic`。
- 「每格剛好一句」由程式數（句號、問號、驚嘆號、分號斷句，逗號不算），示範模式也照常檢查。內容好不好才交給 AI。
- 過關條件（AI 模式）：每格剛好一句、三句各 ≥ 60 分、平均 ≥ 70 分。常數 `THREE_PART_PASS_SCORE`、`THREE_PASS_SCORE` 在 `coach.py`。
- AI 的眉批只有在 quote 真的出現在對應那一句時才保留；AI 的參考寫法必須是三格各一句，否則改用內建參考答案。
- 前端 JS 的句數算法（`three.html` 的 `countSentences`）必須和後端 `count_sentences` 保持一致，改一邊要記得改另一邊。

### 舊檔備份

使用者決定**不刪**舊檔，全部搬到本機資料夾 `20261123舊檔備份/`（含 `app.py`、`prompts.py`、`.streamlit/`、`DESIGN-clay.md`、`clay_design_proposal.md`、舊截圖、`scratch/`、`__pycache__/`）。
這個資料夾被 `.gitignore` 的 `*備份*` 規則擋住，**不會進 git、不會被 push**，只存在這台電腦。舊的 Streamlit 檔案在 git 歷史裡（`redesign` 分支之前的 commit）還找得到。

### 驗證結果（2026-11-23 實測）

- `pytest`：100 個測試全部通過（原本 49 個 + 三句話 51 個）。
- 用 Playwright 驅動 Edge 跑 142 項檢查，全部通過。涵蓋：示範模式與假 AI 模式、桌面（1280 寬）與手機（375 寬）、三句話頁完整流程（空白交卷被擋、即時句數、Enter 跳格、兩句被抓、改一改再交、換題）、紀錄頁、首頁、其他頁導覽、無橫向捲動、無 JS 錯誤。
- 測試時抓到並修好：導覽列加到 5 項後手機版橫向多出 22px（改在 `site.css` 讓導覽列在 ≤520px 掉到第二行）。
- 用的是假的 AI，**沒有用真的 Gemini 測過**。

## 2. 做到一半的是什麼、有沒有壞掉的半成品

- 「三句話說清楚」已經做完並驗證，沒有半成品。
- 本檔寫完後會一起 commit；如果你看到 `git status` 不乾淨，先看是不是這次的收尾變更。
- 沒有壞掉的檔案。測試用的本機伺服器（8011、8012 埠）已關閉。

## 3. 還沒執行的任務（依使用者指定的順序）

1. **接下來做另外三個新練習，一個一個做，每個做完就驗證、commit、更新本檔。** 使用者指定的順序：
   1. **補一句所以呢**：給一段只講事實、沒有結論的話，請使用者補一句「所以呢」，說出重點或請求。（說明是 11-18 依名稱補寫的，細節可以跟使用者確認）
   2. **贅字獵人**：給一段很囉嗦的話，請使用者把可以刪的字圈出來，再跟參考答案比對。（同上）
   3. **換個人說**：同一件事分別說給主管和朋友聽，練習依對象調整用字和語氣。
   - 做法可以照「三句話說清楚」：後端加 `evaluate_xxx` + 題庫 + 提示詞 + API，前端加一頁，首頁加區塊、導覽列加連結、紀錄頁加類型，先寫測試。
   - 導覽列現在有 5 項，再加會更擠。第 6 項以上要重新想導覽設計：不確定，要看畫面再決定。
2. **合併 `redesign` 回 `main`，等使用者確認一個段落後再 push。** 使用者說「合併，做個段落確定後再 push」。目前還沒合併、還沒 push。是否現在就合併、合併後在哪個分支繼續做新練習：不確定，要問使用者。
3. **用真的 Gemini 金鑰測試。** 到目前為止只用假的 AI。真的 Gemini 回覆格式是否完全符合（尤其三句話新增的 `what/why/ask` 巢狀 JSON）：不確定。
4. **`render.yaml` 還沒有實際部署到 Render 驗證過。** 設定內容是否完全正確：不確定。

## 4. 下次重啟後的第一步

1. 執行 `git status`、`git log --oneline -5`，確認在 `redesign` 分支。
2. 執行 `pytest`，確認 100 個測試通過。
3. 問使用者：這個段落要不要現在就合併回 `main`、要不要 push。
4. 然後開始做下一個新練習「補一句所以呢」。

### 要遵守的規則

- 全程用繁體中文。
- 跟使用者解釋時，把對方當 3 歲小孩，用生活例子。
- **刪除任何檔案前一定要先問使用者。** 使用者偏好用「搬到備份資料夾」取代刪除。
- push 前一定要先得到使用者確認。
- 不要把密碼、API Key 寫進任何檔案或 commit。
- commit 訊息結尾要加 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。

### 怎麼跑、怎麼測試

```
pip install -r requirements-dev.txt
pytest
uvicorn backend.main:app --reload
```

`pytest` 跑自動測試；最後一行啟動網站後，打開 http://localhost:8000。沒有 `.env` 金鑰時是示範模式，不會打分數。要接 AI，就把 `.env.example` 複製成 `.env`，填入 `GEMINI_API_KEY`。

瀏覽器實測（Playwright 驅動 Edge）：每位訪客每分鐘最多批改 10 次，連續重跑測試腳本會撞到上限（回 429），等一分鐘再跑，或每次重啟伺服器。測試腳本是暫時檔，沒有放進專案；要重做的話，需要一個把 `backend.main.app.state.llm` 換成假函式的小啟動檔。

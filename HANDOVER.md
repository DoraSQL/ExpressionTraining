# HANDOVER：表達特訓網站改版

- 專案資料夾：`C:\Users\doraw\Desktop\VibeProject\ExpressionTraining`
- 專案內容：一個練表達能力的網站，現在有四種練習：
  1. 「接話練習」：4 個不好接的場面，AI 會批改你的回答。
  2. 「長話短說」：把一段職場狀況寫進 150 格稿紙。
  3. 「三句話說清楚」：用剛好三句話（發生什麼／為什麼重要／要對方做什麼）講完一件事，紅筆標出哪一句沒做到。（2026-11-23 新增）
  4. 「補一句所以呢」：給一段只有事實的話，補上剛好一句「所以呢」（結論、判斷或建議）。（2026-11-26 新增）
- 這次的任務：把原本半成品的 Streamlit 網站改成可以放進作品集的版本。改用 FastAPI 後端加純 HTML 前端，版面整個重新設計（紅筆批改、稿紙、暖色）。之後再一個一個加新練習。
- 線上網址（Render 免費方案）：https://expression-training.onrender.com/ ，GitHub：`DoraSQL/ExpressionTraining`（`main` 分支）。
- 本檔依 2026-12-09 的實際狀態撰寫。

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
| 2026-11-26 | `redesign` 合併回 `main` 並 push（commit 4857c3c） |
| 2026-11-26 | 新練習「補一句所以呢」：後端 + 36 個測試、前端 `web/sowhat.html`、首頁練習四區塊、紀錄頁支援、導覽列、README（見下方說明；commit `4ebee62`） |
| 2026-12-09 | 部署到 Render（Blueprint 讀 `render.yaml`，自動部署 `main`）；`GEMINI_API_KEY` 在 Render 後台手動填；README 的線上網址改成 Render 新網址 |

### 部署（Render）

- 服務名稱 `expression-training`，Free 方案，Blueprint 管理（改 `render.yaml` 會自動同步）。推 `main` 就會自動重新部署。
- 金鑰只存在 Render 後台的 Environment，不在 repo。部署前掃過全部 git 歷史，沒有金鑰外洩。
- 驗證過：`/`、`/three.html`、`/sowhat.html`、`/record.html` 回 200；`/api/meta` 回 `"mode":"ai"`（代表金鑰有生效）。**沒有實際打過 `/api/reply` 等批改 API**，真 Gemini 回覆格式是否相容：不確定。
- 免費方案閒置約 15 分鐘會休眠，第一次開要等約 50 秒，這是 Render 的限制。
- 舊的 Streamlit 網址（`dorasql-expressiontraining-app-okbaaz.streamlit.app`）已從 README 移除。

### 三句話說清楚：怎麼運作

- 後端：`backend/coach.py` 的 `count_sentences`、`evaluate_three`、`next_topic`；題庫 `THREE_TOPICS`（4 題）與提示詞 `THREE_PROMPT` 在 `backend/content.py`；API 是 `POST /api/three`、`POST /api/three/topic`，`/api/meta` 多了 `first_topic`。
- 「每格剛好一句」由程式數（句號、問號、驚嘆號、分號斷句，逗號不算），示範模式也照常檢查。內容好不好才交給 AI。
- 過關條件（AI 模式）：每格剛好一句、三句各 ≥ 60 分、平均 ≥ 70 分。常數 `THREE_PART_PASS_SCORE`、`THREE_PASS_SCORE` 在 `coach.py`。
- AI 的眉批只有在 quote 真的出現在對應那一句時才保留；AI 的參考寫法必須是三格各一句，否則改用內建參考答案。
- 前端 JS 的句數算法（`three.html` 的 `countSentences`）必須和後端 `count_sentences` 保持一致，改一邊要記得改另一邊。

### 補一句所以呢：怎麼運作（2026-11-26 新增）

- 規格是我（AI）依名稱和「三句話」的做法先擬的，使用者沒有給更細的規格，只說「開始做」。要不要調整：不確定，可以問使用者。
- 後端：`backend/coach.py` 的 `evaluate_sowhat`、`next_sowhat_topic`、`get_sowhat_topic`、`public_sowhat_topic`；題庫 `SOWHAT_TOPICS`（4 題，只有事實、沒有結論，各附一句參考答案）、`SOWHAT_PARTS`、提示詞 `SOWHAT_PROMPT`、`SOWHAT_TOPIC_PROMPT` 在 `backend/content.py`；API 是 `POST /api/sowhat`、`POST /api/sowhat/topic`，`/api/meta` 多了 `first_sowhat`。
- 「剛好一句」沿用三句話的 `count_sentences`，示範模式也照常檢查。
- AI 給兩項分數：`point`（講出重點）、`usable`（對方知道怎麼辦）。過關條件：剛好一句、兩項各 ≥ 60（`SOWHAT_PART_PASS_SCORE`）、平均 ≥ 70（`SOWHAT_PASS_SCORE`）。總分由程式算，不用 AI 給的。
- AI 的眉批只有 quote 真的出現在學員那一句才保留；AI 的參考寫法必須剛好一句且 ≤ 80 字（`SOWHAT_MAX_CHARS`），否則改用內建參考答案。
- 前端：`web/sowhat.html`（JS 的 `countSentences` 和後端、`three.html` 要保持一致）；導覽列「所以呢」已加到全部六個頁面；首頁有「練習四」區塊；紀錄頁的類型代碼是 `sowhat`，統計欄多一格「所以呢最高分」（桌面版統計欄現在是 5 欄）。
- 紀錄的資料格式：`{type:"sowhat", id, title, mode, score, passed, texts:{answer}, result}`。

### 舊檔備份

使用者決定**不刪**舊檔，全部搬到本機資料夾 `20261123舊檔備份/`（含 `app.py`、`prompts.py`、`.streamlit/`、`DESIGN-clay.md`、`clay_design_proposal.md`、舊截圖、`scratch/`、`__pycache__/`）。
這個資料夾被 `.gitignore` 的 `*備份*` 規則擋住，**不會進 git、不會被 push**，只存在這台電腦。舊的 Streamlit 檔案在 git 歷史裡（`redesign` 分支之前的 commit）還找得到。

### 驗證結果

2026-11-23（三句話）：
- 用 Playwright 驅動 Edge 跑 142 項檢查，全部通過（示範／假 AI 模式、桌面與手機、完整流程、無橫向捲動、無 JS 錯誤）。
- 測試時抓到並修好：導覽列加到 5 項後手機版橫向多出 22px（改在 `site.css` 讓導覽列在 ≤520px 掉到第二行）。

2026-11-26（補一句所以呢）：
- `pytest`：136 個測試全部通過（原本 100 個 + 所以呢 36 個）。新測試先看過紅燈（匯入失敗）才實作。
- 用 Playwright 驅動 Edge 跑 61 項檢查，全部通過：示範模式與假 AI 模式；空白交卷被擋、即時句數、兩句被抓、改一改再交、Enter 交卷、換題（含 AI 新題目）、紀錄頁寫入與統計、首頁區塊、六個頁面的導覽連結、375/600/861/900/1024/1280 寬都沒有橫向捲動、無 JS 錯誤。
- 看截圖時抓到並修好：桌面版印章蓋到事實文字（改放在稿線右下角）；紀錄頁統計欄加到 5 欄後文字斷行（調整欄寬與字級）；標題結尾 `」。` 間距怪（拿掉引號）。
- 測試腳本是暫時檔，沒放進專案（在對話的暫存資料夾，可能已被清掉）。
- 用的都是假的 AI，**沒有用真的 Gemini 測過**。

## 2. 做到一半的是什麼、有沒有壞掉的半成品

- 「三句話說清楚」「補一句所以呢」都已經做完並驗證，沒有半成品。
- 本檔寫完後會一起 commit；如果你看到 `git status` 不乾淨，先看是不是這次的收尾變更。
- 沒有壞掉的檔案。測試用的本機伺服器（8021、8022 埠）已關閉。

## 3. 還沒執行的任務（依使用者指定的順序）

1. **接下來做剩下兩個新練習，一個一個做，每個做完就驗證、commit、更新本檔。** 使用者指定的順序：
   1. ~~補一句所以呢~~ ✅ 已完成（2026-11-26）。
   2. **贅字獵人**：給一段很囉嗦的話，請使用者把可以刪的字圈出來，再跟參考答案比對。（說明是 11-18 依名稱補寫的，細節可以跟使用者確認）
   3. **換個人說**：同一件事分別說給主管和朋友聽，練習依對象調整用字和語氣。
   - 做法可以照「補一句所以呢」或「三句話說清楚」：後端加 `evaluate_xxx` + 題庫 + 提示詞 + API，前端加一頁，首頁加區塊、導覽列加連結（六個頁面都要加）、紀錄頁加類型，先寫測試。
   - 導覽列現在有 5 項（接話練習、長話短說、三句話、所以呢、我的紀錄），首頁另外多一個桌面才有的「批改範例」。375 寬實測沒有溢出，但再加一項（第 6 項）會很擠，要重新想導覽設計：不確定，要看畫面再決定。
   - 「贅字獵人」的互動和前面幾個不同（圈字而不是打字），需要新的前端做法：不確定怎麼做最好。
1.5. **導覽列重新設計（等使用者決定要不要做，尚未動工）。** 2026-11-26 討論的提案：
   - 導覽列只寫一次：把練習清單放進 `web/assets/common.js`，六個頁面都從同一份清單產生導覽列（目前每個 HTML 手寫一份，每加一個練習要改六個檔，容易漏）。
   - 把練習收進「練習 ▾」選單：導覽列固定為「表達特訓」「練習 ▾」「我的紀錄」，展開後每項附一句說明。代價是切換練習多點一下。
   - 不建議橫向捲動導覽列（第 6 項以後會被藏起來）。
   - AI 建議在做「贅字獵人」（第 6 項）之前先做。使用者還沒回答要不要現在做：不確定。
   - 預計會動到 `common.js`、`site.css` 和六個 HTML（`index`、`reply`、`short`、`three`、`sowhat`、`record`），做完要重跑瀏覽器檢查（含 375 寬）。
2. ~~**合併 `redesign` 回 `main`，等使用者確認一個段落後再 push。**~~ ✅ 已完成（2026-11-26）。`redesign` 已合併回 `main`（commit `4857c3c`），已 push 到 GitHub。
3. **用真的 Gemini 金鑰測試。** 線上版已是 AI 模式，但還沒人實際在網站上交一次答案。真的 Gemini 回覆格式是否完全符合（尤其三句話新增的 `what/why/ask` 巢狀 JSON）：不確定。
4. ~~`render.yaml` 還沒有實際部署驗證。~~ ✅ 已完成（2026-12-09），服務 Live。

## 4. 下次重啟後的第一步

1. 執行 `git status`、`git log --oneline -5`，確認在 `main` 分支且工作區乾淨。
2. 執行 `pytest`，確認 136 個測試通過。
3. 跟使用者確認「贅字獵人」的規格細節後，開始做。

### 最近一次操作紀錄（2026-12-09）

- 部署前檢查敏感資料（`.env` 被 `.gitignore` 擋住、歷史無金鑰），`pull --rebase` 合併遠端兩個 README commit，`pytest` 136 通過，push `main`（`4ebee62`）。
- 使用者在 Render 後台自己建 Blueprint 並填金鑰，部署成功。README 線上網址更新為 Render 網址並 push。
- 「補一句所以呢」（`4ebee62`）已 push，下方 11-26 紀錄裡「還沒 push」的說法已過期。

### 2026-12-09 後續：等待提示與「AI 沒有回應」問題

- 使用者在線上版試「接話練習」，送出後出現「AI 這次沒有回應」。我用 API 重現：約 46 秒後回 `mode:demo, ai_failed:true`（連續兩次）。代表線上版呼叫 Gemini 失敗或逾時，**不是網路慢**。
- **原因（已查明）：** 看 Render Logs 加本機實測。①程式挑模型時依名字倒序排，挑到免費方案額度是 0 的 `omni` 系列（429）；②一般 `flash` 模型批改這題要 45～88 秒（實測 `gemini-3.8-flash` 61 秒、`3.7-flash` 86 秒、`3.5-flash` 45 秒），超過 `TIMEOUT_MS`（25 秒）就 504。金鑰本身是有效的。
- **修法：** `backend/llm.py` 新增 `rank_models`，跳過 omni／preview／tts／image／latest／pro 等，先用 `flash-lite`（實測 `3.5-flash-lite` 約 3～4 秒、`3.1-flash-lite` 約 2.5 秒），再用一般 flash；新增 `tests/test_llm_pick.py`（共 140 個測試）。本機用真金鑰跑 `evaluate_reply` 成功，約 3～5 秒、分數與評語合理。
- **AI 失敗提示文案（2026-12-09）：** 使用者指定把「AI 這次沒有回應」換成「AI 教練今天講評太多，不小心「燒聲」了 🗣️／讓它先去喝杯澎大海休息一下！⋯」（使用者先給過一版貓咪換裝主題，隨後改成這版）。文案寫在 `web/assets/common.js` 的 `AI_DOWN_TITLE`／`AI_DOWN_TEXT`，由 `ET.setDemoNote(el, aiFailed, demoText)` 顯示，四個練習頁共用。這版文案沒有提到「額度」或「明天」，所以不論是額度用完或 Gemini 暫時太忙都說得通。
- **自動挑模型（2026-12-09 加）：** `backend/llm.py` 的 `ModelPool` 記住每個模型的狀況。壞掉的先躲開：404／額度為 0 躲 6 小時、一般 429 躲 2 分鐘、金鑰類錯誤躲 10 分鐘、503／逾時／空回應第一次躲 1 分鐘（連續失敗加倍，上限 10 分鐘）；成功的排最前面；模型清單每 30 分鐘重新抓一次（`REFRESH_SECONDS`）；單一模型最多等 15 秒（`TIMEOUT_MS`）、一次請求總共最多等 35 秒（`TOTAL_BUDGET_S`）、最多試 4 個（`MAX_MODELS_TO_TRY`）。全部都在躲時，會硬挑最快恢復的那一個試。狀態存在記憶體，服務重啟就重來。測試 `tests/test_llm_pool.py`（假時鐘、假模型）。用真金鑰、故意把 omni 排第一實測：第一次請求多花 0.2 秒、之後都不再碰它，每次約 2 秒。
- 這套機制**沒辦法解決**：Render 免費方案閒置休眠（第一次開約 1 分鐘）、Gemini 全部模型同時掛掉、免費額度每日用完。前兩者要靠外部定時 ping 或付費方案，後者要等隔天或升級 API 方案：不確定使用者要不要做。
- 注意：`gemini-2.5-flash`、`gemini-2.5-flash-lite` 對新用戶已 404 下架，不要手動設成 `GEMINI_MODEL`。模型清單會隨時間變，若又變慢，先看 Render Logs 的「模型 … 失敗」行。
- 本機 Python 連 Google 曾出現 `CERTIFICATE_VERIFY_FAILED`（本機憑證問題，不影響 Render）；測試時是把 Windows 憑證匯出成 PEM 並設 `SSL_CERT_FILE`。**沒有查明本機憑證問題的根本原因：不確定。**
- 「換一題」（長話短說、三句話、所以呢）也會請 AI 現寫題目，以前只有標題小字變「換題中⋯⋯」，看起來像當機。現在按鈕變「AI 出題中⋯⋯」、停用，下方顯示已等待秒數（`ET.startWait(buttons, notice, demoLabel, "出題")`，第一個參數可傳按鈕陣列；`ET.stopWait` 會把按鈕文字還原）。真 AI 出題實測約 2～8 秒（`3.5-flash-lite` 偶爾回 503，會自動換下一個模型）。用假 AI 延遲 3 秒、Playwright 驅動 Edge 驗證過三個頁面。
- 「規則」區塊（`sowhat.html`、`three.html` 左欄）改版：每條拆成圓圈編號＋粗體重點（關鍵詞紅色）＋一行灰色補充說明，文案同時改短。樣式在各頁自己的 `<style>`（`.rules`、`.no`），兩頁要一起改。桌面 1375 與手機 375 寬用 Playwright 截圖檢查過，無溢出；`three.html` 只檢查溢出，沒有逐項看截圖：不確定。
- **字體（2026-12-09）：** 使用者覺得小字不清楚，改成內文用思源黑體（`site.css` 新增 `--sans`，`body` 改用它；六個 HTML 的 Google Fonts 連結多載入 `Noto Sans TC`）。大標題（`h1/h2/h3`、`.mast .name`、`.said`、`.closing`、`.title`、`.draft p.sentence`）維持宋體 `--serif`，紅筆手寫字維持楷體 `--hand`。規則區補充說明由灰色改成 `--body` 深褐、字放大到 .96rem。想整站全改黑體：把 `site.css` 裡 `h1, h2, h3, .mast .name…` 那一行刪掉。截圖看過 `sowhat`、`index`；其他頁面只確認內文字體已變、無溢出、無 JS 錯誤，沒有逐頁細看：不確定。
- 前端加等待提示：`web/assets/common.js` 新增 `ET.startWait` / `ET.stopWait`，四個練習頁送出後按鈕改「AI 批改中⋯⋯」，下方顯示「AI 批改中，通常需要 10～30 秒，請耐心等候（已等待 N 秒）⋯⋯」，結束自動收起；示範模式不顯示秒數。頁尾的「AI 批改中」其實是模式標籤（一直顯示），不是載入狀態。
- 用 Playwright 驅動 Edge 搭配故意延遲 4 秒的假 AI 驗證過接話練習頁；**其他三頁（短、三句、所以呢）只改了同樣的程式，沒有逐頁實測**：不確定。

### 2026-12-09 後續二：外部監測（使用者自己在網頁上操作，沒有改程式）

- **Render 的服務名稱與網址維持原本的 `expression-training`，沒有改。** 下次 push 後請到 Render 後台確認有正常觸發自動部署：不確定。
- **UptimeRobot 監測（免費方案）：** 使用者建了一個 HTTP 監視器，監看 `https://expression-training.onrender.com`，每 5 分鐘檢查一次，掛掉會寄電子郵件提醒；目的是定時 ping，避免 Render 免費方案閒置 15 分鐘後休眠。建立後畫面顯示 Up、可用率 100%。引導流程中的「狀態頁面」（公開 status page）使用者選擇跳過，沒有建立。帳號與登入資料不寫在這裡。
- **UptimeRobot 的限制（不確定）：** Render 免費方案每月有固定運行時數上限，常駐保持喚醒會多吃時數，使用量沒有查過。UptimeRobot 免費方案的條款與是否長期有效：不確定。若不想常駐，到 UptimeRobot 把監視器暫停即可（這是使用者的外部帳號，AI 不能代操作）。
- 先前第 3 節提到的「前兩者要靠外部定時 ping」現在已用 UptimeRobot 處理；Gemini 全部掛掉與每日免費額度用完仍沒有解法。

### 先前操作紀錄（2026-11-26）

- **已完成合併與 Push**：`redesign` 分支已合併回 `main`（commit `4857c3c`），並已推播至 GitHub `origin/main`（`248f5bc..4857c3c`）。
- **已完成「補一句所以呢」**：後端、36 個測試、前端頁面、首頁區塊、紀錄頁、導覽列、README 全部做完並驗證（見上方「驗證結果」）。
- **commit 與 push 狀態**：「補一句所以呢」已 commit（`e110e40`）；**還沒 push**，要先問使用者。之後只有 `HANDOVER.md` 有改動（記錄討論內容）、尚未 commit；`conversation.md` 不進 git。
- **之後的討論（沒有改程式）**：使用者問了兩件事，AI 都只給了建議，使用者尚未決定：①導覽列怎麼改才不會越加越擠（見第 3 節 1.5）；②新功能要一個一個測還是一次做完（見「要遵守的規則」）。
- **等使用者回覆的事**：要不要現在做導覽列重新設計；要不要 push `e110e40`；「贅字獵人」的規格細節。
- 對話紀錄已追加到 `conversation.md` 第二十二節。

### 要遵守的規則

- 全程用繁體中文。
- 跟使用者解釋時，把對方當 3 歲小孩，用生活例子。
- **刪除任何檔案前一定要先問使用者。** 使用者偏好用「搬到備份資料夾」取代刪除。
- push 前一定要先得到使用者確認。
- 不要把密碼、API Key 寫進任何檔案或 commit。
- commit 訊息結尾要加 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。
- **開發節奏（2026-11-26 AI 的建議，使用者尚未明確回覆採用，不確定）：** 新功能一個一個做。每個做完，AI 自己跑自動測試和瀏覽器檢查、commit、更新本檔；使用者只需看「畫面順不順眼」「玩法是不是想要的」，回「可以」再做下一個。玩法很像的功能可以一起規劃。
- 私人紀錄檔 `conversation.md` 被 `.gitignore` 擋住，不進 git；每個階段結束也要追加一節，格式照檔案最後幾節。

### 怎麼跑、怎麼測試

```
pip install -r requirements-dev.txt
pytest
uvicorn backend.main:app --reload
```

`pytest` 跑自動測試；最後一行啟動網站後，打開 http://localhost:8000。沒有 `.env` 金鑰時是示範模式，不會打分數。要接 AI，就把 `.env.example` 複製成 `.env`，填入 `GEMINI_API_KEY`。

瀏覽器實測（Playwright 驅動 Edge）：每位訪客每分鐘最多批改 10 次，連續重跑測試腳本會撞到上限（回 429），等一分鐘再跑，或每次重啟伺服器。測試腳本是暫時檔，沒有放進專案；要重做的話，需要一個把 `backend.main.app.state.llm` 換成假函式的小啟動檔。

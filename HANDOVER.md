# HANDOVER：表達特訓網站改版

- 專案資料夾：`C:\Users\doraw\Desktop\VibeProject\ExpressionTraining`
- 專案內容：一個練表達能力的網站，有兩種練習。「接話練習」是 4 個不好接的場面，AI 會批改你的回答。「長話短說」是把一段職場狀況寫進 150 格稿紙。
- 這次的任務：把原本半成品的 Streamlit 網站改成可以放進作品集的版本。改用 FastAPI 後端加純 HTML 前端，版面整個重新設計（紅筆批改、稿紙、暖色）。
- 本檔依 2026-11-18 檢查的實際狀態撰寫。

## 1. 已經完成的部分

所有改版工作都在 git 分支 `redesign` 上，共 6 個 commit。改版前的狀態在 `248f5bc`，打了 tag `backup-before-redesign`。`main` 分支沒有動過。

| commit | 內容 |
|---|---|
| d8d83b5 | 第一階段：FastAPI 後端（`backend/main.py`、`coach.py`、`llm.py`、`content.py`）和 49 個 pytest 測試 |
| 6e66fcd | 第二階段：首頁 `web/index.html`，加上共用的 `web/assets/site.css`、`common.js`、`icon.svg` |
| c3b8d25 | 第三階段：接話練習頁 `web/reply.html` |
| a1f85c3 | 第四階段：長話短說頁 `web/short.html`（150 格稿紙） |
| 394b0f6 | 第五階段（一）：我的紀錄頁 `web/record.html` |
| 448d5fe | 第五階段（二）：重寫 `README.md`、新增 `LICENSE`（MIT）、`render.yaml`、`.env.example`、`docs/screenshots/` |

另外還有兩份文件，都已經 commit：

- `OptimizationPlan.md`：使用者核准的改版計畫。
- `design-preview/`：三個首頁設計樣品，加上兩個暖色版本。

上次中斷前做過的驗證：

- pytest 49 個測試全部通過。
- 用 Playwright 驅動 Edge 跑頁面檢查，示範模式、假 AI 模式、電腦版、手機版（375 寬）都跑過：接話頁 34/34，長話短說頁 49/49，紀錄頁 16/16。
- 這些是上次的結果，本次沒有重跑。

## 2. 中斷時正在改的檔案、有沒有壞掉的半成品

- `git status` 顯示 working tree clean，沒有任何未 commit 的修改。
- 中斷時沒有正在改的程式檔，也沒有半成品。
- 中斷時正在等使用者回答「舊檔案要不要刪」，還沒開始刪任何東西。

## 3. 中斷時有沒有造成錯誤或檔案毀壞

無。git 狀態乾淨，最後一個 commit 是 448d5fe。上次結束前，測試用的本機伺服器都已經關掉。

## 4. 還沒執行的任務

1. **整理舊檔案，必須等使用者決定**，不可以自行刪除。候選分兩類：
   - **A. 在 git 裡的舊程式**：
     - `app.py`、`prompts.py`、`.streamlit/config.toml`：舊的 Streamlit 版。如果刪掉，要一併把 `requirements.txt` 裡的 `streamlit` 拿掉。
     - `DESIGN-clay.md`、`clay_design_proposal.md`：舊的設計文件。
   - **B. 只在本機、沒進 git 的檔案**（刪了就找不回來）：
     - 根目錄的舊截圖：`bug_*.png`、`screenshot_*.png`、`current_screen*.png`、`final_all_verified.png`。
     - `scratch/`、`__pycache__/`。
   - **建議保留**：`工作進度報告-*.md`、`conversation.md`、`UI風格提案/`、`歷史資料/`、`static/clay_cat_avatar.jpg`、`design-preview/`。
2. **用真的 Gemini 金鑰測試。** 到目前為止只用假的 AI 測過。真的 Gemini 回覆格式是否完全正確：不確定。
3. **`redesign` 分支還沒合併回 `main`，也還沒 push。** 要等使用者指示。
4. **`render.yaml` 還沒有實際部署到 Render 驗證過。** 設定內容是否完全正確：不確定。
5. **新練習的點子還在等使用者核准，尚未實作。** 2026-11-18 查過對話原始紀錄：當初那份點子清單還沒送出，就因為額度用完被打斷了，所以完整清單其實從來沒有寫出來過。目前的候選點子如下：

   | 點子 | 來源 | 說明 |
   |---|---|---|
   | 三句話說清楚（推薦） | 11-17 最終回報 | 用剛好三句話講完一件事：發生什麼、為什麼重要、要對方做什麼。紅筆標出哪一句沒做到。紀錄裡只有名稱，這段說明是 11-18 依名稱補寫的 |
   | 補一句所以呢（推薦） | 11-17 最終回報 | 給一段只講事實、沒有結論的話，請使用者補一句「所以呢」，說出重點或請求。說明同樣是 11-18 補寫的 |
   | 贅字獵人 | 11-17 中途說明 | 給一段很囉嗦的話，請使用者把可以刪的字圈出來，再跟參考答案比對。當時建議做完四頁、還有時間再做。說明同樣是 11-18 補寫的 |
   | 換個人說 | **11-18 新提，不是當初的點子** | 同一件事分別說給主管和朋友聽，練習依對象調整用字和語氣 |

   這是候選點子清單，不是原本確定的四個點子。「四個」這個數字只來自自動摘要，原始紀錄找不到。前三個名稱在舊紀錄找得到；「換個人說」是 2026-11-18 新想的。是否採用由使用者決定。

## 5. 下次重啟後的第一步

1. 先執行 `git status`，確認在 `redesign` 分支而且狀態乾淨。
2. 問使用者三件事：
   - 舊檔案的 A 類和 B 類要不要刪。
   - 要不要合併回 `main`、要不要 push。
   - 要不要做新練習。
3. 等使用者回答再動手。

### 要遵守的規則

- 全程用繁體中文。
- 跟使用者解釋時，把對方當 3 歲小孩，用生活例子。
- 刪除任何檔案前一定要先問使用者。

### 怎麼跑、怎麼測試

```
pip install -r requirements-dev.txt
pytest
uvicorn backend.main:app --reload
```

`pytest` 跑自動測試；最後一行啟動網站後，打開 http://localhost:8000。沒有 `.env` 金鑰時是示範模式，不會打分數。要接 AI，就把 `.env.example` 複製成 `.env`，填入 `GEMINI_API_KEY`。

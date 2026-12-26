# 📣 社團活動公告整理器

期中個人小專題（第 8 週）。把社團群組裡雜亂的活動公告，整理成「我要做什麼、何時截止、還缺什麼資訊」。

- **App 網址（Streamlit Community Cloud）**：https://115-1ai-generated-applications-gcwmah7d25rvbpkka9mus7.streamlit.app/
- **雲端驗收日期／結果**：2026-12-27，可正常運作；加入相對時間規則後重測「資訊不足」通過
- **部署設定**：Repo `a113222008-collab/115-1_AI-Generated-Applications`、分支 `main`、Main file path `Midterm-Mini-Project/app.py`、Python `3.14`

## 1. 使用者與問題

**使用者**：想參加社團活動的大學生。
**問題**：公告常夾在 LINE／IG 長訊息裡，日期、費用、報名連結、截止時間散落各處；更常見的是「某個關鍵資訊根本沒寫」，同學得到處問。
**這個工具做的事**：貼上公告 → 整理成可行動的清單，並**明確列出公告沒寫的資訊**，而不是讓模型猜。

## 2. 為什麼用 Pydantic（而非 JSON Schema）

- 欄位定義與 Python 型別是同一份（`ClubNoticeResult`），改欄位時只改一處，降低「Schema、檢查、顯示」三處不同步的風險。
- 使用 `client.responses.parse(text_format=ClubNoticeResult)`，SDK 會轉成 strict 的 JSON Schema 並解析成物件，再用 `model_dump()` 轉成 dict。
- `extra="forbid"` 禁止多餘欄位；所有欄位皆必填（沒有預設值）。

## 3. 輸入與輸出欄位

**輸入**：一段公告原文（上限 6000 字，空白不送）。

| 欄位 | 型別 | 為什麼需要 |
|---|---|---|
| `event_name` 活動名稱 | str | 一眼確認是哪個活動 |
| `when_where` 時間與地點 | str | 決定能不能去；缺的部分註明「未提及」 |
| `action_items` 我需要做什麼 | list[str] | 報名、繳費、攜帶物品等下一步 |
| `deadlines` 截止時間 | list[str] | 錯過就不能參加，需獨立凸顯 |
| `missing_info` 公告沒寫、需要再問的事 | list[str] | 本工具的核心：不補造，只標出缺口 |

規則（寫在 `core.py` 的 `INSTRUCTIONS`）：只依原文、缺漏填「原文未提及」或空清單、不補造日期／費用／人名。

## 4. 安裝與啟動（本機）

```bash
cd Midterm-Mini-Project
python3.14 -m venv .venv          # 專案自己的虛擬環境，不與系統 Python 混用
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

設定金鑰（擇一，皆不會被提交）：

- 複製 `.env.example` 為 `.env` 並填入 `OPENAI_API_KEY`；或
- 複製 `.streamlit/secrets.example.toml` 為 `.streamlit/secrets.toml` 並填入。

```bash
streamlit run app.py
```

離線檢查（0 次真實請求）：`python test_offline.py`

## 5. 操作範例

1. 左側先**不要**開 API，按「完整公告」載入虛構範例並送出 → 出現「API 目前是關閉的」，0 次請求。
2. 開啟「啟用 OpenAI API」，再送出 → 最多 1 次請求，顯示五個欄位。
3. 展開「對照原文」，逐欄核對。
4. 按「資訊不足」載入 `sample_data/incomplete.txt` 再送出 → 期望 `missing_info` 列出時間、地點、報名方式等，且不補造。

## 6. 安全與成本

- 金鑰只放 `.env` 或 Secrets；`.gitignore` 排除 `.env`、`.streamlit/secrets.toml`、`.venv/`、`__pycache__/`。
- API 預設關閉；空白／過長／缺金鑰都在請求**前**停止。
- 每次有效提交最多 1 次請求，`max_retries=0`，timeout 60 秒。6000 字是成本護欄，不是 token 上限。
- 新提交會先清掉舊結果，失敗時只顯示錯誤，不會留著舊的成功結果。
- 回應未完成、拒答、解析失敗、欄位檢查失敗都視為失敗，不呈現部分結果。

## 7. 測試狀態（如實記錄；未測就填「未測」）

| 項目 | 狀態 | 說明 |
|---|---|---|
| 空白／6001 字不請求 | 離線腳本通過 | `test_offline.py`，只證明輸入檢查 |
| 失敗分流（未完成／拒答／非結構化結果／例外／欄位不符） | 離線腳本通過 | 使用**假回應**，不是模型成果 |
| 正常公告真實呼叫 | 通過 | 2026-12-27，gpt-5.4-mini，1 次請求。input：`sample_data/normal.txt`；output：五欄皆有結果。逐欄核對：活動、時間地點、待辦、截止時間與原文一致；名額 25 人未呈現（無對應欄位） |
| 資訊不足真實呼叫 | 部分通過 | 2026-12-27，gpt-5.4-mini，1 次請求。input：`sample_data/incomplete.txt`；缺漏有列出、未補造日期地點，但原文的「下週」未呈現在時間欄。之後已在 `INSTRUCTIONS` 加入相對時間規則，重測結果見下方 |
| 資訊不足再次實測 | 未通過 | 2026-12-26，使用者回報畫面結果：「時間與地點」仍為「原文未提及」，「下週」未呈現；缺漏列出日期、時間、地點、報名方式、費用，未補造。測試時相對時間規則尚未提交，新規則重測結果見下方 |
| 完整公告再次實測 | 通過 | 2026-12-26，使用者回報畫面結果：活動、時間地點、待辦、截止時間與原文一致；缺漏顯示「公告資訊看起來齊全」 |
| 雲端部署與真實呼叫 | 通過 | 2026-12-27，Streamlit Community Cloud，左側開啟 API 後送出上述兩個範例，共 2 次請求（加入相對時間規則前的版本） |
| 雲端空白／過長 | 通過 | 2026-12-26，空白顯示「離線檢查：請先貼上公告原文（目前是空白）。」；6008 字顯示超過上限 6000 字 |
| 無痕視窗開啟網址 | 通過 | 2026-12-26，可開啟 |
| 相對時間規則重測 | 通過 | 2026-12-27，gpt-5.4-mini，1 次請求。input：`sample_data/incomplete.txt`；「時間與地點」顯示「下週，地點原文未提及」；缺漏列出地點、報名截止時間、費用、活動日期、活動時間，未補造 |
| 舊結果清除 | 通過（雲端） | 2026-12-27，先成功整理「資訊不足」，再送三個空白；只顯示「離線檢查：請先貼上公告原文（目前是空白）。」，舊結果消失 |
| 缺金鑰行為 | 通過（雲端） | 2026-12-27，尚未設定 Secrets 時顯示「找不到 OPENAI_API_KEY」，0 次請求 |

詳細紀錄見 `第08週_課堂簡化版_專題設計與驗收紀錄.md`。

## 8. 限制

- 格式合格不代表事實正確，需自行對照原文。
- 圖片公告（海報）不支援；本週只處理貼上的文字。
- 模型可能把「明天」「週五」這類相對時間照抄，不會換算成日期。

## 9. AI 協助紀錄

- AI 協助：產生程式與文件初稿（使用 Claude）；Claude 協助測試、排查部署錯誤、加入相對時間規則、修正路徑與整理測試紀錄。
- 我自己修改／驗證：資料夾改名、Streamlit Cloud 部署與 Secrets 設定、正常與資訊不足兩筆雲端真實呼叫。
- 測試資料皆為虛構，已於檔案內標示。
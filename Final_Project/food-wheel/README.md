# 外食決策轉盤

不知道吃什麼？打一句「100 元以內、不吃辣」，App 幫你篩出店家，再用轉盤抽一家。

- 雲端 App：https://foodwheel1111.streamlit.app/
- GitHub Repo：https://github.com/a113222008-collab/GenAI

## 功能
- 用日常用語篩選預算、步行時間、類別、不吃辣
- 轉盤從候選店家中抽一家
- 查看候選清單，隨時恢復全部店家

## 使用方式
1. 在「想吃什麼」輸入條件，例如「走路 10 分鐘內的麵食」
2. 按「篩選店家」
3. 按「轉！」看結果

每次開啟網頁可篩選 10 次，轉盤不限次數。

## 安裝與啟動
需要 Python 3.11 以上。在本資料夾（`food-wheel/`）執行：

```bash
python -m pip install -r requirements.txt
cp .env.example .env        # Windows：Copy-Item .env.example .env
python -m streamlit run app.py
```

啟動前打開 `.env` 填入 OpenAI API 金鑰。沒有金鑰也可以取消勾選「啟用 OpenAI API」試用畫面，此時只認得固定寫法，不使用 AI。

### 部署
在 Streamlit Community Cloud 選此 Repo，主程式填 `food-wheel/app.py`，Secrets 填入：

```toml
OPENAI_API_KEY = "你的金鑰"
OPENAI_MODEL = "gpt-6-luna"
```

## 架構
Streamlit 畫面 + OpenAI Responses API（Function Calling）+ CSV 店家資料。模型只負責理解條件與說明結果，篩選和抽選由程式執行。詳細介面見 [SPEC.md](SPEC.md)。

| 檔案 | 用途 |
|---|---|
| `app.py` | 畫面、模型呼叫、篩選、轉盤 |
| `restaurants.csv` | 店家資料 |
| `requirements.txt` | 套件版本 |
| `.env.example` | 金鑰設定範本 |
| `期末驗收表.md`、`AI使用紀錄.md` | 驗收結果、AI 使用說明 |

## 限制
- 店家目前是**虛構範例資料**，不含即時營業時間
- 清單沒有的條件（例如「清淡」）無法篩選
- 沒有「拉麵」這類細項類別，可能篩出整個大類
- 模型可能理解錯誤，請以候選清單為準
- 重新整理後次數會歸零，需另在 OpenAI 後台設用量上限

## 成本估算
以 `gpt-6-luna` 每百萬 token 輸入 US$0.10、輸出 US$0.50 計（2026/12/25 查詢）。每次篩選 2 次呼叫、約輸入 2,000 與輸出 600 token，約 US$0.0005；500 次約 US$0.25。token 數為估計值。

## 金鑰安全
`.env` 不可推上 GitHub。clone 後請在 Repo 根目錄執行一次 `git config core.hooksPath .githooks`。報告結束後移除雲端金鑰或關閉 App。
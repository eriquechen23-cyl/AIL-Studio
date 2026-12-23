# AIL Studio · Desktop preview

離線的 Entity 關係圖編輯器。[下載 Windows x64 預覽版（未簽章）](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.7.0-alpha.1/AIL-Studio.exe)，直接執行，免安裝 Python。

從原始碼啟動時，Windows 請安裝含 Tk 的 Python 3.12，解壓縮後雙擊 Start.bat，或執行 `py -3 studio.py`。其他系統可用含 Tk 的 Python 3 執行 `python3 studio.py`。

## 繁體中文 / English

點選工具列右上角的 **English** 或 **繁體中文** 即可切換。語言偏好儲存在本機，重新開啟後仍會保留。介面、之後開啟的內建範例與 Markdown 指引會使用選定語言。既有專案的標題、敘述和關係名稱保持原文。

Use **English** or **繁體中文** in the top toolbar. The app remembers your selection locally. The interface, newly opened examples and exported instructions follow your selection. Your project text stays unchanged.

## 從畫布到可執行的專案

兩支 GIF 前段錄製 AIL Studio 操作。後段模擬附加 SPEC.md、請 Codex 製作專案、執行示範與查看輸出。結果使用虛構測試資料，未實際向 Codex 或證交所傳送資料。

The GIFs show the editor followed by a simulated Codex handoff and sample outputs. No files are sent to Codex.

1. 打開左下角的範例，點 START 閱讀情境。逐一點選 Entity，確認標題和敘述。
2. 按「平行預演」檢查順序和匯合條件。按「儲存」保留可編輯的 `.ail`。
3. 按右上角「匯出 Agent 文件」，將節點、敘述與關係彙整成一份 `.md`。加上實作目標與驗收條件，或直接使用下面附好的完整範本。
4. 選一個工具交付文件。在空白專案資料夾建立 `SPEC.md`，貼入完整範本內容，或將下載的檔案改名為 `SPEC.md`。每個範例各用一個資料夾。

| 交付對象 | 操作方式 |
| --- | --- |
| Codex | 在包含 SPEC.md 的專案開啟任務，貼上以下提示詞。 |
| Claude | 使用 Claude Code 時在專案目錄啟動。使用對話介面時附上 SPEC.md。 |
| Gemini | 使用 Gemini CLI 時在專案目錄啟動。使用對話介面時附上 SPEC.md。 |

### 可直接貼上的實作提示詞

```text
請閱讀 SPEC.md，依照實作目標直接完成這個專案。
每個 Entity 的標題與敘述代表使用者要完成的步驟。依 wait_for_all 判斷前置條件，
允許沒有相依關係的步驟獨立進行，所有前置步驟完成後才能進入匯合節點。
請用 Python 3.12 建立 main.py、test_main.py、README.md。先用 --demo 驗證模擬資料，再串接公開 API。
依 SPEC.md 的驗收條件逐項測試，列出成功、失敗及未執行的項目。
若無法直接寫入檔案，請按檔名分段輸出完整內容。無法執行的測試請提供手動驗收步驟。
```

完成後在各自的專案資料夾執行下方指令。確認模擬結果後，移除 --demo 即可請程式讀取證交所資料。若結果不符，把輸入、預期結果及實際結果交回同一個 Agent 修正。AIL Studio 不會自行傳送規格或呼叫模型。

## 範例一｜台股收盤價下載器

輸入多個股票代號，從 [TWSE OpenAPI](https://openapi.twse.com.tw/) 抓取最近一期日行情，輸出 CSV。資料日期以來源回傳值為準，不提供即時報價。

| Entity 標題 | 敘述 |
| --- | --- |
| 取得行情 | 呼叫 [STOCK_DAY_ALL](https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL)，一次取得整批交易日、代號、名稱、收盤價與成交股數。 |
| 匯出 CSV | 按輸入順序篩選並去重，保留前導零與缺值，輸出 quotes.csv。 |

![匯出 MD、模擬交付 Codex 並預覽 CSV](docs/quotes.gif)

[完整 Markdown 規格](examples/quotes.md) · [下載給 Agent](https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/examples/quotes.md)

```shell
python main.py --demo --codes 0002,0001,0002,9999
```

驗收時應看到兩筆資料，0002 在前且收盤價留空，0001 在後。終端機提示找不到 9999。

## 範例二｜平行抓取行情與產業分類

同時發出兩個 HTTP 請求，等兩份資料都回來，再輸出可依產業篩選的 HTML 報表。

| Entity 標題 | 敘述 |
| --- | --- |
| 取得行情 | 讀取日行情，股票代號 Code 保留為字串。 |
| 取得產業 | 讀取[上市公司基本資料](https://openapi.twse.com.tw/v1/opendata/t187ap03_L)，僅取公司代號與產業別。 |
| 合併報表 | 依代號做左連接，保留全部行情。沒有分類時顯示「未分類」。 |

![平行預演後模擬交付 Codex，查看可篩選的 HTML 報表](docs/industry.gif)

[完整 Markdown 規格](examples/industry.md) · [下載給 Agent](https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/examples/industry.md)

```shell
python main.py --demo
```

打開 report.html，選產業 07 應只看到 0001，選「未分類」應只看到 0002。

兩份範本都使用虛構測試資料。上面的指令適用於 Agent 完成實作後的專案。AIL Studio 本身只預演相依關係。

## 在畫布上建立關係

1. 點「＋ 新增專案」命名，或從左下角選擇範例一或範例二。新專案有唯一 START 入口，只能向外連線。
2. 點一下左側「實體」或拖入畫布，立即建立 Entity 1、Entity 2 等暫名卡片。可以先拉線，之後再選取卡片，在右側修改標題與敘述，按「套用變更」。改名會同步更新連線。
3. 按住來源卡片右側綠點，拖到另一張卡片放開。直接輸入關係名稱，日後點擊線上的文字可修改。需要取消時，拖到空白處再放開。
4. 拖曳空白處平移，滾輪縮放，點「全圖」置中。點左側節點名稱可快速定位。選取節點或關係後用 Delete 刪除，工具列可復原與重做。
5. 儲存 .ail 專案（UTF-8 JSON，含畫布位置）。「匯出 Agent 文件」會將節點敘述、關係與 wait_for_all 前置條件一併另存為 Markdown，供本機 Agent 使用。舊版的欄位、約束及備註會合併顯示在敘述中。

## 平行預演

每條線都代表前置條件，連線名稱只作為說明。各節點只跑一次，有空位時立即啟動所有已就緒的工作，最多同時 8 個。

預演以每個節點 0.8 秒的模擬工作展示排程，不會執行敘述中的指令或連接資料庫。若有迴圈或節點無法從 START 抵達，仍可儲存草稿，預演及匯出前需修正。

## Windows 發布

將整個資料夾內容連同 .github 推到 GitHub。Actions → Windows → Run workflow 可測試打包並下載 artifact。推送 v 開頭的版本標籤會另建草稿 Release。請在 Windows 試跑未簽章的 exe，確認後發布草稿。若 Actions 被停用或限制寫入，請檢查 repo 權限。

本機測試與打包

```powershell
py -3 -m unittest
py -3 -m pip install pyinstaller==6.14.2
py -3 -m PyInstaller --onefile --windowed --name AIL-Studio studio.py
```

# AIL Studio · Desktop preview

離線的 Entity 關係圖編輯器。[下載 Windows x64 預覽版（未簽章）](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.5.0-alpha.1/AIL-Studio.exe)，直接執行，免安裝 Python。

從原始碼啟動時，Windows 請安裝含 Tk 的 Python 3.12，解壓縮後雙擊 Start.bat，或執行 `py -3 studio.py`。其他系統可用含 Tk 的 Python 3 執行 `python3 studio.py`。

## 從畫布到可執行的專案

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
請建立可離線開啟的 index.html，包含完整樣式和互動邏輯，並附使用說明與測試。
依 SPEC.md 的驗收條件逐項測試，列出成功、失敗及未執行的項目。
若無法直接寫入檔案，請按檔名分段輸出完整內容。無法執行的測試請提供手動驗收步驟。
```

完成後在瀏覽器開啟產生的 index.html，依下方情境操作。若結果不符，把輸入、預期結果及實際結果交回同一個 Agent 修正。AIL Studio 不會自行傳送規格或呼叫模型。

## 範例一｜閱讀小卡

先從故事中摘錄一句喜歡的話，再寫下感想。第二個步驟要等第一個步驟完成，適合練習依序執行。

| 標題 | 敘述 |
| --- | --- |
| 摘錄句子 | 從故事中選一句話，例如「小船沿著星光回家」。 |
| 寫下感想 | 用一句話說明為什麼喜歡這段文字，與原句一起放進小卡。 |

![建立閱讀小卡的兩個節點並依序預演](docs/reading.gif)

**交給 Agent**　[閱讀小卡完整規格](examples/reading.md) · [下載原始 Markdown](https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/examples/reading.md)

**驗收**　原句留白時，感想欄應鎖定。填入原句和感想後完成小卡，修改原句時預覽也要更新。

## 範例二｜週末野餐

同時準備餐點和用品，兩份清單都完成後再合併。按「平行預演」可觀察兩條分支何時開始和匯合。

| 標題 | 敘述 |
| --- | --- |
| 準備餐點 | 列出水果、三明治和飲用水，標記每一項的份量。 |
| 準備用品 | 列出野餐墊、餐具與垃圾袋，確認沒有遺漏。 |
| 整理清單 | 等餐點和用品都列好，再合併兩份清單並去除重複項目。 |

![準備餐點和用品，等兩條分支完成後合併野餐清單](docs/picnic.gif)

**交給 Agent**　[週末野餐完整規格](examples/picnic.md) · [下載原始 Markdown](https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/examples/picnic.md)

**驗收**　先完成用品清單，確認還沒有總表。再完成餐點清單，確認總表出現且同名項目只保留一次。

## 在畫布上建立關係

1. 點「＋ 新增專案」命名，或從左下角選擇範例一或範例二。新專案有唯一 START 入口，只能向外連線。
2. 點擊左側元件，或拖到畫布上放開後命名。選取卡片，在右側輸入唯一標題與多行敘述，按「套用變更」。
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

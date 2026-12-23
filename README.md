# AIL Studio · Desktop preview

離線的 Entity 關係圖編輯器。[下載 Windows x64 預覽版（未簽章）](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.4.0-alpha.1/AIL-Studio.exe)，直接執行，免安裝 Python。

從原始碼啟動時，Windows 請安裝含 Tk 的 Python 3.12，解壓縮後雙擊 Start.bat，或執行 `py -3 studio.py`。其他系統可用含 Tk 的 Python 3 執行 `python3 studio.py`。

## 使用情境｜同時查詢貨車與司機

從 START 拉出兩條線，分別查詢貨車與司機。兩份資料都備妥後才建立派車單。動畫中的「平行預演」使用模擬工作，沒有連線到資料庫。

![在 AIL Studio 中新增 Truck、Driver、DispatchOrder，編輯敘述、拖曳連線並預演平行派車](docs/dispatch.gif)

## 在畫布上建立關係

1. 點「＋ 新增專案」命名，或從左下角開啟派車範例。新專案有唯一 START 入口，只能向外連線。
2. 點擊左側元件，或拖到畫布上放開後命名。選取卡片，在右側輸入唯一標題與多行敘述，按「套用變更」。
3. 按住來源卡片右側綠點，拖到另一張卡片放開。直接輸入關係名稱，日後點擊線上的文字可修改。需要取消時，拖到空白處再放開。
4. 拖曳空白處平移，滾輪縮放，點「全圖」置中。點左側節點名稱可快速定位。選取節點或關係後用 Delete 刪除，工具列可復原與重做。
5. 儲存 .ail 專案（UTF-8 JSON，含畫布位置）。「匯出 Agent 文件」會將節點敘述、關係與 wait_for_all 前置條件一併另存為 Markdown，供本機 Agent 使用。舊版的欄位、約束及備註會合併顯示在敘述中。

## 平行預演

在左下角開啟派車範例，再按「平行預演」。START 同時觸發 Truck、Driver，DispatchOrder 等兩者完成後才開始。每條線都代表前置條件，連線名稱只作為說明。各節點只跑一次，有空位時立即啟動所有已就緒的工作，最多同時 8 個。

預演以每個節點 0.8 秒的模擬工作展示排程，不會執行敘述中的指令或連接資料庫。若有迴圈或節點無法從 START 抵達，仍可儲存草稿，預演及匯出前需修正。

## Windows 發布

將整個資料夾內容連同 .github 推到 GitHub。Actions → Windows → Run workflow 可測試打包並下載 artifact。推送 v 開頭的版本標籤會另建草稿 Release。請在 Windows 試跑未簽章的 exe，確認後發布草稿。若 Actions 被停用或限制寫入，請檢查 repo 權限。

本機測試與打包

```powershell
py -3 -m unittest
py -3 -m pip install pyinstaller==6.14.2
py -3 -m PyInstaller --onefile --windowed --name AIL-Studio studio.py
```

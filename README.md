# AIL Studio · Desktop preview

離線的 Entity 關係圖編輯器。[下載 Windows x64 預覽版（未簽章）](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.3.0-alpha.1/AIL-Studio.exe)，直接執行，免安裝 Python。

從原始碼啟動時，Windows 請安裝含 Tk 的 Python 3.12，解壓縮後雙擊 Start.bat，或執行 `py -3 studio.py`。其他系統可用含 Tk 的 Python 3 執行 `python3 studio.py`。

## 在畫布上建立關係

1. 點「＋ 新增專案」命名，或從左下角開啟派車範例。新專案有唯一 START 入口，只能向外連線。
2. 點擊左側元件，或拖到畫布上放開後命名。選取卡片，在右側輸入欄位、約束與多行備註，按「套用變更」。
3. 按住來源卡片右側綠點，拖到另一張卡片放開。直接輸入關係名稱，日後點擊線上的文字可修改。需要取消時，拖到空白處再放開。
4. 拖曳空白處平移，滾輪縮放，點「全圖」置中。點左側節點名稱可快速定位。選取節點或關係後用 Delete 刪除，工具列可復原與重做。
5. 儲存 .ail 專案（UTF-8 JSON，含畫布位置）。「匯出 Agent 文件」會將備註一併另存為 Markdown，交給本機 Agent。程式不傳送資料、不執行規格，約束是文字，尚未實作求解器。請自行儲存變更。

## Windows 發布

將整個資料夾內容連同 .github 推到 GitHub。Actions → Windows → Run workflow 可測試打包並下載 artifact。推送 v 開頭的版本標籤會另建草稿 Release。請在 Windows 試跑未簽章的 exe，確認後發布草稿。若 Actions 被停用或限制寫入，請檢查 repo 權限。

本機測試與打包

```powershell
py -3 -m unittest
py -3 -m pip install pyinstaller==6.14.2
py -3 -m PyInstaller --onefile --windowed --name AIL-Studio studio.py
```

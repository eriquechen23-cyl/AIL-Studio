# AIL Studio · Desktop preview

離線的 Entity 關係圖編輯器。[下載 Windows x64 預覽版（未簽章）](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.2.0-alpha.1/AIL-Studio.exe)，直接執行，免安裝 Python。

從原始碼啟動時，Windows 請安裝含 Tk 的 Python 3.12，解壓縮後雙擊 Start.bat，或執行 `py -3 studio.py`。其他系統可用含 Tk 的 Python 3 執行 `python3 studio.py`。

1. 點「＋ 新增專案」輸入名稱。每個新專案有一個可拖曳、不可刪除的 START。舊版檔案沿用原圖。選取一般實體卡片，在右側逐行編輯欄位和約束，按「更新卡片」。
2. 點「＋ Entity」輸入唯一名稱，將新卡移開。選取 START 或其他來源，按「＋ Relation」，輸入目標名稱及關係。
3. 儲存 .ail 專案（UTF-8 JSON，含畫布位置）。「Agent 文件」另存 Markdown，交給本機 Agent。程式不傳送資料、不執行規格，約束是文字，尚未實作求解器。請自行儲存變更。

## Windows 發布

將整個資料夾內容連同 .github 推到 GitHub。Actions → Windows → Run workflow 可測試打包並下載 artifact。推送 v 開頭的版本標籤會另建草稿 Release。請在 Windows 試跑未簽章的 exe，確認後發布草稿。若 Actions 被停用或限制寫入，請檢查 repo 權限。

本機測試與打包

```powershell
py -3 -m unittest
py -3 -m pip install pyinstaller==6.14.2
py -3 -m PyInstaller --onefile --windowed --name AIL-Studio studio.py
```

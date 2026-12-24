# 在另一台 Windows x64 電腦使用 AIL Studio

1. 先安裝 Codex CLI，確認終端機可執行 `codex plugin --help`。將整包解壓縮到固定位置，例如 `C:\Tools\AIL Studio`，保留 codex-local 和隱藏的 .agents 目錄。使用 Git 原始碼時，先將 README 所列的 AIL-Studio.exe 放在安裝腳本旁。
2. 雙擊 **Install-AIL-Codex.cmd**。腳本為目前使用者註冊本機外掛來源、安裝技能，並在有 EXE 且查無同名 MCP 時新增連線。已有連線時請確認路徑，必要時開啟 AIL Studio → MCP → 複製 Codex 設定，更新 ~/.codex/config.toml 中的同名區段。請勿複製另一台電腦的帳號或整份設定。
3. 重新啟動 Codex，在任一專案的新對話輸入「用 AIL Studio 畫流程架構圖，先只預覽」。檢查是否依實際原始碼列出分層、模組輸入與輸出、主流程與分支。要儲存時說「建立新畫布並回讀驗證」。

安裝後請保留解壓縮目錄。要單獨更新技能，依 [README 的更新步驟](https://github.com/eriquechen23-cyl/AIL-Studio#codex-skill) 下載最新 SKILL.md 到原位置，重跑安裝腳本，再重啟 Codex。若已有其他位置的 ail-local，先檢查來源，避免混用不同版本。

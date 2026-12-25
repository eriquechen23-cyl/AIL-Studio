# AIL Studio

**[下載 Windows x64 整合包 AIL-Codex.zip](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.18.1-alpha.1/AIL-Codex.zip)** · [在其他電腦安裝及更新 SKILL](#codex-skill)

**把現有程式碼轉成可編輯的架構圖與技術文件。** 程式變更後，按一次「更新程式架構」即可重新分析異動檔案，保留節點位置、分類和人工筆記。

**[下載 Windows x64 EXE · v0.18.1-alpha.1](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.18.1-alpha.1/AIL-Studio.exe)** · [版本說明](https://github.com/eriquechen23-cyl/AIL-Studio/releases/tag/v0.18.1-alpha.1)

[下載 main 原始碼](https://github.com/eriquechen23-cyl/AIL-Studio/archive/refs/heads/main.zip) · [專案導覽](AIL-Studio.ail) · [分檔文件](AIL-Studio.spec/INDEX.md) · [English](#english) · [回報問題](https://github.com/eriquechen23-cyl/AIL-Studio/issues)

![匯入 AIL Studio 原始碼，新增函式後增量更新一份文件並保留人工筆記](docs/import.gif)

示範使用 AIL Studio 自己的 15 個 Python 模組。錄製腳本在暫存副本的 language.py 新增 supported_locales()，重新解析 **1 個模組**、更新 **1 份文件**，並檢查人工筆記仍在。再按一次更新，寫入 **0 份文件**。畫面取自 Windows 編輯器，檔案選擇由腳本代入，頂端說明和程式碼片段是示範字幕。

## 快速開始

按 **Ctrl+K** 可搜尋整個專案的名稱、資料夾和說明，按 Enter 跳到選取的結果。若要分享架構，選 **匯出 → 單檔 · 可瀏覽 HTML 架構圖**。輸出的 HTML 可離線開啟、逐層查看說明並追蹤連線。

1. Windows x64 請下載 [AIL-Studio.exe](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.18.1-alpha.1/AIL-Studio.exe)，直接執行即可。此預覽版未簽章，無需安裝 Python。右上角可切換亮色／深色並保留偏好。
2. 選 **匯入目錄 → 匯入既有程式專案**，指定原始碼資料夾，另存為新的 .ail。想重現上圖可解壓縮本頁的原始碼，選擇含 studio.py 的 app 目錄。
3. 點選模組查看直接引用關係。按「展開」閱讀介面與行號，在「人工說明」補充設計理由，再套用並儲存。
4. 修改原始碼後按 **更新程式架構**。底部會列出解析、移除和文件更新數。開啟同名 .spec 資料夾的 INDEX.md 查看圖和文件連結。

**同一個 EXE 內建桌面編輯器和 MCP Server，兩者都免安裝 Python。** 想讓 AI 建立架構，請按工具列的「MCP」，依下方步驟連接。

## 匯入與增量更新

- 虛線從引用端指向被引用的模組，允許雙向引用。實線保留給人工連線。選取節點查看掃描結果，在下方直接寫設計說明。
- 在同名 .spec/INDEX.md 查看 Mermaid 架構圖和分檔索引。「節點文件」可補充人工筆記。「匯出 Markdown → 單檔」可取得完整文件。
- 程式變更後按「更新程式架構」。重新開啟畫布後第一次更新需再選來源。逐檔比對 SHA-256，重新解析異動檔案、重算引用、只寫內容有變的頁面。保留標題、位置、分類、人工關係、敘述與補充。來源消失時保留舊節點。手改受保護的 Markdown 自動區會中止匯出。
- Python 使用 AST 掃描類別、函式、方法和 import。JS/TS 使用文字比對常見的相對引用與匯出。動態載入、別名與執行期呼叫可能未涵蓋。每次最多 400 個檔案，每檔 2 MB。略過隱藏目錄、虛擬環境、建置產物、連結與 .spec。

在 MCP 設定選「允許 AI 分析指定原始碼目錄」，或在啟動參數加入 `--source` 及目錄絕對路徑。請只指定願意讓 AI 讀取的專案。用戶端重新連線後可請 Agent 執行：

> 用 import_code_project 匯入程式，專案名稱取為 AIL-Architecture。若已存在就先讀取 revision，預覽並增量更新。對異動模組檢查原始碼，用 insight 補充設計責任及測試重點，保留人工敘述和筆記。

本機掃描不會執行來源程式或自動呼叫模型。Agent 解讀獨立儲存，來源變更時舊解讀標記為待複核。也可以在命令列執行：

```powershell
python app/code_map.py . projects/AIL-Architecture/AIL-Architecture.ail --preview
python app/code_map.py . projects/AIL-Architecture/AIL-Architecture.ail
python app/code_map.py . projects/AIL-Architecture/AIL-Architecture.ail --refresh
```

## 閱讀與編輯

![在訂單平台選取保留庫存節點，直接編寫介面契約、調整驗收項目順序並勾選完成](docs/blocks.gif)

這段 GIF 錄自 Windows 版 Studio。範例中的「保留庫存」和「計算運費」可以同時開始，「建立訂單」會等兩者完成。勾選項目用於記錄審查進度，不會執行測試。


選取一般節點，直接在右側排版好的敘述輸入。「展開」可查看上下游、調整字級，並繼續編輯。

- 在行首輸入 `/` 或按「＋ 區塊」，可選標題、清單、待辦、引用、程式碼或插入架構範本。需要保留行首斜線時可直接貼上路徑。
- 選取文字按 Ctrl+B 套用粗體。點方框切換完成狀態。清單按 Enter 延續，空項再按 Enter 結束。
- 拖曳左側點狀把手或按 Alt+↑、Alt+↓ 移動區塊。點把手開啟選單，Ctrl+D 複製區塊。
- 展開視窗內 Ctrl+S 套用敘述，回到畫布再按 Ctrl+S 儲存 .ail。「節點文件」的自動產生區唯讀，下方可直接編輯補充並儲存至 .spec。

## 用 AI 建立新專案

<a id="codex-skill"></a>

### 在其他電腦安裝 AIL Studio 與 Codex Skill

1. 在新電腦安裝並登入 Codex CLI，在 PowerShell 執行 `codex plugin --help`，確認有 `add` 和 `marketplace`。若沒有，請先更新 CLI。
2. 下載 [AIL-Codex.zip](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.18.1-alpha.1/AIL-Codex.zip)，完整解壓到固定位置，例如 `C:\Tools\AIL Studio`。保留 `codex-local\.agents` 和 EXE。請勿在 ZIP 內直接執行。
3. 雙擊 `Install-AIL-Codex.cmd`。它會為目前使用者安裝 `ail-studio@ail-local`，若尚未設定同名 MCP，也會註冊該資料夾的 EXE。已有 MCP 時請用 `codex mcp get ail-studio` 核對路徑，必要時依下節更新。無須複製舊電腦的帳號或設定。
4. 重啟 Codex，在任一專案的新對話輸入「用 AIL Studio 畫流程架構圖，先只預覽」。確認有分層、模組輸入與輸出、主流程和分支後，再說「建立新畫布並回讀驗證」。

#### 只更新 SKILL

整合包是發布時的快照。要取得 main 最新的 [SKILL.md](codex-local/plugins/ail-studio/skills/ail-studio/SKILL.md)，在每台電腦的安裝資料夾開啟 PowerShell，執行下列指令。若有自行修改，先另外備份，更新會覆蓋該檔。

```powershell
$skill = '.\codex-local\plugins\ail-studio\skills\ail-studio\SKILL.md'
if (!(Test-Path $skill)) { throw '請先切換至 AIL Studio 安裝資料夾' }
Invoke-WebRequest 'https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/codex-local/plugins/ail-studio/skills/ail-studio/SKILL.md' -OutFile "$skill.new" -ErrorAction Stop
if (!(Select-String -LiteralPath "$skill.new" -Pattern '^name: ail-studio$' -Quiet)) { throw '請檢查下載內容' }
Move-Item -LiteralPath "$skill.new" -Destination $skill -Force -ErrorAction Stop
.\Install-AIL-Codex.cmd
```

使用 Git 管理安裝目錄時，可改在專案根目錄執行 `git pull --ff-only` 後重跑 `.\Install-AIL-Codex.cmd`。更新後重啟 Codex，開新對話重試上面的預覽。請保留原安裝路徑，避免直接修改 Codex 快取。若要連 EXE 一起更新，請關閉 AIL Studio 和 Codex，將新版整合包解壓至原位置後重跑腳本。

### 連接 Codex 或其他支援 stdio 的 AI 用戶端

要在不同專案自動套用「用 AIL Studio 畫流程架構圖」，請參閱 [Windows 跨電腦安裝與驗證](AIL-Codex.md)。技能原始檔位於 [SKILL.md](codex-local/plugins/ail-studio/skills/ail-studio/SKILL.md)。

1. 將 **AIL-Studio.exe** 放到固定位置，例如 <code>C:/Tools/AIL-Studio.exe</code>。雙擊開啟，在上方按「MCP」。
2. Codex 使用者按「複製 Codex 設定」，加入使用者設定檔 <code>~/.codex/config.toml</code>，保留既有設定。已有同名區段時更新該段即可。[Codex MCP 設定說明](https://developers.openai.com/codex/mcp/)
3. 支援 mcpServers 格式的其他用戶端可按「複製 JSON」，把 ail-studio 項目合併到原有設定。若用戶端提供表單，命令填 EXE 的絕對路徑，參數填 <code>--mcp</code>。
4. 重新連線或重啟 AI 用戶端，確認出現下列五項工具。用戶端會自動啟動獨立的背景程序，可關閉編輯器。若移動 EXE，請重新複製設定。

可直接對 AI 說：

> 用 plan_ail 規劃訂單管理系統，先定義 API 契約，再讓前後端平行開發，最後整合驗收。依規格、前端、後端、測試分資料夾。先預覽，確認相依關係後建立專案並回傳畫布路徑。

預設只預覽，create=true 才會建立專案。Windows 打包版輸出到 <code>%USERPROFILE%/AIL-Studio/projects/專案名/</code>，包含 .ail 和 .spec 文件。可在用戶端參數中指定其他目錄，例如 <code>["--mcp", "--projects", "D:/AIL Projects"]</code>。

| MCP 工具 | 用途 |
| --- | --- |
| plan_ail | 預覽或建立新流程，拒絕覆蓋同名目錄 |
| import_code_project | 匯入指定原始碼或依版本更新既有架構圖，預設只預覽 |
| list_ail | 列出共用範圍內的畫布 |
| browse_ail | 預設讀取總覽，可指定 folder 逐層深入，加上 title 讀取單一節點及跨層連線 |
| read_ail | 讀取已儲存內容與 revision |
| update_ail | 以 expected_revision 核對版本後，批次修改節點、連線、分類和 Agent 解讀 |

若畫布在專案目錄以外，開啟檔案後，在 MCP 設定勾選「另允許 AI 讀寫目前畫布」，重新複製設定並連線。編輯器每 650 毫秒檢查已開啟的 .ail。若有本機草稿，會暫停同步並顯示「同步衝突」。可另存副本或確認放棄本機修改後載入新版。原始碼的重新掃描需按「更新程式架構」或呼叫 import_code_project。

### Agent 執行回饋

六個工具保留原欄位，在 structuredContent 和文字 JSON 加上 `reflection`。Agent 可先檢查 `verification.status` 和 `state.mode`，再決定是否繼續。失敗時 MCP 會設定 `isError=true`。

| 欄位 | 判讀方式 |
| --- | --- |
| Action · action | 本次工具名稱 |
| Observation · observation | 畫布、節點、連線或模組數量 |
| State · state | read、preview、write 或 unconfirmed，以及可取得的路徑、版本與更新頁數 |
| Verification · verification | passed 或 failed 與檢查依據。寫入後回讀畫布，建立時核對專案和相依關係，更新時核對版本。未逐頁驗證 Markdown 或業務需求 |
| Feedback · feedback | 問題清單，無警告時為空陣列 |
| Suggestion · suggestion | 建議下一步。遇到版本衝突應先 read_ail，再合併差異並預覽 |

- **Progress Notification**　請求帶 `_meta.progressToken` 時，依序通知開始、執行、核對與結束。階段編號為 0 到 3，錯誤可跳過核對。HTTP 用戶端需支援 Streamable HTTP 的 SSE 回應。
- **Resource**　讀取 `ail://agent/state` 取得現有授權畫布清單、是否開啟原始碼分析、累計成功與失敗次數、各模式成功次數及最近 20 筆摘要。同一伺服器的用戶端共用紀錄，重啟後清空。原始錯誤僅回傳給呼叫者。歷史版本可能已過期，編輯前請重讀。
- **Prompt**　呼叫 `prompts/get`，名稱填 `reflect_ail`，參數可用 `{"goal":"確認庫存服務是整合驗收的直接前置節點"}`。將模板與本次工具結果交給 Agent，逐項核對目標。預覽通過仍需另行寫入。

### 原生 Streamable HTTP MCP 與 n8n

在 AIL Studio 點 **MCP → HTTP MCP 設定**。HTTP 預設關閉，監聽位址預設為 `127.0.0.1`。既有 stdio 設定仍可使用。兩種方式共用六個工具，HTTP 也遵守既有的檔案授權範圍。額外的畫布和原始碼目錄可在「HTTPS 與檔案範圍」獨立選擇。

1. **同一台電腦**。啟用 HTTP MCP 後按「啟動」，端點預設為 `http://127.0.0.1:8000/mcp`。如需開啟 EXE 時自動啟動，勾選「自動啟動」並儲存設定。
2. **指定測試環境**。勾選「允許遠端連線」，選擇本機 IP `192.0.2.20`，Port 填 `8000`，端點填 `/mcp`。產生 API 金鑰，將 `198.51.100.41/32` 加入來源 IP 白名單，再啟動伺服器。白名單比對的是伺服器實際看到的 TCP 對端位址。若有 NAT，請據此填寫。Windows 防火牆也需允許該來源連入指定 Port。
   以上 IP 僅為文件示例，請換成自己的 MCP 監聽位址，以及伺服器實際看到的 n8n 來源 IP。
3. 在 n8n 加入 **MCP Client** 節點。將 **Server Transport** 設為 **HTTP Streamable**，在 **MCP Endpoint URL** 貼上「複製端點」取得的網址。**Authentication** 選 **Bearer Auth**，將金鑰填入 n8n 的憑證欄位，測試呼叫 `list_ail`。若要把工具交給 AI Agent，加入 **MCP Client Tool**，同樣使用 **HTTP Streamable** 並設定 **Endpoint** 和 **Bearer Auth**。選項可對照 [MCP Client](https://github.com/n8n-io/n8n/blob/master/packages/%40n8n/nodes-langchain/nodes/mcp/McpClient/McpClient.node.ts) 與 [MCP Client Tool](https://github.com/n8n-io/n8n/blob/master/packages/%40n8n/nodes-langchain/nodes/mcp/McpClientTool/McpClientTool.node.ts)。

遠端連線請使用 HTTPS 或已加密的私有網路。直接使用 HTTPS 時，在「HTTPS 與檔案範圍」選擇 PEM 憑證和對應的未加密 PEM 私鑰，並讓 n8n 信任憑證及其主機名稱。桌面版將 HTTP 設定與 Bearer Token 保存於目前使用者的 `%USERPROFILE%\.ail-studio\http-mcp.json`。此檔含金鑰，請避免分享。請求日誌只記錄來源 IP、HTTP 方法和狀態碼，啟停事件另外記錄。

若由反向代理終止 TLS，將 AIL Studio 綁在 `127.0.0.1:8000`，勾選「允許遠端連線」，設定 Bearer Token，並填入例如 `https://ail.example.test/mcp` 的公開 HTTPS 網址。AIL Studio 會使用 TCP 對端位址，忽略轉送的 IP 標頭。若設定桌面版白名單，請允許本機代理的位址，例如 `127.0.0.1/32`。真正的用戶端 IP 限制應在代理上設定。以下片段可放在既有 Nginx HTTPS 虛擬主機內。

~~~nginx
location = /mcp {
    allow 198.51.100.41;
    deny all;
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $http_host;
    proxy_buffering off;
}
~~~

調整設定後按「重新啟動」套用至執行中的伺服器。若 Port 被占用，可在「伺服器狀態」查看錯誤，再改用可用的 Port 並同步修改 n8n 的端點。

### 從總覽逐層查看架構

畫布與 MCP 共用 `folder` 路徑。規劃時把主要職責放在第一層，再依子系統細分，例如 `開發/後端`。只有實際前置工作才填入 `after`。未分類的節點會留在總覽。單擊資料夾可查看或編輯該層說明，雙擊才進入下一層。總覽說明可在右側編輯。點上方路徑可回到任一上層並恢復縮放與位置。點總覽連線可查看實際來源與目標，點節點名稱即可跳轉。跨資料夾編輯連線時選「全部節點」。

總覽會依關係排列節點，並以折線避開卡片。連點兩下節點可展開閱讀視窗，視窗開啟後會跟著選取切換內容。右側「形狀」可選流程圖圖形，判斷節點可從「是」與「否」兩個出口各拉一條線。

Agent 先用 `list_ail` 取得 canvas，再依序呼叫 `browse_ail`。以庫存範例為例，每次都帶入同一個 canvas。

| 參數 | 讀取範圍 |
| --- | --- |
| 只傳 canvas | L0 總覽，含規格、開發、測試與彙整連線 |
| `folder="開發"` | L1 前端、後端 |
| `folder="開發/後端"` | L2 庫存服務節點名稱 |
| 再加 `title="庫存服務"` | 說明、技術資料與直接連線 |

當層連線依方向和種類計數，`relation` 代表人工連線，`import` 代表程式引用。調整層級時用 `browse_ail` 回傳的 revision 呼叫 `update_ail`，只修改目標節點的 folder 即可保留原有相依關係。`browse_ail` 的 `description` 回傳當層說明。透過 `update_ail` 的 `folder_descriptions` 提供完整資料夾路徑與說明，總覽則使用 `summary`。

### 從原始碼執行（開發者選用）

CLI 只需 Python 3.10 以上與 Tkinter。參考 [JSON 範例](examples/agent-plan.json)，先預覽，再建立。

```powershell
python app/ail_agent.py examples/agent-plan.json
python app/ail_agent.py examples/agent-plan.json --create
```

輸出位置為 `projects/<專案名>/`，含 .ail 和同名 .spec 目錄。已有同名目錄會停止。每個節點的 folder 用 / 分層，after 列出直接前置節點名稱，空陣列表示從 START 開始。上限 120 個工作節點，含 START 最多 16 欄，每欄 31 列。

從原始碼執行 MCP 時，先安裝 <code>python -m pip install mcp==1.30.0</code>，再由 AI 用戶端以 <code>python app/studio.py --mcp</code> 啟動。從原始碼執行時預設輸出到專案下的 projects 目錄。

## 左側節點目錄

用 `Start.bat` 啟動本機版本，開啟 `AIL-Studio.ail`。點左側箭頭展開或收合資料夾。

1. 選取「根目錄」或父資料夾，按「＋ 資料夾」。尚未儲存時先選擇畫布位置。Windows 會在同名的 `.spec` 目錄下立即建立資料夾。
2. 選取節點，按「移至 ▾」選擇目的地。START 固定在根目錄。按 Ctrl+S 儲存階層。
3. 用「匯出 Markdown ▾ → 分檔」同步節點文件和相對連結。舊位置的節點補充會一起搬移。復原畫布操作不會刪除實體目錄。備份時請一併複製 `.ail` 和 `.spec`。

## 範例：平行取得行情與產業

你請 AI「抓取台股行情和產業分類，合併成一份報表」。這句話說明了要做什麼，但 AI 還得決定，抓行情時要不要等產業資料先回來。

在 **AIL Studio**，從 START 拉出兩條線，分別接到「取得行情」和「取得產業」，再讓它們匯入「合併報表」。兩個請求可以同時發出，報表則要等兩份資料都到齊。

按下「匯出 Markdown ▾」，這個決定就會寫進 Markdown。你可以把同一份規格交給 **Codex、Claude 或 Gemini** 實作。

![從建立兩條平行分支、匯出 Markdown，到模擬交給 Codex 製作產業報表](docs/industry.gif)

*前段為編輯器實際操作，後段為模擬 Codex 交付與虛構資料展示。AIL Studio 在本機離線運作，不會自動上傳專案或呼叫模型。*

## 一條連線，如何變成程式規格？

在畫布上，連線代表「前一步成功，下一步才能開始」。匯出後，Agent 可以直接讀到每個節點的前置條件。以下節錄自[產業報表規格](examples/industry.md)，省略敘述欄位。

```json
{
  "title": "合併報表",
  "wait_for_all": ["取得行情", "取得產業"]
}
```

- **先畫，再命名。** 點一下就能新增 Entity。之後再填標題與敘述，改名時連線會一起更新。
- **交付前先預演。** 觀察分支何時開始、何時匯合。循環依賴或從 START 到不了的節點，會在預演與匯出時提示。
- **保留兩份檔案。** `.ail` 保存可編輯的畫布，`.md` 則方便交給 Agent、同事審閱或放進 Git 追蹤。

## 兩種 Markdown 匯出模式

| 何時使用 | 匯出選項 | 交給 Agent |
| --- | --- | --- |
| 從零建立專案、上傳單一附件 | 單檔 | 完整的 `SPEC.md`，包含已儲存的節點補充 |
| 局部改需求、團隊維護 | 分檔 | 先指定要修改的節點文件，需要時再沿連結查閱 |

打開[產業報表範例](examples/industry.ail)並選「匯出 Markdown ▾ → 分檔」。第一次會要求儲存專案。例如儲存為 `industry.ail`，旁邊就會出現 `industry.spec/`。可以直接在 GitHub 試讀這些檔案：

- [INDEX.md](examples/industry.spec/INDEX.md) 列出所有有效節點。
- [START.md](examples/industry.spec/START.md) 連到平行分支 [取得行情](examples/industry.spec/node-000000000001.md) 和 [取得產業](examples/industry.spec/node-000000000002.md)。
- [合併報表](examples/industry.spec/node-000000000003.md) 列出必須等待的兩個上游節點。

### 只補充一個步驟

1. 點選「取得行情」→「節點文件」，先複製路徑，再於下方補充說明並儲存。也能用文字編輯器在 `<!-- AIL:notes -->` 下方填寫。
2. 讓 Agent 開啟含該目錄的工作區，貼上目標路徑和下方指令。只上傳一個附件時，Agent 只能讀到附件內容。
3. 在畫布改名或修改連線後，再次匯出分檔。檔名跟著節點 ID 保持固定，未改動的文件不重寫。若自動區被手動修改，先備份並將修改移到補充區，再恢復自動區或移開衝突檔案。

```text
先只讀 examples/industry.spec/node-000000000001.md。
請依補充說明修改行情下載與測試。只有在輸入、輸出或相依條件不清楚時，
才沿連結開啟相關規格。保留其他分支的行為，列出修改與測試結果。
```

補充存放在節點 Markdown 中。搬移、備份或另存專案時，請一併複製同名 `.spec` 資料夾。刪除節點後舊文件會保留供取回筆記，請以最新 INDEX.md 的清單為準。切換匯出語言不會翻譯手寫內容。

## 將規格交給 AI

1. 啟動 AIL Studio，右上角可切換繁體中文與英文。
2. 從左下角打開「範例二｜產業報表」，按「平行預演」。試著觀察「合併報表」在哪個時間點開始。
3. 點「匯出 Markdown ▾ → 單檔」，另存為 `SPEC.md`，補上交付格式和驗收條件。也可以直接使用下方已補齊的範本。
4. 將 `SPEC.md` 放進專案資料夾，或附加到支援檔案的對話裡，貼上這段指令。

```text
請依照 SPEC.md 實作這個專案。沒有相依關係的任務可以平行處理，
每個節點必須等 wait_for_all 列出的前置任務全部成功後才能開始。
請交付可執行的程式、測試和 README，逐項列出驗收結果。
如果有無法執行的測試，請標明原因和手動驗證方式。
```

## 選一個 Python 專案試試

| 範例 | 練習重點 | 交給 Agent 的完整規格 |
| --- | --- | --- |
| 01 台股收盤價下載器 | 依序取得行情、篩選代號、匯出 CSV | [quotes.md](examples/quotes.md) |
| 02 產業報表 | 平行請求兩份資料，合併成可篩選的 HTML 報表 | [industry.md](examples/industry.md) |

兩份規格都附虛構測試資料和驗收條件。可以先讓 Agent 以 `--demo` 測試，確認結果後再接證交所公開 API。

<details>
<summary>觀看範例一的完整操作 GIF</summary>

![匯出股票下載器規格，模擬提交 Codex 並查看 CSV 結果](docs/quotes.gif)

</details>

## English

**Import a codebase and keep its documentation up to date.** Choose **Import folder → Import code project**, select a Python or JS/TS source directory and save a new .ail file. Open the sibling .spec/INDEX.md for a Mermaid diagram and module pages. After changing code, click **Refresh code map**. The scanner compares file hashes, recomputes references and writes changed pages only. Keep handwritten notes in the editable sections. [Watch the incremental update](docs/import.gif).


**AIL Studio is an offline desktop editor for planning software with coding agents.** Give each task a title and a description, then draw its dependencies. Export the graph as a Markdown file for Codex, Claude or Gemini.

Imagine building a stock dashboard. Daily quotes and industry codes can load concurrently. The report needs both. Draw two branches from START and connect them to the report. The exported `wait_for_all` list makes that dependency explicit.

1. [Download AIL-Studio.exe for Windows x64](https://github.com/eriquechen23-cyl/AIL-Studio/releases/download/v0.18.1-alpha.1/AIL-Studio.exe) and select **English**. This unsigned preview runs without Python. The same EXE includes stdio and native Streamable HTTP MCP. Open **MCP → HTTP MCP settings** to enable HTTP. Click **MCP** to copy the config, restart your AI client and use **plan_ail** to create a new project. Edit a node directly, use **Expand** to inspect dependencies, and type / at the beginning of a line for blocks. Architecture templates use Traditional Chinese.
2. Open **02 Industry report** and select **Preview**. The editor simulates task timing locally. It does not run the tasks or contact external services.
3. Choose **Export Markdown → Single file** and save the file as `SPEC.md`. Add your acceptance criteria, then share it with your coding agent.

```text
Implement the project described in SPEC.md. Run independent tasks concurrently.
Start each task only after all dependencies in wait_for_all succeed.
Include runnable code, tests and a README. Report which checks passed, failed or were skipped.
```

For focused edits, choose **Linked files**, select a node and open **Node document**. Add notes below the marker, then share the file path with your agent. Keep the sibling .spec folder with your .ail file. [Browse a linked example](examples/industry.spec/INDEX.md).

The stock example GIFs show the editor in action, followed by a simulated Codex handoff and fictional results. The downloadable example briefs are in Traditional Chinese. Opening a built-in example in English gives you an English workflow to export.

## 使用與開發指南

<details>
<summary>Codex、Claude、Gemini 交付方式與兩個範例的驗收步驟</summary>

### 從畫布到可執行的專案

兩支股票範例 GIF 前段錄製 AIL Studio 操作。後段模擬附加 SPEC.md、請 Codex 製作專案、執行示範與查看輸出。結果使用虛構測試資料，未實際向 Codex 或證交所傳送資料。

The stock example GIFs show the editor followed by a simulated Codex handoff and sample outputs. No files are sent to Codex.

1. 打開左下角的範例，點 START 閱讀情境。逐一點選 Entity，確認標題和敘述。
2. 按「平行預演」檢查順序和匯合條件。按「儲存」保留可編輯的 `.ail`。
3. 按右上角「匯出 Markdown ▾ → 單檔」，將節點、敘述與關係彙整成一份 `.md`。加上實作目標與驗收條件，或直接使用下面附好的完整範本。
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

### 範例一｜台股收盤價下載器

輸入多個股票代號，從 [TWSE OpenAPI](https://openapi.twse.com.tw/) 抓取最近一期日行情，輸出 CSV。資料日期以來源回傳值為準，不提供即時報價。

| Entity 標題 | 敘述 |
| --- | --- |
| 取得行情 | 呼叫 [STOCK_DAY_ALL](https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL)，一次取得整批交易日、代號、名稱、收盤價與成交股數。 |
| 匯出 CSV | 按輸入順序篩選並去重，保留前導零與缺值，輸出 quotes.csv。 |



[完整 Markdown 規格](examples/quotes.md) · [下載給 Agent](https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/examples/quotes.md)

```shell
python main.py --demo --codes 0002,0001,0002,9999
```

驗收時應看到兩筆資料，0002 在前且收盤價留空，0001 在後。終端機提示找不到 9999。

### 範例二｜平行抓取行情與產業分類

同時發出兩個 HTTP 請求，等兩份資料都回來，再輸出可依產業篩選的 HTML 報表。

| Entity 標題 | 敘述 |
| --- | --- |
| 取得行情 | 讀取日行情，股票代號 Code 保留為字串。 |
| 取得產業 | 讀取[上市公司基本資料](https://openapi.twse.com.tw/v1/opendata/t187ap03_L)，僅取公司代號與產業別。 |
| 合併報表 | 依代號做左連接，保留全部行情。沒有分類時顯示「未分類」。 |



[完整 Markdown 規格](examples/industry.md) · [下載給 Agent](https://raw.githubusercontent.com/eriquechen23-cyl/AIL-Studio/main/examples/industry.md)

```shell
python main.py --demo
```

打開 report.html，選產業 07 應只看到 0001，選「未分類」應只看到 0002。

兩份範本都使用虛構測試資料。上面的指令適用於 Agent 完成實作後的專案。AIL Studio 本身只預演相依關係。

</details>

<details>
<summary>畫布操作、平行預演與語言設定</summary>

## 繁體中文 / English

點選工具列右上角的 **English** 或 **繁體中文** 即可切換。語言偏好儲存在本機，重新開啟後仍會保留。介面、之後開啟的內建範例與 Markdown 指引會使用選定語言。既有專案的標題、敘述和關係名稱保持原文。

Use **English** or **繁體中文** in the top toolbar. The app remembers your selection locally. The interface, newly opened examples and exported instructions follow your selection. Your project text stays unchanged.

## 在畫布上建立關係

1. 點「＋ 新增專案」命名，或從左下角選擇範例一或範例二。新專案有唯一 START 入口，只能向外連線。
2. 點一下左側「實體」或拖入畫布，立即建立 Entity 1、Entity 2 等暫名卡片。可以先拉線，之後再選取卡片，在右側修改標題與敘述，按「套用變更」。改名會同步更新連線。
3. 按住來源卡片右側綠點，拖到另一張卡片放開。直接輸入關係名稱，日後點擊線上的文字可修改。需要取消時，拖到空白處再放開。
4. 拖曳空白處平移，滾輪縮放，點「全圖」置中。點左側節點名稱可快速定位。選取節點或關係後用 Delete 刪除，工具列可復原與重做。
5. 儲存 .ail 專案（UTF-8 JSON，含畫布位置）。單檔模式會將節點敘述、關係與 wait_for_all 前置條件一併另存為 Markdown，供本機 Agent 使用。舊版的欄位、約束及備註會合併顯示在敘述中。

## 平行預演

每條線都代表前置條件，連線名稱只作為說明。各節點只跑一次，有空位時立即啟動所有已就緒的工作，最多同時 8 個。

預演以每個節點 0.8 秒的模擬工作展示排程，不會執行敘述中的指令或連接資料庫。若有迴圈或節點無法從 START 抵達，仍可儲存草稿，預演及匯出前需修正。

</details>

<details>
<summary>從原始碼啟動、測試與 Windows 打包</summary>

從原始碼啟動時，Windows 請安裝含 Tk 的 Python 3.12，解壓縮後雙擊 Start.bat，或執行 `py -3 app/studio.py`。其他系統可用含 Tk 的 Python 3 執行 `python3 app/studio.py`。

在 Windows 錄製首頁 GIF 時，先安裝 Pillow 11.2 以上版本，再於儲存庫根目錄執行 <code>python app/recordings/record_import.py</code>。區塊編輯示範使用 <code>python app/recordings/record_blocks.py</code>。

## Windows 發布

將整個資料夾內容連同 .github 推到 GitHub。Actions → Windows → Run workflow 可測試打包並下載 artifact。推送 v 開頭的版本標籤會另建草稿 Release。請在 Windows 試跑未簽章的 exe，確認後發布草稿。若 Actions 被停用或限制寫入，請檢查 repo 權限。

本機測試與打包

```powershell
py -3 -m unittest discover -s app
py -3 -m pip install pyinstaller==6.14.2 mcp==1.30.0
py -3 -m PyInstaller --specpath build --onefile --console --hide-console hide-early --copy-metadata mcp --icon "$PWD/assets/ail.ico" --add-data "$PWD/assets/ail.png:assets" --name AIL-Studio app/studio.py
py -3 -X utf8 examples/check_mcp.py dist/AIL-Studio.exe
```

</details>

## 你會用 AIL Studio 畫什麼？

如果這個工具幫你把一段難說清楚的需求畫出來，歡迎點 **Star**。如果有哪種流程還畫不出來，請在 [Issues](https://github.com/eriquechen23-cyl/AIL-Studio/issues) 留下一個去識別化的例子，說明你希望哪些步驟一起開始、哪些需要等待。

If AIL Studio helps you explain a workflow, give it a **Star**. Have a dependency you can’t express yet? [Share a small example](https://github.com/eriquechen23-cyl/AIL-Studio/issues).

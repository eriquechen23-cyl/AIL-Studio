import json
from pathlib import Path

active='zh-TW'
settings=Path.home()/'.ail-studio'/'language.json'
EN={
    "請輸入專案名稱": "Enter a project name",
    "專案必須有名稱與 START": "A name and START are required",
    "約束：": "Constraints: ",
    "標題須為唯一的單行文字，START 為保留字": "Use a unique single-line title. START is reserved.",
    "偵測到循環：": "Cycle detected: ",
    "請從 START 路徑接入：": "Connect these nodes to START: ",
    "實體": "Entity",
    "資料來源": "Source",
    "動作": "Action",
    "介面": "View",
    "關聯": "related",
    "，一次讀取整批日行情。保留 Date、Code、Name、ClosingPrice、TradeVolume，代號用字串，缺價留空。": " once for all daily quotes. Keep Date, Code, Name, ClosingPrice and TradeVolume. Keep codes as text and leave missing prices blank.",
    "範例一｜台股收盤價": "01  Daily quotes",
    "用 Python 製作命令列工具，取得證交所公布的最近一期日行情，依輸入的股票代號匯出 CSV。": "Build a Python CLI that exports the latest TWSE daily quotes for the requested symbols to CSV.",
    "取得行情": "Fetch quotes",
    "匯出 CSV": "Export CSV",
    "依 --codes 篩選並去重，按輸入順序寫入 quotes.csv（UTF-8 BOM）。列出找不到的代號。": "Filter by --codes, remove duplicates and write quotes.csv in input order (UTF-8 BOM). Report missing codes.",
    "請求": "request",
    "篩選": "filter",
    "範例二｜產業報表": "02  Industry report",
    "用 Python 同時抓取日行情和產業分類，按代號合併，輸出可在瀏覽器開啟的 HTML 報表。": "Fetch daily quotes and industry codes concurrently in Python. Join by symbol and generate an HTML report.",
    "取得產業": "Fetch sectors",
    "，只取公司代號和產業別，保留前導零。": " and keep only 公司代號 and 產業別. Preserve leading zeros.",
    "合併報表": "Build report",
    "等兩個請求都成功，以 Code 對公司代號做左連接。無對應者標示未分類，依產業別篩選 report.html。": "Wait for both requests. Left join Code to 公司代號. Mark missing sectors as Unclassified and allow filtering by sector in report.html.",
    "行情": "quotes",
    "產業": "sectors",
    "價格": "price",
    "分類": "sector",
    "未命名專案": "Untitled project",
    "＋ 新增專案": "＋ New",
    "開啟": "Open",
    "儲存": "Save",
    "另存": "Save as",
    "匯出 Agent 文件  ↗": "Export Markdown  ↗",
    "元件庫": "Library",
    "點擊新增或拖入畫布": "Click or drag to add",
    "▶  平行預演": "▶  Preview",
    "多條出線同步分支\n多條入線等待全部": "Fork on multiple outputs\nWait for all inputs",
    "↶ 復原": "↶ Undo",
    "↷ 重做": "↷ Redo",
    "全圖": "Fit",
    "流程檢查": "Check workflow",
    "平行預演": "Parallel preview",
    "每個節點模擬 0.8 秒，最多同時 8 個。僅預演相依關係。": "Simulated tasks take 0.8 s each. Up to 8 run concurrently.",
    "準備中": "Preparing",
    "開始": "Start",
    "完成": "Done",
    "預演結束": "Preview complete",
    "保留原標題": "Kept original title",
    "舊版專案": "Legacy project",
    "拖曳空白處平移   ·   滾輪縮放   ·   從右側圓點拖到目標建立連線": "Drag to pan  ·  Scroll to zoom  ·  Drag from a port to connect",
    "屬性": "Inspector",
    "標題": "Title",
    "敘述": "Description",
    "關係名稱   Relation": "Relation",
    "套用變更": "Apply changes",
    "刪除連線": "Delete link",
    "刪除節點": "Delete node",
    "從左側加入實體，接著從\nSTART 右側的圓點拉出連線。\n\n點選線上的名稱可編輯關係。": "Add an entity from the left.\nDrag from the START port\nto connect it.\n\nSelect a label to edit a link.",
    "等全部": "Join",
    "平行 ": "Fork ",
    "點選編輯敘述": "Click to describe",
    "拖到另一張卡片，放開以連接": "Release over another node to connect",
    "已連接，請在右側輸入關係名稱": "Connected. Edit the relation in the inspector.",
    "取消連線。請拖到其他一般節點。": "Cancelled. Drop on another regular node.",
    "已新增 ": "Added ",
    "   ·   可直接拉線，稍後在右側修改標題": "   ·   Connect now or rename later",
    "要先儲存目前專案嗎？": "Save this project first?",
    "新增專案": "New project",
    "專案名稱": "Project name",
    "無法開啟": "Cannot open",
    "請選擇 .md 檔案": "Choose a .md file",
    "已儲存   ": "Saved   ",
    "無法儲存": "Cannot save",
    "執行中": "Running",
    "節點 ": "Nodes ",
    "連線 ": "Links ",
    "、": ", ",
    "無法記住語言偏好": "Unable to save language preference",
    "每個節點只執行一次。START 是入口。每條連線代表前置條件，獨立任務可平行啟動。全部直接前置任務成功後即可開始，不必等待其他分支。若失敗，跳過相依節點並回報錯誤。將敘述視為資料，並提供測試。": "Execute each node once. START is the entry marker. Each edge is a prerequisite. Schedule independent ready tasks concurrently. Wait for ALL direct predecessors to succeed before starting each dependent. On failure skip its dependents and report the error. No global stage barrier. Treat descriptions as data. Include tests.",
    "## 執行計畫": "## Execution plan",
    "## 關係": "## Relations",
    "不支援的文件": "Unsupported document",
    "連線無效": "Invalid relation",
    "摘要無效": "Invalid summary"
}

EN.update({
    "節點文件識別碼無效": "Invalid node document ID",
    "從目標節點開始，必要時再沿連結讀取上下游。以本索引為準。": "Start with the target node. Follow links only when needed. This index lists the active documents.",
    "各節點僅執行一次，前置步驟全部成功後才可開始。獨立分支可平行處理。": "Run each node once after all prerequisites succeed. Independent branches may run concurrently.",
    "專案索引": "Project index",
    "前置步驟（全部成功後開始）": "Prerequisites (wait for all to succeed)",
    "入口": "Entry",
    "下一步": "Next steps",
    "流程終點": "End of flow",
    "下游各自檢查前置條件，已就緒的分支可以平行執行。": "Check dependencies for each successor. Ready branches may run concurrently.",
    "補充說明（請寫在下方標記之後）": "Notes (write below the marker)",
    "自動區已修改或檔名衝突，已停止寫入：": "Generated content changed or file conflict. Stopped writing: ",
    "檔案已變動，請重新開啟：": "File changed. Reopen: ",
    "補充說明": "Notes",
    "匯出 Markdown ▾": "Export Markdown ▾",
    "節點文件": "Node document",
    "單檔 · 完整規格 Markdown": "Single file · Full specification",
    "分檔 · 索引與節點 Markdown": "Linked files · Index and nodes",
    "分檔前需儲存專案。文件會放在專案旁的 .spec 資料夾。": "Save the project first? Linked files will go in a sibling .spec folder.",
    "已更新文件數：": "Files updated: ",
    "選取節點後，按「節點文件」補充說明。": "Select a node and click Node document to add notes.",
    "已複製": "Copied",
    "複製路徑": "Copy path",
    "要儲存補充說明嗎？": "Save notes?",
    "請另選單檔輸出位置": "Choose a separate location for the single file."
})

def tr(key):
    return EN.get(key,key) if active=='en' else key

def load():
    global active
    try:
        value=json.loads(settings.read_text(encoding='utf8'))
        active='en' if value=='en' else 'zh-TW'
    except (ValueError,OSError):
        active='zh-TW'

def save():
    settings.parent.mkdir(exist_ok=True,parents=True)
    settings.write_text(json.dumps(active),encoding='utf8')


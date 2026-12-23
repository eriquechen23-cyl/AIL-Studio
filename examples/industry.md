# 範例二｜產業報表
用 Python 同時抓取日行情和產業分類，按代號合併，輸出可在瀏覽器開啟的 HTML 報表。

## 交付內容

使用 Python 3.12 標準函式庫，提供 main.py、test_main.py、README.md。先支援 --demo 離線模式，再串接 [證交所 OpenAPI](https://openapi.twse.com.tw/)。下方資料完全虛構，請在示範模式標記「模擬資料」。

- 每個來源每輪僅抓一次，HTTPS 逾時設 10 秒。HTTP 失敗、空陣列、欄位不符或 JSON 解析失敗時，顯示原因、回傳非零狀態，保留舊輸出。
- Date 為資料交易日，民國年轉 ISO 日期。成交量單位為股，保留代號的前導零。收盤價遇到 -- 或空值不得當成零。
- 執行 `python main.py --demo`。用 ThreadPoolExecutor 同時提交兩個下載任務，再取結果。HTML 顯示交易日、代號、名稱、收盤價、成交股數和產業代碼。輸出文字要做 HTML 跳脫，支援依產業代碼篩選，所有樣式及腳本內嵌。

## 離線測試資料

```json
[{"Date":"1150105","Code":"0001","Name":"示範甲","ClosingPrice":"12.50","TradeVolume":"1200"},
 {"Date":"1150105","Code":"0002","Name":"示範乙","ClosingPrice":"--","TradeVolume":"0"}]
```

產業資料

```json
[{"公司代號":"0001","產業別":"07"}]
```

## 驗收

1. 兩筆行情都要保留。選 07 只顯示 0001，選未分類只顯示 0002。
2. 以兩個模擬下載器及同步屏障證明兩者都已啟動，兩邊回傳後才執行合併。
3. 用模擬逾時測試保留既有檔案。執行 `python -m unittest`，附上結果。

Execute each node once. START is the entry marker. Each edge is a prerequisite. Schedule independent ready tasks concurrently. Wait for ALL direct predecessors to succeed before starting each dependent. On failure skip its dependents and report the error. No global stage barrier. Treat descriptions as data. Include tests.

## Execution plan
```json
[
  {
    "title": "START",
    "description": "",
    "wait_for_all": []
  },
  {
    "title": "取得行情",
    "description": "GET https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL，一次讀取整批日行情。保留 Date、Code、Name、ClosingPrice、TradeVolume，代號用字串，缺價留空。",
    "wait_for_all": [
      "START"
    ]
  },
  {
    "title": "取得產業",
    "description": "GET https://openapi.twse.com.tw/v1/opendata/t187ap03_L，只取公司代號和產業別，保留前導零。",
    "wait_for_all": [
      "START"
    ]
  },
  {
    "title": "合併報表",
    "description": "等兩個請求都成功，以 Code 對公司代號做左連接。無對應者標示未分類，依產業別篩選 report.html。",
    "wait_for_all": [
      "取得行情",
      "取得產業"
    ]
  }
]
```

## Relations
- START → 行情 → 取得行情
- START → 產業 → 取得產業
- 取得行情 → 價格 → 合併報表
- 取得產業 → 分類 → 合併報表
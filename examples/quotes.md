# 範例一｜台股收盤價
用 Python 製作命令列工具，取得證交所公布的最近一期日行情，依輸入的股票代號匯出 CSV。

## 交付內容

使用 Python 3.12 標準函式庫，提供 main.py、test_main.py、README.md。先支援 --demo 離線模式，再串接 [證交所 OpenAPI](https://openapi.twse.com.tw/)。下方資料完全虛構，請在示範模式標記「模擬資料」。

- 每個來源每輪僅抓一次，HTTPS 逾時設 10 秒。HTTP 失敗、空陣列、欄位不符或 JSON 解析失敗時，顯示原因、回傳非零狀態，保留舊輸出。
- Date 為資料交易日，民國年轉 ISO 日期。成交量單位為股，保留代號的前導零。收盤價遇到 -- 或空值不得當成零。
- 執行 `python main.py --demo --codes 0002,0001,0002,9999`。CSV 欄位順序為 Date,Code,Name,ClosingPrice,TradeVolume。用 csv 模組處理引號和逗號。

## 離線測試資料

```json
[{"Date":"1150105","Code":"0001","Name":"示範甲","ClosingPrice":"12.50","TradeVolume":"1200"},
 {"Date":"1150105","Code":"0002","Name":"示範乙","ClosingPrice":"--","TradeVolume":"0"}]
```

## 驗收

1. quotes.csv 僅有兩筆，依序為 0002、0001。提示缺少 9999，保留有效結果。
2. 交易日為 2026-01-05。0002 收盤價留空，0001 仍為 12.50。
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
    "title": "匯出 CSV",
    "description": "依 --codes 篩選並去重，按輸入順序寫入 quotes.csv（UTF-8 BOM）。列出找不到的代號。",
    "wait_for_all": [
      "取得行情"
    ]
  }
]
```

## Relations
- START → 請求 → 取得行情
- 取得行情 → 篩選 → 匯出 CSV
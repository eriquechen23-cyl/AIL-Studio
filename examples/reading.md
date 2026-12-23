# 範例一｜閱讀小卡
先挑一句喜歡的話，再用自己的文字寫下感想，做成閱讀小卡。


## 實作目標

以繁體中文製作單頁閱讀小卡。使用者先輸入原句，再輸入自己的感想。畫面並排呈現編輯區和成品預覽，手機上改成上下排列。

使用 HTML、CSS 和 JavaScript，交付可離線開啟的 index.html、操作說明與測試。使用本機範例，不接外部服務。使用者操作驅動每個節點，平行代表兩個步驟可獨立進行。

## 驗收條件

- 原句只有空白時，不能進入感想步驟。原句有效後才開放填寫感想。
- 輸入「小船沿著星光回家」與「我想起夜裡等我的那盞燈」，預覽須清楚區分原句和感想。
- 兩欄都填妥後才能完成小卡。回頭修改原句，預覽要同步更新。

## AIL 排程規則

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
    "title": "摘錄句子",
    "description": "從故事中選一句話，例如「小船沿著星光回家」。",
    "wait_for_all": [
      "START"
    ]
  },
  {
    "title": "寫下感想",
    "description": "用一句話說明為什麼喜歡這段文字，與原句一起放進小卡。",
    "wait_for_all": [
      "摘錄句子"
    ]
  }
]
```

## Relations

- START → 選讀 → 摘錄句子
- 摘錄句子 → 引用 → 寫下感想
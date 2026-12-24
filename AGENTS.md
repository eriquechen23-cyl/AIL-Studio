# 建立 AIL 專案

使用者在這個工作區要求透過 AIL 規劃或建立新專案時，參考 examples/agent-plan.json，將需求整理成具名節點、相對資料夾、可驗收的敘述與直接前置節點 after。只有真正相依的工作才連線。使用者只想討論時不要建立檔案。

優先使用可用的 plan_ail 工具，或將 JSON 存在工作區並執行 python app/ail_agent.py <plan.json> 預覽。要求建立時再用 create=true 或 --create。確認輸出的 .ail、.spec/INDEX.md 和節點文件。不要覆寫同名專案。

若使用者也要求實作，讀取專案索引與相關節點，依相依順序在專案資料夾內實作並測試。程式碼放在 .spec 外。交付時分別列出已規劃、已實作與已驗證的範圍。

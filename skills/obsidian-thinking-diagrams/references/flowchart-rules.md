---
description: 生成流程圖與跨功能泳道圖（Excalidraw、Mermaid 或其他視覺化工具）時必須遵循的 ANSI / ISO 5807:1985 流程圖八大繪圖規準。
---

# 流程圖生成規準（Flowchart Rules）

凡使用者要求生成**流程圖（Flowchart）**、**跨功能／泳道流程圖（Cross-Functional / Swimlane Flowchart）**或 **SOP 作業流程圖**——不論指令為「繪製流程圖」「畫流程圖」「泳道圖」「流程圖 @xxx.md」或 `flowchart`，亦不論輸出工具為 Excalidraw 或 Mermaid——生成前必須遵循依據 **ANSI／ISO 5807:1985 標準符號**、**Sterneckert 四大流程圖類型**與**石川馨品管七大工具**建立的下列八大規準。

> **自訂覆寫（Optional Vault Override）**：若使用者的 Vault 中已維護自訂流程圖規準檔（例如 `.agents/rules/flowchart-rules.md` 或 `wiki/流程圖.md`），請優先讀取並以該檔最新內容為準；若不存在，則直接以本文件為權威規準（SSOT）。

## 八大核心規準（生成前必檢）

1. **明確起止邊界（Terminal）**
   - 每張流程圖必須有清楚的**開始**與**結束**節點，一律以**圓角膠囊形（`terminal`）**表示（如「開始」、「接收申請」、「完成結案」）。

2. **嚴守 ISO 5807 標準符號語意**
   - `terminal`（圓角長方形／膠囊）：開始與結束
   - `process`（長方形）：具體處理步驟、活動或動作（動詞開頭短語為佳）
   - `decision`（菱形）：條件判斷（必須為問句或明確布林條件，如「資料是否齊全？」）
   - `io`（平行四邊形）：資料輸入或結果輸出
   - `predefined`（雙豎線長方形）：呼叫已定義子流程／SOP
   - `database`（圓柱形）：資料庫或系統儲存
   - `document`（底部波浪長方形）：報表、表單或文件產出
   - `manual`（倒梯形）：人工錄入、檢核或手動操作
   - `preparation`（拉長六角形）：初始化或前置預備

3. **決策菱形必須具備雙分支與明確條件標籤**
   - 每個 `decision` 菱形節點至少須連出 **2 條有向分支**，且每條分支箭頭都必須標註清楚條件（如 `是`／`否`、`通過`／`退件`、`True`／`False`）。

4. **標準閱讀流向與零交叉回溯**
   - 主流程一律採**由上至下（Top-Down）**或**由左至右（Left-to-Right）**順序推演，所有連線必帶箭頭。
   - 遇到「退件重審」「異常重試」等回溯迴圈時，回溯箭頭須沿**外側通道**繞回目標步驟，嚴禁直線穿過中間節點方框。

5. **跨部門責任分工必用泳道（Cross-Functional Swimlanes）**
   - 若流程涉及 2 個以上角色、部門或系統（如「申請人」「承辦人」「主管」「財務系統」），須啟用 `swimlanes` 欄位以垂直區塊明確區分各單位權責。

6. **單一流程粒度與四大類型定位**
   - 依任務性質明確定位為 Sterneckert 四大類型之一：**檔案流程圖**、**資料流程圖**、**系統流程圖**或**程式流程圖**；過於龐大的子工序應抽離為 `predefined`（已定義流程）保持圖面清晰。

7. **與心智圖、概念圖、系統思考圖明確區隔**
   - 放射狀發散主題 → 心智圖（`mindmap_engine.py`）
   - 知識命題與概念關聯網 → 概念圖（`conceptmap_engine.py`）
   - 動態回饋迴路與極性延遲 → 系統思考圖／CLD（`systems_map_engine.py`）
   - 順序步驟、條件決策與跨單位 SOP → 流程圖（`flowchart_engine.py`）

8. **視覺防重疊與 Obsidian 安全技術規格**
   - 所有節點、條件標籤與泳道標題彼此零重疊；字號一律 ≥ 14px，使用 `fontFamily: 5`（Excalifont），不使用 Emoji。
   - Obsidian 模式下，所有 `type: "text"` 元素的 `id` 必須嚴格為 **8 位純英數（`[A-Za-z0-9]{8}`）**，並通過 `--strict` 碰撞與決策雙分支自檢。

## 執行引擎（Excalidraw 專用）
- 繪製 Excalidraw 流程圖時，優先使用本技能內建零依賴引擎 `scripts/flowchart_engine.py`（支援 Markdown 步驟清單與結構化 JSON 輸入，完整實作 ISO 5807 九大標準幾何符號、跨功能泳道、外側回溯路由、8 碼文字 ID、LZ-String 壓縮與 `--strict` 自檢）。

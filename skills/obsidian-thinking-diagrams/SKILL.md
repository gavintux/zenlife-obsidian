---
name: obsidian-thinking-diagrams
description: Generate publication-grade Excalidraw visual thinking diagrams in Obsidian (.excalidraw.md with LZ-String compression), Standard (.excalidraw), or Animated (.animate.excalidraw) formats using four zero-dependency Python 3 layout engines with strict geometric verification — Mind Maps (underline nodes, 9-point Smoothstep monotonic curves, Six Thinking Hats colors, summary brackets, standalone floating topics, topic-note ≡ badges with Obsidian Element Links, smart direct/outer cross-links), Concept Maps (Joseph D. Novak focus question, top-down true graph, mandatory proposition linking words, dashed cross-links), Flowcharts (ISO 5807 9 standard shapes, cross-functional swimlanes, outer-corridor loop-backs), and Systems Maps / Causal Loop Diagrams (neutral variables, unidirectional +/- polarity arrows, R/B parity verification, delay marks, stock/goal/intervention nodes, system narrative). 專為 Obsidian 與 Excalidraw 打造的四大視覺思考繪圖技能，內建四顆零依賴 Python 3 排版與自動碰撞驗證引擎：心智圖（底線節點、零過衝曲線、六頂思考帽順時鐘配色、摘要括號、獨立浮動主題、節點附註 ≡ 雙向連結與智慧關連線）、概念圖（諾瓦克焦點問題、由上而下真圖、箭頭必填連接詞構成命題、虛線交叉連結）、流程圖（ISO 5807 九大標準符號、跨部門泳道、外側回溯通道）與系統思考圖／因果迴路圖（中性變數、單向正負極性箭頭、R/B 負號奇偶自動驗算、// 延遲、存量／目標／對策節點與底部敘事）。當使用者提到「繪製心智圖」「畫心智圖」「心智圖」「思維導圖」「Mind Map」「繪製概念圖」「畫概念圖」「概念圖」「Concept Map」「繪製流程圖」「畫流程圖」「流程圖」「泳道圖」「Flowchart」「繪製系統思考圖」「系統思考圖」「系統圖」「因果迴路圖」「CLD」「Systems Map」時啟用。
version: 1.1.0
---

# Obsidian Thinking Diagrams（四大視覺思考 Excalidraw 繪圖引擎）

將筆記、文章、會議紀錄或腦中靈感，直接轉化為**符合專業方法論、零重疊、可在 Obsidian Excalidraw 立即編輯**的四大視覺思考圖表：

1. **心智圖（Mind Map）** — `scripts/mindmap_engine.py`
2. **概念圖（Concept Map）** — `scripts/conceptmap_engine.py`
3. **流程圖／跨功能泳道圖（Flowchart）** — `scripts/flowchart_engine.py`
4. **系統思考圖／因果迴路圖（Systems Map / CLD）** — `scripts/systems_map_engine.py`

四顆引擎皆採**純 Python 3 標準函式庫**（零外部套件相依），內建純 Python LZ-String Base64 壓縮、Obsidian 解析器安全 **8 碼英數文字 ID（`^[A-Za-z0-9]{8}$`）** 與 `--strict` 幾何／語意自動驗證，避免手寫裸 JSON 造成的文字位移、曲線打結或 Obsidian 解析破圖。

---

## 第一步：判斷圖表類型（四圖選型速查）

若使用者已明確指定圖種，直接進入對應引擎；若使用者只說「幫我把這篇筆記畫成圖」，依內容性質主動選擇最適合的一種：

| 比較維度 | 心智圖 (Mind Map) | 概念圖 (Concept Map) | 流程圖 (Flowchart) | 系統思考圖 / CLD (Systems Map) |
| :--- | :--- | :--- | :--- | :--- |
| **拓撲結構** | **放射狀樹狀階層（Tree）**：單一中心順時鐘展開 | **由上而下真圖（True Graph）**：允許多父節點與交叉連結 | **有向步驟與條件分支**：起止、步驟、決策菱形、跨部門泳道 | **封閉回饋迴路**：增強迴路 (`R`) 與調節迴路 (`B`) |
| **連線標註** | 階層隸屬（跨階層另以虛線標示關聯） | **每條箭頭必填連接詞**，組成完整命題 | 決策條件分支（`是`/`否`、`通過`/`退件`） | **極性（`+`/`−`）與時間延遲（`//`）** |
| **思考本質** | 快速發散、靈感捕捉、閱讀重點歸納 | 客觀知識架構、概念命題關係、本體統整 | 執行工序、SOP 審核、演算法、權責分工 | 複雜問題根因、動態回饋、副作用與槓桿點 |
| **內建規準** | [`references/mindmap-rules.md`](./references/mindmap-rules.md) | [`references/conceptmap-rules.md`](./references/conceptmap-rules.md) | [`references/flowchart-rules.md`](./references/flowchart-rules.md) | [`references/systems-map-rules.md`](./references/systems-map-rules.md) |
| **執行引擎** | `scripts/mindmap_engine.py` | `scripts/conceptmap_engine.py` | `scripts/flowchart_engine.py` | `scripts/systems_map_engine.py` |

---

## 第二步：載入對應規準（支援 Vault 自訂覆寫）

開始整理資料與組裝規格前，**務必先讀取對應的繪圖規準檔**：

1. **優先檢查 Vault 自訂覆寫**：若使用者目前 Vault 的 `.agents/rules/` 下存在對應規準檔（`mindmap-rules.md`、`conceptmap-rules.md`、`flowchart-rules.md`、`systems-map-rules.md`），或使用者另行指定個人規準筆記，優先讀取並遵循其最新設定。
2. **預設內建權威規準**：若 Vault 無自訂覆寫，直接讀取本技能 `references/` 下的對應規準檔作為唯一標準。

---

## 第三步：選擇輸出模式與儲存路徑

### 三種輸出模式（`--mode`）

| 觸發詞 | `--mode` | 副檔名建議 | 用途 |
| :--- | :--- | :--- | :--- |
| 預設、`Excalidraw`、一般畫圖指令 | `obsidian`（預設） | `.<type>.excalidraw.md` | 直接在 Obsidian Excalidraw 外掛中檢視與編修（內建 LZ-String 壓縮；加 `--uncompressed` 可輸出明文 JSON） |
| `標準 Excalidraw`、`standard excalidraw` | `standard` | `.<type>.excalidraw` | 純 JSON 檔，可直接拖入 [excalidraw.com](https://excalidraw.com) 開啟與分享 |
| `動畫圖`、`Excalidraw 動畫`、`animate` | `animated` | `.<type>.animate.excalidraw` | 內含 `customData.animate` 順序，可拖入 [excalidraw-animate](https://dai-shi.github.io/excalidraw-animate/) 匯出 SVG / WebM 動畫 |

### 預設儲存位置
- 若使用者明確指定輸出路徑，依使用者指定路徑輸出。
- 若未指定，偵測當前 Vault 根目錄是否存在 `Excalidraw/` 資料夾：存在則存至 `Excalidraw/<主題>.<type>.excalidraw.md`；不存在則存於目前工作目錄（或依使用者偏好建立 `Excalidraw/`）。

---

## 第四步：呼叫對應引擎生成並 `--strict` 驗證

> 以下範例以 `<skill_dir>` 代表本技能實際安裝目錄（通常為 `.agents/skills/obsidian-thinking-diagrams` 或 `~/.agents/skills/obsidian-thinking-diagrams`）。執行時請先定位本技能目錄，**禁止手寫裸 Excalidraw JSON 跳過引擎**。

### 1. 心智圖引擎（`scripts/mindmap_engine.py`）

完整落實 [`references/mindmap-rules.md`](./references/mindmap-rules.md) 十大規準與進階實務功能：≤9 字關鍵字（名詞為主、專名不拆詞）、MECE 分類、1 點鐘順時鐘展開、六頂思考帽主支同色、底線式分支節點、9 點 Smoothstep 零過衝曲線、分級字號（`24 / 20 / 16 / 14px`）、重點向量圖示、智慧虛線關連線、摘要弧形括號膠囊框、**獨立浮動主題（`floating_topics`）** 與 **節點附註雙向連結（`≡` 圖示＋Obsidian `## Element Links`）**。

- **方式 A｜Markdown 大綱一鍵轉換**：
  ```bash
  python3 <skill_dir>/scripts/mindmap_engine.py \
    path/to/outline.md \
    -o Excalidraw/主題.mindmap.excalidraw.md \
    --strict
  ```
  - 支援 `#` / `##` / `###` 標題與 `-` / `*` 縮排清單混排。
  - 節點行尾可加 `[dot]`、`[diamond]`、`[concentric]`、`[entangle]`、`[split]`、`[star]` 或 `==重點==` / `★` 附加重點向量圖示。
  - **摘要語法**：`- [摘要] 歸納文字`（歸納前面兄弟節點）、`- [摘要:2] ...`（最後 2 項）、`- [摘要:1-3] ...`（區間）、單葉節點尾寫 `=> [摘要] ...`，摘要下方可再縮排延伸子支幹。
  - **獨立浮動主題語法**：於某 `## 主題名稱` 下方加上引用行 `> （浮動主題）`，引擎自動抽離為獨立星芒框浮動迷你心智圖，不與中心主題相連。
  - **跨階層關連線語法**：引用行 `> 關連線：節點A ↔ 節點B（選填標籤）` 自動轉為虛線關連線。
  - **節點附註單一來源雙向連結（推薦做法）**：不需另拆大量零碎小檔，直接於原筆記末尾集中建立 `## 節點附註`（以 `### 分支｜節點` 放附註內容，引擎會自動忽略此附錄章節不畫成主幹），並於大綱節點旁寫 `[[#分支｜節點|📝]]`；引擎自動在畫布繪製 `≡` 附註圖示並寫入 Obsidian 原生 `## Element Links`（畫布上 `Cmd+懸停` 即可預覽附註、`Cmd+點擊` 跳轉，且原筆記反向連結面板自動收錄）。

- **方式 B｜結構化 JSON 規格（推薦用於精準控管六頂思考帽配色、左右平衡配置、摘要、浮動主題、附註連結與智慧關連線）**：
  ```bash
  python3 <skill_dir>/scripts/mindmap_engine.py - \
    -o Excalidraw/主題.mindmap.excalidraw.md \
    --strict << 'EOF'
  {
    "title": "高效筆記工作流",
    "center": { "label": "第二大腦", "subtitle": "記憶交給系統" },
    "branches": [
      {
        "label": "捕捉收集",
        "hat": "white",
        "side": "right",
        "children": [
          { "label": "語音隨記", "icon": "star", "link": "[[來源筆記#捕捉｜語音隨記]]" },
          { "label": "網頁剪藏" }
        ]
      },
      {
        "label": "知識沉澱",
        "hat": "blue",
        "side": "right",
        "children": [
          {
            "label": "原子筆記",
            "children": [
              { "label": "單一概念" },
              { "label": "雙向連結" }
            ],
            "summary": "可跨主題重組複用"
          }
        ]
      },
      {
        "label": "輸出創作",
        "hat": "green",
        "side": "left",
        "children": [
          { "label": "視覺圖表" },
          { "label": "個人短文" }
        ]
      }
    ],
    "floating_topics": [
      {
        "label": "CODE 模型",
        "side": "left",
        "shape": "starburst",
        "y_ratio": 0.36,
        "link": "[[來源筆記#CODE 模型]]",
        "branches": [
          { "label": "Capture\n捕捉", "hat": "blue", "side": "right" },
          { "label": "Organize\n組織", "hat": "red", "side": "right" },
          { "label": "Distill\n萃取", "hat": "yellow", "side": "left" },
          { "label": "Express\n表達", "hat": "green", "side": "left" }
        ]
      }
    ],
    "cross_links": [
      { "from": "雙向連結", "to": "視覺圖表", "label": "結構外化" },
      { "from": "語音隨記", "to": "原子筆記", "route": "direct" }
    ]
  }
  EOF
  ```
  - **中心主題底線下重點摘要（預設必備）**：中心框底線下方須填寫精煉重點摘要（JSON `center.subtitle` 或 Markdown 引用行 `> 中心摘要：...`，建議 8～16 字或 3～4 組核心詞，如 `捨放・自主・放鬆・信賴`；若 Markdown 未手動指定則由引擎自動萃取主幹關鍵詞），讓讀者一眼即可判斷本圖是否為所需資料。
  - **新增進階欄位說明**：
    - `branches[].side`：可選 `"right" | "left"`，用於不對稱心智圖（例如右側 1 條大主幹、左側 2–3 條主幹）維持左右視覺平衡與原圖結構。
    - `node.link`：設定 Obsidian Wikilink（如 `"[[筆記#標題]]"`），畫布上自動繪製 `≡` 附註圖示並同步輸出 `## Element Links`。
    - `floating_topics[]`：獨立浮動迷你心智圖，支援 `shape`（`"starburst"`／`"rectangle"`）、`side`（`"left"`／`"right"`）、`y_ratio` 與多行雙語分支（自動留足行高與防碰撞間距）。
    - `cross_links[].route`：可選 `"direct" | "outer"`；同側內層節點具子分支時自動或手動改走 `"direct"` 局部留白弧線，避免外繞弧線穿越子節點文字。
- **常用參數**：`--mode obsidian|standard|animated`、`--base-font 20`（預設 `20`，自動換算 `24/20/16/14px`）、`--uncompressed`、`--strict`。

---

### 2. 概念圖引擎（`scripts/conceptmap_engine.py`）

完整落實 [`references/conceptmap-rules.md`](./references/conceptmap-rules.md) 諾瓦克概念圖八大規準：頂部焦點問題、由上而下真圖階層（允許多父節點）、Barycenter 防交叉排序、**每條箭頭必填連接詞構成完整命題**、虛線跨分支交叉連結與連接詞膠囊自動避碰。

- **方式 A｜Markdown 大綱／行內命題一鍵轉換**：
  ```bash
  python3 <skill_dir>/scripts/conceptmap_engine.py \
    path/to/note.md \
    -o Excalidraw/主題.conceptmap.excalidraw.md \
    --strict
  ```
  - 引用行 `> 焦點問題：...` 自動設為頂部焦點問題。
  - 清單開頭可寫 `[連接詞]` 指定關係（如 `- [促進] 有意義學習`），任意行可寫 `概念A --[連接詞]--> 概念B` 新增虛線跨分支交叉連結。

- **方式 B｜結構化 JSON 規格（推薦用於精準命題、多父節點與跨分支交叉連結）**：
  ```bash
  python3 <skill_dir>/scripts/conceptmap_engine.py - \
    -o Excalidraw/主題.conceptmap.excalidraw.md \
    --strict << 'EOF'
  {
    "title": "概念圖與有意義學習",
    "focus_question": "概念圖如何促進有意義的學習？",
    "nodes": [
      { "id": "cm", "label": "概念圖", "level": 0, "color": "blue" },
      { "id": "prop", "label": "命題結構", "level": 1, "color": "teal" },
      { "id": "prior", "label": "先前知識", "level": 1, "color": "green" },
      { "id": "ml", "label": "有意義學習", "level": 2, "color": "amber" }
    ],
    "edges": [
      { "from": "cm", "to": "prop", "label": "透過連接詞構成" },
      { "from": "cm", "to": "prior", "label": "外化並連結" },
      { "from": "prop", "to": "ml", "label": "促進" },
      { "from": "prior", "to": "ml", "label": "作為同化基礎" },
      { "from": "prop", "to": "prior", "label": "重組與校準", "cross_link": true }
    ]
  }
  EOF
  ```
- **常用參數**：`--mode obsidian|standard|animated`、`--uncompressed`、`--seed <int>`、`--strict`（檢查節點／文字重疊、漏填連接詞與 8 碼文字 ID）。

---

### 3. 流程圖與泳道圖引擎（`scripts/flowchart_engine.py`）

完整落實 [`references/flowchart-rules.md`](./references/flowchart-rules.md) ISO 5807:1985 八大規準：完整實作九大幾何符號（`terminal`、`process`、`decision`、`io`、`predefined`、`database`、`document`、`manual`、`preparation`）、跨部門垂直泳道（`swimlanes`）、決策雙分支驗證與外側回溯通道（零穿框）。

- **方式 A｜Markdown 步驟清單一鍵轉換**：
  ```bash
  python3 <skill_dir>/scripts/flowchart_engine.py \
    path/to/sop.md \
    -o Excalidraw/主題.flowchart.excalidraw.md \
    --strict
  ```
  - 支援 `## 泳道名稱` 自動建立跨功能泳道、步驟清單搭配 `[terminal]`/`[decision]`/`[io]`/`[document]`/`[database]`/`[predefined]`/`[manual]`/`[preparation]` 標記，以及 `步驟A --[條件]--> 步驟B` 分支與回溯語法。

- **方式 B｜結構化 JSON 規格（推薦用於跨功能泳道與複雜回溯迴圈）**：
  ```bash
  python3 <skill_dir>/scripts/flowchart_engine.py - \
    -o Excalidraw/主題.flowchart.excalidraw.md \
    --strict << 'EOF'
  {
    "title": "專案需求審核流程圖",
    "flowchart_type": "跨功能流程圖",
    "swimlanes": ["提案人", "產品負責人", "工程團隊"],
    "nodes": [
      { "id": "s1", "label": "開始：提交需求單", "shape": "terminal", "lane": "提案人" },
      { "id": "s2", "label": "撰寫規格與驗收標準", "shape": "document", "lane": "產品負責人" },
      { "id": "s3", "label": "技術評估是否可行？", "shape": "decision", "lane": "工程團隊" },
      { "id": "s4", "label": "排入迭代開發", "shape": "process", "lane": "工程團隊" },
      { "id": "s5", "label": "驗收上線結案", "shape": "terminal", "lane": "產品負責人" }
    ],
    "edges": [
      { "from": "s1", "to": "s2" },
      { "from": "s2", "to": "s3" },
      { "from": "s3", "to": "s2", "label": "否：調整規格" },
      { "from": "s3", "to": "s4", "label": "是：確認估時" },
      { "from": "s4", "to": "s5", "label": "完成交付" }
    ]
  }
  EOF
  ```
- **常用參數**：`--mode obsidian|standard|animated`、`--uncompressed`、`--seed <int>`、`--strict`（檢查節點／文字重疊、決策菱形少於 2 分支與 8 碼文字 ID）。

---

### 4. 系統思考圖／因果迴路圖引擎（`scripts/systems_map_engine.py`）

完整落實 [`references/systems-map-rules.md`](./references/systems-map-rules.md) 十大系統思考規準：中性可升降名詞變數、四種語意節點（`variable` / `stock` / `goal` / `intervention`）、單向平滑曲線箭頭（雙向自動反向彎曲、禁雙頭箭頭）、`+`/`−` 極性徽章、`//` 時間延遲、**自動驗算 `R/B` 負號奇偶**、自動迴路排版（單圈橢圓、雙圈 8 字形、多圈力導向、DAG 分層或自訂網格 `pos: [gx, gy]`）與底部系統敘事／基模／槓桿卡片。

- **方式 A｜輕量 Markdown / DSL 一鍵轉換**：
  ```bash
  python3 <skill_dir>/scripts/systems_map_engine.py \
    path/to/systems-map.md \
    -o Excalidraw/主題.systems-map.excalidraw.md \
    --strict
  ```
  - 支援語法範例：
    ```markdown
    # 口碑成長與服務承載系統圖
    > 活躍使用者帶來口碑成長，但若服務擴編跟不上，負載延遲拉低品質與續約率。
    基模：成長與投資不足 (Growth and Underinvestment)
    槓桿：第 6 層資訊流（把客服負載即時回傳投放團隊）＋ 提前擴編產能

    - 活躍使用者 -> (+) 滿意使用者數
    - 滿意使用者數 -> (+) 口碑推薦量
    - 口碑推薦量 -> (+) 新進使用者
    - 新進使用者 -> (+) 活躍使用者
    - 活躍使用者 -> (+) 服務負載
    - 服務負載 -> (-, 延遲) 回應品質
    - 回應品質 -> (+) 續約率
    - 續約率 -> (+) 活躍使用者
    - [目標] 預期回應品質 -> (+) 產能擴編壓力
    - [對策] 導入FAQ自助服務 -> (-) 服務負載

    - [迴路 R-1 口碑推薦] 活躍使用者 -> 滿意使用者數 -> 口碑推薦量 -> 新進使用者
    - [迴路 B-1 服務承載平衡] 活躍使用者 -> 服務負載 -> 回應品質 -> 續約率
    ```

- **方式 B｜結構化 JSON 規格（支援自訂網格 `pos`、存量／目標／對策與紅線 `highlight`）**：
  ```bash
  python3 <skill_dir>/scripts/systems_map_engine.py - \
    -o Excalidraw/主題.systems-map.excalidraw.md \
    --strict << 'EOF'
  {
    "title": "跨部門「一邊輸血、一邊流血」系統圖",
    "narrative": "銷售端為補足訂單落差承諾大量客製化服務，導致交付團隊超載、服務品質延遲下滑，進而造成舊客流失。",
    "archetype": "弄巧成拙的解法 (Fixes That Fail) × 成長與投資不足",
    "leverage": "第 5 層規則（設立客製化核准邊界）與第 6 層資訊流（即時共享產能負載看板）",
    "nodes": [
      { "id": "goal", "label": "目標訂單數", "type": "goal", "pos": [0, 0] },
      { "id": "gap", "label": "訂單數落差", "type": "variable", "pos": [1, 0] },
      { "id": "sales", "label": "銷售爭取訂單努力", "type": "variable", "pos": [2, 0] },
      { "id": "orders", "label": "現有訂單數", "type": "stock", "pos": [1, 1] },
      { "id": "custom", "label": "客製化服務承諾", "type": "variable", "pos": [3, 1] },
      { "id": "load", "label": "交付團隊工作壓力", "type": "variable", "pos": [3, 2] },
      { "id": "qual", "label": "服務品質", "type": "variable", "pos": [1, 2] },
      { "id": "iv", "label": "建立客製化邊界與產能看板", "type": "intervention", "pos": [3, 0] }
    ],
    "edges": [
      { "from": "goal", "to": "gap", "polarity": "+" },
      { "from": "orders", "to": "gap", "polarity": "-" },
      { "from": "gap", "to": "sales", "polarity": "+" },
      { "from": "sales", "to": "orders", "polarity": "+" },
      { "from": "sales", "to": "custom", "polarity": "+", "highlight": true },
      { "from": "orders", "to": "load", "polarity": "+" },
      { "from": "custom", "to": "load", "polarity": "+", "highlight": true },
      { "from": "load", "to": "qual", "polarity": "-", "delay": true, "highlight": true },
      { "from": "qual", "to": "orders", "polarity": "+", "highlight": true },
      { "from": "iv", "to": "custom", "polarity": "-" }
    ],
    "loops": [
      { "id": "B-1", "type": "B", "name": "業績補齊調節", "nodes": ["gap", "sales", "orders"] },
      { "id": "R-1", "type": "R", "name": "客製超載失血", "nodes": ["gap", "sales", "custom", "load", "qual", "orders"] }
    ]
  }
  EOF
  ```
- **常用參數**：`--mode obsidian|standard|animated`、`--uncompressed`、`--seed <int>`、`--strict`（檢查節點／文字重疊、漏畫迴路邊、`R/B` 負號奇偶標錯與 8 碼文字 ID）。

---

## 第五步：輸出回報與檢視指引

引擎以 `--strict` 通過並寫入檔案後，簡潔回報使用者：
1. **檔案路徑與圖表類型**（例如：`Excalidraw/主題.systems-map.excalidraw.md`，並簡述為何選用此圖種與核心結構）。
2. **開啟方式**：
   - **Obsidian 模式**：在 Obsidian 中開啟該 `.excalidraw.md` 檔案即可直接以 Excalidraw 畫布檢視與拖拉編輯（若預設顯示 Markdown 原碼，點擊右上角選單選擇 `Open as Excalidraw Drawing`）。
   - **Standard 模式**：拖入 [excalidraw.com](https://excalidraw.com) 開啟。
   - **Animated 模式**：拖入 [excalidraw-animate](https://dai-shi.github.io/excalidraw-animate/) 播放並匯出 SVG / WebM。
3. **驗證摘要**：說明 `--strict` 自檢結果（如零重疊、零過衝、`R/B` 迴路極性已通過驗算等），並詢問是否需要調整節點、配色或視角。
4. **防覆寫合併提醒（Obsidian Excalidraw 實務）**：若使用者要求原地重繪**正在 Obsidian Excalidraw 分頁中開啟的既有 `.excalidraw.md` 檔**，外部覆寫同檔名可能觸發 Excalidraw 依元件 ID 自動合併新舊畫布（造成雙重重疊殘影）；建議請使用者先關閉該分頁再覆寫，或改輸出至新檔名並同步更新來源筆記的反向連結。

---

## 選用進階設定：跨工具共用四份繪圖規準

本技能已將四份規準內建於 `references/`，安裝後即可開箱使用。若使用者同時有安裝 Mermaid（`mermaid-visualizer`）或 Obsidian Canvas（`obsidian-canvas-creator`）等其他視覺化技能，並希望**跨工具一律強制遵守**這四套思考圖表規準，可選擇將 `references/*-rules.md` 複製到 Vault 的 `.agents/rules/` 目錄下，讓 AI Agent 在每次繪圖前自動載入。

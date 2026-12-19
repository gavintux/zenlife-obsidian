# zenLife for Obsidian (`gavintux/zenlife-obsidian`)

> A curated collection of **8 Agent Skills** and **starter templates/Bases** for **Obsidian** workflows — multi-format file importing, business card CRM, wikilink expansion, daily inbox synthesis, low-entropy periodic reviews, authentic personal-voice writing with self-gap auditing, publication-grade Excalidraw visual thinking diagrams (Mind Map, Concept Map, Flowchart, Systems Map / CLD), and unified scheduled automation management (`automations.md` for local Antigravity or remote Linux crontab).
>
> 一套專為 **Obsidian** 知識庫打造的 AI Agent Skills 與開箱範本集合，涵蓋外部文件轉檔匯入、名片拍照建檔、雙向連結詞條擴充、每日收件匣靈感彙整、日／週／月深度復盤、個人風格寫作與定稿回寫演化、「四大視覺思考 Excalidraw 繪圖引擎（心智圖、概念圖、流程圖、系統思考圖）」，以及以 `automations.md` 統一管理本機 Antigravity 與遠端 Linux 排程的自動服務總控，遵循 [Agent Skills](https://agentskills.io/) 開放標準，相容 Antigravity、Claude Code、Gemini CLI、Cursor 等 AI 工具。

**快速導覽**：[關於 zenLife](#關於-zenlife-about-zenlife) · [新手 5 步驟無痛安裝](#新手-5-步驟無痛安裝與設定-getting-started) · [既有使用者更新指南](#既有使用者升級與版本更新指南-upgrading) · [收錄 8 個 Skills 一覽](#收錄-8-個-skills-一覽-included-skills) · [各 Skill 快速使用指南](#各-skill-快速使用指南-quick-start) · [建議 Vault 結構](#客製化與建議-vault-結構-customization) · [開箱範本包](#初學者開箱範本包-starter-templates--bases) · [推薦外掛與延伸 Skills](#推薦搭配的-obsidian-外掛程式-recommended-obsidian-plugins)

---

## 關於 zenLife (About zenLife)

> **zenLife：記憶交給系統，當下留給自己。**
>
> *zenLife — Entrust memory to the system. Keep the present for yourself.*

我打造了一個叫 **zenLife** 的系統，核心很簡單：**記憶交給系統，當下留給自己。**

生活中任何想法、感受、見聞與人脈，我隨手餵給它；它會在我定好的時間裡，依我規劃的規格自動整理、彙整與復盤，像有機體一樣隨時間慢慢長厚。腦袋空出來了，人就能專注在眼前的思考、判斷與選擇，表裏如一，也更有底氣面對未來的變化。

### 理念核心

- **心法｜空才能載萬物**：不把人腦當硬碟，把記憶卸給系統，還自己一片清明當下。
- **運作｜依三道而行**：
  - **天道（時序節律）**：依定時自動化代謝、整理、復盤，不靠意志力硬撐。
  - **地道（厚載化育）**：系統承接日常一切碎片，沉澱為隨手可取用的養分與底氣。
  - **人道（表裏如一）**：不虛假、不內耗，專心活在當下，真誠面對每一個人事物與選擇。

---

## 新手 5 步驟無痛安裝與設定 (Getting Started)

如果你是第一次使用 **Obsidian + AI Agent**，照著以下 **5 個步驟由上而下**完成，大約 10–15 分鐘即可建立可運作的第二大腦工作流。

### 步驟 1：安裝基礎軟體並建立 Obsidian Vault
1. **安裝 [Obsidian](https://obsidian.md/)**，開啟後建立一個新的知識庫資料夾（Vault，例如 `~/Obsidian/MyVault`）。
2. **安裝 AI 工具**：安裝 **Antigravity**（或 Claude Code、Gemini CLI、Cursor 等支援 Agent Skills 的工具），並**以你的 Obsidian Vault 資料夾作為工作區開啟**。
3. **確認本機環境**：開啟終端機輸入以下指令，確認已安裝 **Python 3.9+** 與 **Node.js 18+**（供轉檔腳本與 `npx skills` CLI 使用）：
   ```bash
   python3 --version   # 需 >= 3.9
   node --version      # 需 >= 18.0
   ```

---

### 步驟 2：首次使用 Obsidian 必做基礎設定

> [!IMPORTANT]
> 建議在開始建立筆記與執行 Skills 之前，先進入 Obsidian **設定（Settings，快捷鍵 `Cmd/Ctrl + ,`）** 完成以下一次性的基礎設定，避免日後出現連結斷裂或日期格式錯誤：

1. **檔案與連結（Files & Links）**
   - **新筆記的預設建立位置**：設為指定資料夾（如 `00inbox` 或 `Notes`），避免根目錄雜亂。
   - **新連結格式**：選擇「儘可能使用最短路徑」，並開啟 **使用 `[[Wikilinks]]`**。
   - **自動更新內部連結**：務必開啟，移動或重新命名筆記時才不會產生斷鏈。
   - **附件預設存放位置**：設為指定資料夾 `Attachment`（與本倉庫 `Attachment/cards/` 等結構對齊）。
2. **核心外掛程式（Core Plugins）**
   - **反向連結（Backlinks）**：務必開啟（建議同時開啟「在文件中顯示反向連結」），隨時檢視概念間的雙向脈絡。
   - **每日筆記（Daily Notes）**：開啟並設定新檔案位置為 `Daily`、日期格式 `YYYY-MM-DD`、範本檔案指向 `Templates/Daily Note Template`（步驟 5 會提供開箱範本）。
   - **模板（Templates）**：開啟並完成以下設定：
     - **範本資料夾位置**：`Templates`
     - **日期格式**：`YYYY-MM-DD`（Obsidian 內建模板採用 Moment.js 語法，需使用大寫 `YYYY` 與 `DD`；若填小寫 `yyyy-mm-dd` 會無法正確替換年份與日期）
     - **時間格式**：`HH:mm`（24 小時制）
   - **其他建議開啟的核心外掛**：**Bases**（檢視 `.base` 資料庫視圖必開）、**屬性檢視（Properties view）**、**外連連結（Outgoing links）**、**大綱（Outline）**、**白板（Canvas）**、**指令面板（Command palette）**、**快速切換器（Quick switcher）**。
3. **第三方外掛程式（Community Plugins）**
   - 首次使用時，先點選「**關閉安全模式（開啟第三方外掛）**」，再點擊「瀏覽（Browse）」搜尋並安裝下方「[推薦搭配的 Obsidian 外掛程式](#推薦搭配的-obsidian-外掛程式-recommended-obsidian-plugins)」。
   - 安裝完成後別忘了**將外掛開關切為啟用**；若安裝了 **Templater**，請在 Templater 設定中同樣將範本資料夾指定為 `Templates`。
4. **外觀與備份（選用但強烈建議）**
   - **外觀（Appearance）**：可於「主題 → 管理」安裝 **Minimal** 主題，並搭配 **Minimal Theme Settings** 調整舒適的字體與閱讀寬度。
   - **版本備份**：建議使用 Obsidian Sync、雲端硬碟同步或 Git 定期備份整個 Vault，讓 AI Agent 協作更有安全感。

---

### 步驟 3：初始化 Vault 目錄與 LLM-Wiki 第二大腦架構

在 Antigravity（或你使用的 AI 工具）開啟你的 Obsidian Vault 後，將以下 Prompt 完整貼給 Agent 執行，一鍵建立 PARA + `AboutMe` + `wiki/` 標準目錄與 `agent.md` 權限規範：

```text
實作符合 Karpathy LLM-Wiki (https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) 理念的第二大腦系統，並適配標準 PARA 的 Obsidian Vault 目錄架構。

請依照以下具體步驟逐步引導我完成初始化：

【步驟 1：建立完整 Vault 目錄結構】
請檢查並使用 Shell 命令（如 mkdir -p）或檔案工具，在目前 Vault 根目錄下建立以下標準目錄架構（若目錄已存在則保留，僅補齊缺失部分）：
- 00inbox/
- 00inbox/cards/
- 01專案/DailySummaries/
- 02領域/AboutMe/Context/
- 02領域/AboutMe/Judgment/
- 02領域/人脈名片/
- 03資料/raw/
- 03資料/Clippings/
- 04檔案/
- wiki/概念/
- wiki/綜合/
- Daily/
- Excalidraw/
- Notes/
- Templates/
- Attachment/cards/

【步驟 2：建立核心規格檔 agent.md】
在 Vault 根目錄建立包含完整運作規則的 agent.md，明確規範以下核心原則：
1. 目錄權限與邊界：
   - 「讀寫區」：僅限 wiki/（包含 index.md、log.md、概念/、綜合/）。Agent 的所有百科生成、改寫與索引更新皆發生在此。
   - 「受質輸入區（Ingest Sources）」：00inbox/、03資料/raw/、03資料/Clippings/、Daily/、Notes/。
   - 「嚴格唯讀」：03資料/raw/ 與 03資料/Clippings/ 保存原始文本，Agent 絕不修改或覆寫。01專案/ 與 02領域/ 除非我明確指示，否則不隨意變更。
2. 知識注入（Ingest）規範：
   - 拒絕全文搬運：提煉出核心定義、邏輯架構與概念本質，濃縮比率維持在原文 10%～25%。
   - 增量綜合（Incremental Synthesis）：處理新內容時，先比對 wiki/ 既有條目；若存在則以「增量整合」更新，嚴禁無預警覆蓋舊有脈絡；若不存在則新建條目。
   - 衝突避讓：若 Notes/ 目錄中已存在同名個人筆記，則以 Notes/ 優先，wiki/ 應以雙向連結直接引用，避免在 wiki/概念/ 產生同名分裂檔案。
   - 溯源規範：所有在 wiki/ 產生的條目，YAML Frontmatter 必須包含 sources: [指向 03資料/、00inbox/ 或 Daily/ 的雙向連結]、updated 日期與 categories: wiki。
   - 連結語法：內文一律採用 Obsidian 標準雙向連結語法 [[條目名稱]]。

【步驟 3：初始化 wiki/ 基礎檔案】
在 wiki/ 目錄下建立初始骨架：
1. wiki/index.md：作為全域知識地圖（MOC），建立主題分類架構（如專業領域、系統思考、資訊科技、閱讀筆記、生活觀察等，可依個人興趣調整），並保留動態條目索引區。
2. wiki/log.md：建立變更日誌格式（包含日期、操作類型、來源檔案路徑、新增/更新之 Wiki 條目摘要）。

【步驟 4：資料注入（Ingest）實戰示範】
模擬一個真實情境：假設 03資料/Clippings/ 下有一篇長文剪藏，展示完整的注入流程：
1. 讀取並提煉核心觀點。
2. 在 wiki/概念/ 或 wiki/綜合/ 生成結構化條目（展示包含 YAML 溯源、[[雙向連結]] 的完整 Markdown 格式）。
3. 展示如何自動將該條目註冊回 wiki/index.md。
4. 展示在 wiki/log.md 寫入該次操作紀錄。

請確認以上架構，並從「步驟 1：建立完整 Vault 目錄結構」開始執行指令並提供逐步輸出。從現在起，每一次互動皆受此 agent.md 規範約束。
```

---

### 步驟 4：安裝本倉庫的 8 個 Skills

你可以選擇**方式 A（對 AI 說話安裝，最適合新手）**或**方式 B（終端機一鍵指令）**：

#### 方式 A：在 Antigravity Agent 中透過 `find-skills` 安裝（推薦新手）
1. 先安裝搜尋與下載幫手 `find-skills`，在 Agent 對話框中輸入：
   ```text
   到 skills.sh 網站幫我下載 find-skills (到目前資料夾)
   ```
   > 亦可於終端機直接安裝：`npx skills add vercel-labs/skills@find-skills`
2. 接著在對話框中輸入：
   ```text
   幫我從 gavintux/zenlife-obsidian 安裝全部 8 個 Obsidian skills 到目前資料夾
   ```

#### 方式 B：透過終端機 [Skills CLI (`npx skills`)](https://skills.sh/) 一鍵安裝
在你的 Vault 資料夾內開啟終端機執行：
```bash
# 1. 列出本倉庫所有可用 Skills
npx skills add gavintux/zenlife-obsidian --list

# 2. 互動式安裝本倉庫 Skills（可一次全選安裝到目前專案）
npx skills add gavintux/zenlife-obsidian

# 3. 或全域安裝單一 Skill（範例）
npx skills add gavintux/zenlife-obsidian --skill vault-file-importer -g
npx skills add gavintux/zenlife-obsidian --skill obsidian-import-card -g
npx skills add gavintux/zenlife-obsidian --skill obsidian-wikilink-expander -g
npx skills add gavintux/zenlife-obsidian --skill obsidian-daily-review -g
npx skills add gavintux/zenlife-obsidian --skill obsidian-review -g
npx skills add gavintux/zenlife-obsidian --skill write-in-my-voice -g
npx skills add gavintux/zenlife-obsidian --skill obsidian-thinking-diagrams -g
npx skills add gavintux/zenlife-obsidian --skill obsidian-automations -g
```

> 亦可透過 `npx skills find` 搜尋：`npx skills find obsidian --owner gavintux`

---

### 步驟 5：建立個人寫作基準、套用開箱範本並驗證

1. **一鍵建立 `AboutMe` 個人基準檔（推薦，免手動複製）**：
   安裝完成後，直接在 Agent 對話框中輸入：
   ```text
   幫我初始化個人寫作基準
   ```
   `write-in-my-voice` 會自動檢查並建立 `02領域/AboutMe/Context/` 與 `02領域/AboutMe/Judgment/`，從隨附範本生成以下 4 份活文件（已存在則保留不覆蓋），並透過 3 個簡短提問協助你填入個人基準：
   - `02領域/AboutMe/Judgment/我的寫作風格憲法.md`（必備，三技能共用語氣基準）
   - `02領域/AboutMe/Judgment/我的決策原則.md`（目標函數、溝通界線與去識別化紅線）
   - `02領域/AboutMe/Context/我的簡歷.md`（背景摘要與語音轉寫常用專名詞表）
   - `02領域/AboutMe/Context/我的個性.md`（性格優勢與 AI 互動偏好）
   > 亦可手動從 [`skills/write-in-my-voice/assets/`](./skills/write-in-my-voice/assets/) 複製上述 4 份範本；若暫時略過也不會報錯，所有 Skill 皆內建「講誠、白話、去 AI 味」預設規範。
2. **複製初學者開箱範本包（推薦）**：
   將本倉庫 [`templates/`](./templates/) 內的所有檔案（包含 `Input/` 與 `Bases/`）複製到你 Vault 的 `Templates/` 資料夾。
3. **驗證安裝成功（挑一句試試看）**：
   - 在 `00inbox/` 隨手寫一篇今天的小筆記，對 Agent 說：`彙整今日`
   - 丟幾句今天發生的事給 Agent，說：`幫我用我的風格寫一篇社群短文`
   - 晚間對 Agent 說：`復盤今日`
   - 挑一篇筆記對 Agent 說：`幫我把 @某篇筆記.md 畫成心智圖`（或概念圖、流程圖、系統思考圖）
   - 想把日常彙整與復盤交給排程自動跑，對 Agent 說：`初始化自動服務`（建立 `automations.md` 並選擇本機 Antigravity 或遠端 Linux 伺服器）

---

## 收錄 8 個 Skills 一覽 (Included Skills)

| Skill | 功能簡介 | 主要特色 | 適用情境 |
| :--- | :--- | :--- | :--- |
| **[`vault-file-importer`](./skills/vault-file-importer/SKILL.md)** | 外部文件／資料夾轉檔匯入 Obsidian | 支援 PDF、DOC/DOCX、ODT、RTF、XLS/XLSX/ODS/CSV、PPT/PPTX/ODP、HTML；**動態偵測目標 Vault 屬性與範本**，忠實轉檔不改寫原文 | 匯入會議紀錄、研習講義、公文、簡報與批次資料夾 |
| **[`obsidian-import-card`](./skills/obsidian-import-card/SKILL.md)** | 名片照片辨識與人脈管理 | 多模態辨識單張／雙面／批次名片照（支援 iPhone HEIC）；自動偵測重複聯絡人並轉為「再次見面」紀錄；附 Obsidian Bases (`Cards.base`) | 手機拍名片同步收件匣、電腦批次建檔、人脈互動追蹤 |
| **[`obsidian-wikilink-expander`](./skills/obsidian-wikilink-expander/SKILL.md)** | 雙向連結詞條與空白筆記自動擴充 | 掃描筆記中未建立的 `[[Wikilinks]]` 或空白檔，全庫防重檢查後依類別（書名、作者、人物、景點、地點、狀態、概念等）套用範本建檔 | 快速補齊原子筆記與未建檔的雙向連結概念卡 |
| **[`obsidian-daily-review`](./skills/obsidian-daily-review/SKILL.md)** | 每日收件匣靈感與語音隨記彙整（v1.6） | 掃描 `00inbox/` 當日或指定日期筆記，自動對齊風格憲法產出白話短段彙整、標註 SOP 候選與 1–3 項行動，支援同日增量追加與安全封存（另附選用 Apple 捷徑） | 每日清空 Inbox、整理語音轉文字碎片靈感 |
| **[`obsidian-review`](./skills/obsidian-review/SKILL.md)** | 日／週／月週期閉環復盤（v3.2） | 整合 Vault 變更筆記、風格憲法與選用 Google Calendar / Tasks，以去顧問腔白話語氣、收穫心態、一事深盤、3 日滯留待辦斷捨離生成精煉復盤 | 每日晚間復盤、每週／每月回顧與行動校準 |
| **[`write-in-my-voice`](./skills/write-in-my-voice/SKILL.md)** | 個人風格寫作、差距審計與演化（v1.1） | 內建一鍵初始化 `AboutMe` 4 份個人基準檔，經「初稿 → 6 項自我差距審計 → 改寫二稿」產出去 AI 味文章；支援社群短文（自動風險去識別化）、實名日誌寫入、長文與定稿回寫演化 | 寫社群貼文、潤飾文章、記錄實名日誌、持續養成專屬文風 |
| **[`obsidian-thinking-diagrams`](./skills/obsidian-thinking-diagrams/SKILL.md)** | 四大視覺思考 Excalidraw 繪圖引擎（v1.0） | 內建 4 顆零依賴 Python 3 排版引擎與 4 份繪圖規準，一鍵產出**心智圖、概念圖、流程圖／泳道圖、系統思考圖（CLD）**；內建 LZ-String 壓縮、8 碼文字 ID 與 `--strict` 零碰撞／極性奇偶自動驗證 | 讀書與知識架構視覺化、跨部門 SOP 泳道圖、複雜問題因果迴路與槓桿點剖析 |
| **[`obsidian-automations`](./skills/obsidian-automations/SKILL.md)** | 排程自動服務總控（v1.0） | 以 Vault 根目錄 `automations.md`（服務名稱、啟用時間、執行動作）為單一設定來源，一鍵**啟用／修改／停用／重啟／查看**自動服務，自由選擇**本機端 Antigravity** 或**遠端 Linux 伺服器（crontab）**並內建防重複執行與備份納管 | 定時自動導入 Wiki、匯入名片、每日靈感彙整與日／週／月復盤 |

> **三技能連動亮點**：只要在 Vault 維護一份 `02領域/AboutMe/Judgment/我的寫作風格憲法.md`，**`write-in-my-voice`**、**`obsidian-daily-review`** 與 **`obsidian-review`** 都會自動讀取同一份活文件作為語氣基準，實現「全庫去 AI 味、越用越像你」。

---

## 各 Skill 快速使用指南 (Quick Start)

### 1. `vault-file-importer` — 外部檔案轉檔匯入

不綁定特定 Vault 結構，執行時會自動掃描你的 `.obsidian/types.json`、`Templates/` 與資料夾架構，寫入前會顯示預覽供確認。

- **觸發指令範例**：
  - `匯入 ~/Downloads/會議記錄.docx`
  - `匯入 ~/Downloads/研習簡報.pptx`
  - `匯入 ~/Downloads/專案資料夾 所有檔案`
- **內建起始範本**：若你的 Vault `Templates/` 尚未建立範本，[`skills/vault-file-importer/assets/templates/`](./skills/vault-file-importer/assets/templates/) 附帶 8 份標準範本（Meeting、Conference、Conference Session、Event、Clipping、Project、NoteTemplate、spark）可直接沿用或複製至 Vault。
- **環境需求**：Python 3（內建腳本採純標準函式庫；進階格式轉檔可選裝 LibreOffice / `markitdown[all]` / `pandoc`，詳見 [`skills/vault-file-importer/references/format-conversion.md`](./skills/vault-file-importer/references/format-conversion.md)）。

### 2. `obsidian-import-card` — 名片辨識與人脈管理

支援手機拍照同步至收件匣（`00inbox/cards/`）或直接匯入電腦圖片，並內附 Obsidian Bases 多維檢視設定。

- **觸發指令範例**：
  - `處理收件匣名片`
  - `匯入名片 ~/Downloads/card_front.heic ~/Downloads/card_back.heic`
  - `匯入名片 ~/Downloads/名片資料夾/`
  - `記錄再次見面：今天和王大明開會討論專案進度`
- **初始化資產**：將 [`skills/obsidian-import-card/assets/`](./skills/obsidian-import-card/assets/) 內的 `Card Template.md`、`Cards.base`、`Meetings.base` 與 `00人脈名片總覽.md` 複製到你的 Vault 對應目錄即可開箱使用。
- **詳細說明**：見 [`skills/obsidian-import-card/README.md`](./skills/obsidian-import-card/README.md)。

### 3. `obsidian-wikilink-expander` — 雙向連結詞條擴充器

掃描目標筆記中的所有 `[[雙向連結]]`（自動去除別名與錨點），排除 Vault 內已存在的同名筆記後，自動判斷實體類別並套用對應範本建立原子筆記。

- **觸發指令範例**：
  - `解釋 @某篇筆記.md`
  - `解釋 某篇筆記.md`
  - `expand wikilinks in Note.md`
- **內建範本與 Bases**：位於 [`skills/obsidian-wikilink-expander/templates/`](./skills/obsidian-wikilink-expander/templates/)，包含 Book、Author、People、Trip、Attraction、Place、States、Nouns 等 8 種範本，以及 `Bases/Books.base` 與 `Bases/Meetings.base`（若 Vault 的 `Templates/` 已有同名範本則優先使用）。

### 4. `obsidian-daily-review` — 每日收件匣靈感彙整（v1.6）

掃描 Vault 收件匣（預設 `00inbox/`）中符合指定日期的 Markdown 筆記，自動對齊《我的寫作風格憲法》產出 2–4 句白話短段彙整（禁用顧問／AI 黑話），並將原始筆記安全封存至 `_archive/YYYY-MM/`，支援同日多次增量追加。

- **觸發指令範例**：
  - `彙整今日` / `整理今日靈感` / `daily review`
  - `彙整 2026-12-01` / `整理昨天`
- **選用 Apple 捷徑（iOS / iPadOS / macOS）**：[`shortcuts/靈感.shortcut`](./shortcuts/%E9%9D%88%E6%84%9F.shortcut) — 獨立存放於倉庫頂層 `shortcuts/`（維持 Skill 套件純文字可審計），支援語音聽寫並呼叫 Gemini 2.5 Flash 自動校對錯字與標點後存入 `00inbox/`（已去敏並內建匯入設定引導，匯入時填入你自己的 Gemini API Key 與選擇 Vault 的 `00inbox/` 資料夾即可使用；若無 Key 亦會自動保存原始聽寫文字）。
- **獨立 CLI 腳本**：
  ```bash
  python3 skills/obsidian-daily-review/scripts/process_inbox.py --vault "/path/to/your/vault" --date 2026-12-01 --dry-run
  ```

### 5. `obsidian-review` — 日／週／月週期閉環復盤（v3.2）

結合 Vault 近期異動筆記、前 3 期復盤紀錄、個人寫作風格憲法與選用的 Google Calendar / Tasks，以「清醒誠實老朋友」的去顧問腔白話語氣產出 3 分鐘可讀完的結構化復盤日誌；執行日復盤時會自動先串接 `obsidian-daily-review` 處理未彙整的收件匣筆記。

- **觸發指令範例**：
  - 日誌：`復盤` / `復盤今日` / `復盤 2026-12-01`
  - 週誌：`復盤本週` / `復盤週誌 2026-W49`
  - 月誌：`復盤本月` / `復盤月誌 2026-12`
- **內建範本與 Base**：位於 [`skills/obsidian-review/assets/`](./skills/obsidian-review/assets/)（包含 `Daily-Review.md`、`Weekly-Review.md`、`Monthly-Review.md` 與 `Review.base`；若 Vault 已有 `Templates/Journal/*.md` 則自動優先採用）。
- **選用整合（Google Calendar & Tasks）**：
  ```bash
  python3 -m venv skills/obsidian-review/scripts/.venv
  skills/obsidian-review/scripts/.venv/bin/pip install -r skills/obsidian-review/scripts/requirements.txt
  # 放入自行申請的 Google OAuth 桌面憑證 credentials.json 後執行：
  skills/obsidian-review/scripts/.venv/bin/python skills/obsidian-review/scripts/fetch_google_data.py --reauth
  ```
  > 切勿將個人 `credentials.json` 或 `token.json` 提交至公開倉庫。

### 6. `write-in-my-voice` — 個人風格寫作、差距審計與演化（v1.1）

以你 Vault 內的 `02領域/AboutMe/Judgment/我的寫作風格憲法.md` 為單一真理來源（Single Source of Truth），透過「草擬初稿 → 6 項自我差距審計 → 徹底改寫二稿」產出去 AI 味、自然流暢的文章，並支援首次一鍵自動建置與四種模式自動切換：

- **首次初始化**：對 Agent 說 `幫我初始化個人寫作基準`（或 `建立 AboutMe 基準檔`），即會自動建立 `02領域/AboutMe/Context/` 與 `Judgment/` 目錄與 4 份個人基準檔並引導填寫。
- **四種工作模式與觸發指令範例**：
  - **模式 A｜對外社群短文（預設，250–500 字）**：`幫我寫社群短文：[貼上幾句真實想法]`（若涉進行中爭議或敏感內部事務，自動提醒風險並去識別化）
  - **模式 B｜對內個人日誌（實名留痕，150–300 字）**：`幫我把這件事整理並寫入今天日誌`（保留實名與完整脈絡，自動歸類寫入 `Daily/YYYY-MM-DD.md` 對應區塊）
  - **模式 C｜長文、公開信或專欄（800 字以上）**：`幫我用我的風格寫一篇 1000 字專欄：[主題與素材]`
  - **模式 D｜定稿差距回寫（風格演化飛輪）**：發文前若你親手改過稿子，把定稿貼回來並說 `這是定稿，幫我回寫風格憲法` — Agent 會逐字比對差異、提煉 1–2 條新規則並自動升級你的《我的寫作風格憲法》版本！
- **內建 4 份起始範本（[`skills/write-in-my-voice/assets/`](./skills/write-in-my-voice/assets/)）**：
  - [`我的寫作風格憲法-範本.md`](./skills/write-in-my-voice/assets/%E6%88%91%E7%9A%84%E5%AF%AB%E4%BD%9C%E9%A2%A8%E6%A0%BC%E6%86%B2%E6%B3%95-%E7%AF%84%E6%9C%AC.md)
  - [`我的決策原則-範本.md`](./skills/write-in-my-voice/assets/%E6%88%91%E7%9A%84%E6%B1%BA%E7%AD%96%E5%8E%9F%E5%89%87-%E7%AF%84%E6%9C%AC.md)
  - [`我的簡歷-範本.md`](./skills/write-in-my-voice/assets/%E6%88%91%E7%9A%84%E7%B0%A1%E6%AD%B7-%E7%AF%84%E6%9C%AC.md)
  - [`我的個性-範本.md`](./skills/write-in-my-voice/assets/%E6%88%91%E7%9A%84%E5%80%8B%E6%80%A7-%E7%AF%84%E6%9C%AC.md)

### 7. `obsidian-thinking-diagrams` — 四大視覺思考 Excalidraw 繪圖引擎（v1.0）

將筆記、大綱或複雜議題，透過**四顆純 Python 3 標準庫（零外部相依）繪圖引擎**直接生成可在 Obsidian Excalidraw 編輯、零重疊且通過 `--strict` 幾何／語意驗證的專業視覺思考圖表（同步支援 Obsidian `.excalidraw.md`、Standard `.excalidraw` 與 Animated `.animate.excalidraw` 三種輸出模式）：

- **四大內建繪圖引擎與方法論規準**：
  - **心智圖（`mindmap_engine.py`）**：嚴守心智圖法十大規準（≤9 字精煉關鍵字、MECE、1 點鐘順時鐘展開、六頂思考帽主支同色、底線式節點、9 點 Smoothstep 零過衝曲線、分級字號 `24/20/16/14px`、重點向量圖示、跨階層虛線關連線與摘要括號膠囊框）。
  - **概念圖（`conceptmap_engine.py`）**：依循諾瓦克（Joseph D. Novak）概念圖規準（頂部焦點問題、由上而下真圖階層允許多父節點、Barycenter 防交叉排序、**每條箭頭必填連接詞構成完整命題**與虛線交叉連結）。
  - **流程圖／泳道圖（`flowchart_engine.py`）**：完整實作 ANSI／ISO 5807:1985 九大標準幾何符號（起止膠囊、處理、決策菱形、I/O 平行四邊形、已定義子流程、資料庫、檔案、人工操作、初始化）、決策雙分支檢核、跨部門垂直泳道與外側回溯通道（零穿框）。
  - **系統思考圖／因果迴路圖（`systems_map_engine.py`）**：中性可升降名詞變數、四種節點樣式（變數／存量方框／平衡目標／綠色對策）、單向平滑曲線箭頭與 `+`/`−` 極性徽章、`//` 時間延遲、**自動驗算 `R`/`B` 負號奇偶**、自動迴路排版與底部系統敘事／基模／槓桿卡片。
- **觸發指令範例**：
  - `幫我把 @某篇讀書筆記.md 畫成心智圖`
  - `繪製概念圖：概念圖如何促進有意義的學習？`
  - `把這份 SOP 畫成跨部門泳道流程圖`
  - `幫我用系統思考圖（因果迴路圖）剖析這個反覆發生的問題`
- **可攜式內建規準與自訂覆寫**：四份繪圖規準（[`mindmap-rules.md`](./skills/obsidian-thinking-diagrams/references/mindmap-rules.md)、[`conceptmap-rules.md`](./skills/obsidian-thinking-diagrams/references/conceptmap-rules.md)、[`flowchart-rules.md`](./skills/obsidian-thinking-diagrams/references/flowchart-rules.md)、[`systems-map-rules.md`](./skills/obsidian-thinking-diagrams/references/systems-map-rules.md)）已內建於 `references/` 開箱即用；若 Vault 內 `.agents/rules/` 有自訂規準檔則優先讀取覆寫。
- **搭配建議**：請於 Obsidian 安裝社群外掛 **Excalidraw** 以直接檢視與編輯產出的 `.excalidraw.md` 畫布。

### 8. `obsidian-automations` — 排程自動服務總控（v1.0）

以 Vault 根目錄的 `automations.md` 作為單一設定來源（每筆服務只需維護 **服務名稱、啟用時間、執行動作**），讓你在對話中一句話即可統一管理所有定時任務，並自由選擇套用至 **本機端 Antigravity Automations** 或 **遠端 Linux 伺服器（crontab）**：

- **首次自動建置**：對 Agent 說 `初始化自動服務`，即會從內建範本 [`skills/obsidian-automations/assets/automations-template.md`](./skills/obsidian-automations/assets/automations-template.md) 建立 `automations.md`（絕不覆蓋既有檔案），並引導填入時區與執行環境。
- **觸發指令範例**：
  - `啟用自動服務` / `start 自動服務`（未指定環境時會主動詢問要套用至本機 Antigravity 或遠端 Linux）
  - `查看遠端自動服務狀態`（逐筆比對遠端 `crontab`、腳本檔案與 `automations.md` 差異）
  - `修改 每日復盤 自動服務，時間改為每日 21:30`
  - `停用 深夜語音補跑 自動服務` / `stop 自動服務`
  - `重啟自動服務` / `restart 自動服務`
- **雙環境安全機制**：
  - **本機 Antigravity**（[`references/local-antigravity.md`](./skills/obsidian-automations/references/local-antigravity.md)）：維護 `~/.gemini/config/sidecars/<id>/sidecar.json`、保留既有 `agent_permissions`，不修改 `user_config.json`，並引導至 Automations Dashboard 開關或 **Run Now** 驗證。
  - **遠端 Linux**（[`references/remote-linux.md`](./skills/obsidian-automations/references/remote-linux.md)）：修改 `crontab` 前強制備份至 `~/crontab.bak.*`、以受控標記區塊納管排程避免誤刪其他工作、預設保護既有遠端 Prompt 與客製腳本不覆蓋，並使用非互動 SSH 防止金鑰密碼卡住。
  - **跨端防重複提醒**：在其中一端啟用服務時主動提醒是否停用另一端同名排程，避免 Vault 同步衝突。

---

## 客製化與建議 Vault 結構 (Customization)

本倉庫中的部分 Skill 預設遵循 **PARA + 統一小寫英文屬性** 的 Obsidian 慣例（亦可透過環境變數 `OBSIDIAN_VAULT` 或修改對應 `SKILL.md` 彈性調整）：

```text
YourVault/
├── agent.md                          # LLM-Wiki 運作規則與目錄權限規格
├── automations.md                    # 選用：自動化排程總控表（obsidian-automations 使用）
├── 00inbox/                          # 收件匣（obsidian-daily-review / obsidian-import-card 使用）
│   ├── cards/                        # 手機名片拍照收件匣
│   └── _archive/                     # 自動封存區
├── 01專案/
│   └── DailySummaries/               # obsidian-daily-review 輸出位置
├── 02領域/
│   ├── AboutMe/                      # 選用：個人脈絡與風格基準（三技能共用）
│   │   ├── Context/                  # 個人簡介、專名詞表（我的簡歷.md、我的個性.md）
│   │   └── Judgment/                 # 我的寫作風格憲法.md、我的決策原則.md
│   └── 人脈名片/                      # obsidian-import-card 輸出位置
├── 03資料/
│   ├── raw/                          # 原始素材（LLM-Wiki 唯讀輸入區）
│   └── Clippings/                    # 網頁剪藏（LLM-Wiki 唯讀輸入區）
├── 04檔案/                           # 封存專案與歷史資料
├── wiki/
│   ├── index.md                      # LLM-Wiki 全域知識地圖（MOC）
│   ├── log.md                        # LLM-Wiki 變更日誌
│   ├── 概念/                          # 概念條目
│   └── 綜合/                          # 跨主題綜合條目
├── Daily/                            # 每日筆記（write-in-my-voice 模式 B 寫入目標）
├── Excalidraw/                       # 視覺思考圖表輸出位置（obsidian-thinking-diagrams）
├── Notes/                            # 原子筆記與復盤日誌輸出位置
├── Templates/                        # 自訂筆記範本與 Bases 視圖
└── Attachment/cards/                 # 名片圖片歸檔位置
```

---

## 初學者開箱範本包 (Starter Templates & Bases)

為了讓剛接觸 Obsidian 的使用者不必從零摸索 YAML 屬性、範本結構與 Bases 資料庫語法，本倉庫在 [`templates/`](./templates/) 目錄中精選了 **22 份常用 Markdown 筆記範本**與 **11 份開箱即用的 Obsidian Bases 視圖**。

> **快速套用方式**：將本倉庫的 [`templates/`](./templates/) 內容完整複製到你 Vault 中的 `Templates/` 資料夾（保留 `Input/` 與 `Bases/` 子資料夾），並在 Obsidian 的「核心外掛 → 模板」將範本資料夾設為 `Templates` 即可開箱使用。

### 1. 日常記錄與自我覺察
| 範本檔案 | 用途說明 |
| :--- | :--- |
| [`Daily Note Template.md`](./templates/Daily%20Note%20Template.md) | **每日筆記範本**：包含天氣／農曆等 DayInfo、晨間八宮格日記、**Habit Tracker 21** 習慣追蹤區塊，以及自動關聯當日筆記的 `![[Daily.base]]`。 |
| [`Daily-morning-writing.md`](./templates/Daily-morning-writing.md) | **晨間三問**：透過「感謝、讓今天更好、正向自我肯定」三個提問開啟一天。 |
| [`Daily-night-writing.md`](./templates/Daily-night-writing.md) | **晚間三問**：睡前紀錄今日好事、可改善之處與幸福時刻。 |
| [`Awareness_覺知筆記.md`](./templates/Awareness_%E8%A6%BA%E7%9F%A5%E7%AD%86%E8%A8%98.md) | **一日覺知筆記**：整理一日記要、今日收穫的禮物與寫給自己的信。 |
| [`Reflection_反思筆記.md`](./templates/Reflection_%E5%8F%8D%E6%80%9D%E7%AD%86%E8%A8%98.md) | **結構化深度反思**：引導拆解「發生過的事 → 瞬間思考與行動 → 重新賦予意義與新行動」。 |

### 2. 知識管理、專案與創作
| 範本檔案 | 用途說明 |
| :--- | :--- |
| [`NoteTemplate.md`](./templates/NoteTemplate.md) | **通用原子筆記**：標準小寫 YAML 屬性與 `🌱` 狀態起手式，適合各種日常概念筆記。 |
| [`Zettelkasten.md`](./templates/Zettelkasten.md) | **卡片盒筆記**：內含 `🌱 → 🌞 → 🌲` 知識成熟度、觀點／案例／總結／擴展連結與參考來源區塊。 |
| [`spark.md`](./templates/spark.md) | **靈光一閃隨手記**：極簡屬性與 `inbox/spark` 標籤，適合丟入 `00inbox/` 搭配 `obsidian-daily-review` 彙整。 |
| [`Project Template.md`](./templates/Project%20Template.md) | **專案管理範本**：追蹤專案類型、組織、起迄年份、狀態與相關網址。 |
| [`Meeting Template.md`](./templates/Meeting%20Template.md) | **會議紀錄範本**：記錄與會人員、地點、組織與討論主題，方便透過反向連結串起人脈與專案。 |
| [`Clipping Template.md`](./templates/Clipping%20Template.md) | **網頁剪藏範本**：搭配 Obsidian Web Clipper 與 `03資料/Clippings/`，作為 LLM-Wiki 的標準輸入素材。 |
| [`Quote Template.md`](./templates/Quote%20Template.md) | **金句摘錄範本**：收藏觸動人心的名言佳句，記錄出處、來源與主題。 |
| [`Post Template.md`](./templates/Post%20Template.md) | **文章寫作範本**：規劃部落格或電子報草稿，適合搭配 **Digital Garden** 公開發佈。 |

### 3. 多元學習輸入（`templates/Input/`）
依不同知識來源預設好 `source_type` 圖示分類（`📥/▶️`、`📥/🎬`、`📥/✨`、`📥/📚`、`📥/📔`），方便日後篩選與統計學習來源：
- [`Input/Note01-YouTube.md`](./templates/Input/Note01-YouTube.md) — YouTube 影片筆記
- [`Input/Note02-網路課程.md`](./templates/Input/Note02-%E7%B6%B2%E8%B7%AF%E8%AA%B2%E7%A8%8B.md) — 線上課程筆記
- [`Input/Note03-AI筆記.md`](./templates/Input/Note03-AI%E7%AD%86%E8%A8%98.md) — AI 對話與研究摘要筆記
- [`Input/Note04-書籍閱讀.md`](./templates/Input/Note04-%E6%9B%B8%E7%B1%8D%E9%96%B1%E8%AE%80.md) — 實體書／電子書閱讀筆記
- [`Input/Note05-研究論文.md`](./templates/Input/Note05-%E7%A0%94%E7%A9%B6%E8%AB%96%E6%96%87.md) — 論文與深度閱讀筆記

### 4. 生活與興趣紀錄
- [`Movie Template.md`](./templates/Movie%20Template.md) — 電影觀後紀錄（導演、演員、評分、觀影日期）
- [`Podcast Episode Template.md`](./templates/Podcast%20Episode%20Template.md) — Podcast 單集筆記（節目、來賓、連結與心得）
- [`Recipe Template.md`](./templates/Recipe%20Template.md) — 食譜筆記（Ingredients / Directions / Notes）
- [`Restaurant Template.md`](./templates/Restaurant%20Template.md) — 餐廳口袋名單（含地點、座標 `coordinates` 與評分，可搭配 **Maps** 外掛）

### 5. 開箱即用 Obsidian Bases 資料庫視圖（`templates/Bases/`）
啟用 Obsidian 核心外掛 **Bases** 後，可直接開啟或以 `![[xxx.base]]` 嵌入任何筆記作為動態總覽儀表板：
- [`Daily.base`](./templates/Bases/Daily.base) — 每日筆記關聯清單（自動抓取當日建立或連結的筆記，已內建於 `Daily Note Template.md`）
- [`Notes.base`](./templates/Bases/Notes.base) — 所有筆記與常青筆記（`status == "🌲"`）篩選視圖
- [`Wiki.base`](./templates/Bases/Wiki.base) — **LLM-Wiki** 條目總覽（依更新時間排序，附常青條目視圖）
- [`Projects.base`](./templates/Bases/Projects.base) — 專案清單總覽
- [`Clippings.base`](./templates/Bases/Clippings.base) — 網頁剪藏清單與依作者檢視
- [`Zettelkasten.base`](./templates/Bases/Zettelkasten.base) — 卡片盒筆記總覽
- [`Journal.base`](./templates/Bases/Journal.base) — 日記與晨晚間書寫總覽
- [`People.base`](./templates/Bases/People.base) — 人物清單（內含自動計算年齡的 Bases Formula 範例）
- [`Backlinks.base`](./templates/Bases/Backlinks.base) — 通用反向連結表格視圖（適合嵌入 MOC 主題索引頁）
- [`Map.base`](./templates/Bases/Map.base) — 地點與餐廳地圖視圖（示範搭配 **Maps** 外掛與座標屬性）
- [`Everything.base`](./templates/Bases/Everything.base) — 全庫檔案列表與圖片 Cards 卡片檢視範例

---

## 推薦搭配的 Obsidian 外掛程式 (Recommended Obsidian Plugins)

為了讓本倉庫的 Skills 與 LLM-Wiki 第二大腦發揮最大效益，建議在 Obsidian 中安裝以下社群外掛（Community Plugins）：

| # | 外掛名稱 | 推薦用途與說明 |
| :---: | :--- | :--- |
| 01 | **Calendar** | 在側邊欄提供月曆檢視，點擊日期即可快速建立或跳轉至對應的每日筆記（`Daily/`），方便搭配復盤工作流。 |
| 02 | **Templater** | 進階範本引擎，支援動態日期、變數與腳本語法，大幅強化 `Templates/` 的自動化建檔能力。 |
| 03 | **Dataview** | 將筆記中的 YAML 屬性（Frontmatter）與待辦任務轉為動態表格與清單，打造個人知識庫儀表板。 |
| 04 | **Terminal** | 直接在 Obsidian 視窗內開啟終端機，不需切換視窗即可執行 `npx skills`、AI CLI 或自動化腳本。 |
| 05 | **Minimal Theme Settings** | 搭配 **Minimal** 主題進行版面寬度、卡片視圖（Cards）與配色細節微調，提升長文閱讀與管理體驗。 |
| 06 | **Maps** | 結合筆記中的地點與座標屬性，在地圖上視覺化呈現行程、景點與拜訪紀錄（適合搭配 `Trip`、`Attraction`、`Place` 範本）。 |
| 07 | **Habit Tracker 21** | 21 天習慣追蹤外掛，輕鬆在每日筆記或總覽頁中視覺化記錄日常習慣養成進度。 |
| 08 | **Digital Garden** | 一鍵將指定的 Obsidian 筆記發佈為個人數位花園網站，方便公開分享 `wiki/` 累積的知識結晶。 |

> **延伸推薦（選用）**：
> - **Obsidian Web Clipper**（瀏覽器擴充功能）：官方網頁剪藏工具，可直接將網頁文章轉存為乾淨的 Markdown 至 `03資料/Clippings/`，作為 LLM-Wiki 的主要輸入來源。
> - **Excalidraw**：在 Obsidian 內檢視與編輯手繪風格圖表，搭配本倉庫內建的 `obsidian-thinking-diagrams`（心智圖、概念圖、流程圖、系統思考圖）效果最佳。
> - **Periodic Notes**：擴充原生每日筆記功能，支援週誌（Weekly）與月誌（Monthly），與 `obsidian-review` 的日／週／月閉環復盤無縫銜接。
> - **QuickAdd**：設定快捷鍵快速捕捉靈感寫入 `00inbox/`，大幅降低日常收集阻力。

---

## 推薦搭配的其他 Skills (Recommended Companion Skills)

除了本倉庫收錄的 8 個 Skills 外，推薦一併安裝以下生態系 Skills，補齊 CLI 操作、網頁擷取、Bases 視圖與更多通用視覺化／白板創作能力：

| # | Skill 名稱 | 功能與搭配情境 |
| :---: | :--- | :--- |
| 01 | **`obsidian-agent-client`** | 在 Obsidian 內透過 Agent Client 串接與協作 AI Agent，打造無縫的知識庫對話體驗。 |
| 02 | **`obsidian-cli`** | 透過 Obsidian CLI 讀取、建立、搜尋與管理筆記、任務與屬性，讓 Agent 更穩定地操作 Vault。 |
| 03 | **`defuddle`** | 從 HTML 網頁精準萃取乾淨的 Markdown 正文，適合整理網頁剪藏素材至 `03資料/Clippings/`。 |
| 04 | **`obsidian-bases`** | 建立與編輯 Obsidian Bases（`.base`）資料庫視圖、篩選器、公式與摘要（呼應 `Cards.base`、`Review.base`）。 |
| 05 | **`obsidian-markdown`** | 精準撰寫與維護 Obsidian Flavored Markdown（雙向連結、嵌入、Callouts、Properties 等語法）。 |
| 06 | **`excalidraw-diagram`** | 繪製通用自由布局、架構圖、時間軸與對比圖，與本倉庫專精四大思考圖表的 `obsidian-thinking-diagrams` 互補。 |
| 07 | **`mermaid-visualizer`** | 將複雜流程、系統架構與心智圖轉化為語法正確的專業 Mermaid 圖表，直接嵌入筆記中。 |
| 08 | **`obsidian-canvas-creator`** | 依文字內容自動生成 Obsidian Canvas 白板（支援心智圖與自由佈局），快速完成空間化整理。 |

> **延伸推薦（選用）**：
> - **`json-canvas`**：進階建立與編輯標準 JSON Canvas（`.canvas`）節點、群組與連線。
> - **`markitdown`**：將 PDF、Word、Excel、PowerPoint 等格式轉換為 Markdown，與 `vault-file-importer` 相輔相成。
> - **`wiki-manager`**：專為 LLM-Wiki 知識庫打造的維運 Skill，支援來源注入（Ingest）、知識編譯（Compile）與品質巡檢（Lint / Audit）。
> - **快速安裝提示**：可直接在 Agent 對話框中請 `find-skills` 協助搜尋安裝，或於終端機執行 `npx skills find <skill-name>` 查詢。

---

## 既有使用者升級與版本更新指南 (Upgrading)

如果你之前已經安裝過本專案，當倉庫有**既有 Skill 更新**或**新增 Skill**（例如本次新增 `obsidian-automations`，以及先前新增 `obsidian-thinking-diagrams`、`write-in-my-voice` 並升級 `obsidian-daily-review` v1.6、`obsidian-review` v3.2）時，請依以下 4 步驟安全更新，**確保你的筆記、範本與 OAuth 憑證完整保留**：

> [!TIP]
> **更新不會動到你的筆記資料**：Skills 安裝在 `.agents/skills/`（或全域 `~/.agents/skills/`），與你的 Obsidian 筆記（`00inbox/`、`01專案/`、`02領域/`、`wiki/`、`Daily/`、`Notes/`、`Templates/` 等）完全分離。唯一需要留意的只有放在 `obsidian-review/scripts/` 內的 Google OAuth 憑證。

### 1. 更新前安全備份（約 30 秒）
- **備份 Vault**：先執行一次 Git commit 或確認 Obsidian Sync／雲端硬碟已完成同步。
- **備份 Google OAuth 憑證（僅限有啟用 `obsidian-review` Google 整合者）**：
  將 `<skill_dir>/scripts/credentials.json` 與 `token.json` 先備份到安全位置（建議直接長期移至 Vault 外，例如 `~/.config/obsidian-review/`，並透過環境變數指向，日後升級永遠不會被覆蓋）：
  ```bash
  export GOOGLE_CREDENTIALS_PATH="$HOME/.config/obsidian-review/credentials.json"
  export GOOGLE_TOKEN_PATH="$HOME/.config/obsidian-review/token.json"
  ```

### 2. 更新既有 Skills 並補裝新增 Skills
擇一方式執行即可：

- **方式 A｜請 Agent 協助更新（最簡單）**：
  在你的 Vault 工作區中對 Agent 輸入：
  ```text
  幫我將 gavintux/zenlife-obsidian 的所有 Obsidian skills 更新到最新版，並補裝新增的 obsidian-automations（更新前請先保留 obsidian-review/scripts 裡的 credentials.json 與 token.json）。
  ```
- **方式 B｜終端機 `npx skills` 指令**：
  ```bash
  # 更新所有已安裝的 Skills 至最新版本
  npx skills update

  # 補裝本倉庫「新加入」的 Skill（例如 obsidian-automations），或互動式重新勾選全部 Skills
  npx skills add gavintux/zenlife-obsidian
  ```
  > 注意：`npx skills update` 只會更新「原本已安裝」的 Skills；若倉庫新增了全新 Skill（如 `obsidian-automations`），或你先前是由舊倉庫名稱 `gavintux/skills` 安裝，建議執行一次 `npx skills add gavintux/zenlife-obsidian` 補裝並同步新來源。

### 3. 增量補齊新結構與範本（絕不覆蓋舊資料）
- **補建 `AboutMe` 個人基準檔**：
  對 Agent 輸入 `幫我初始化個人寫作基準` — `write-in-my-voice` 只會建立缺少的目錄與檔案，**已存在的個人筆記完全保留不覆蓋**。
- **增量補齊新範本／Bases（選用）**：
  若想加入新版 [`templates/`](./templates/) 內新增的範本或 `.base` 檔，又不想覆蓋你已修改過的舊範本，於終端機使用 `-n`（no-clobber，略過同名既有檔）：
  ```bash
  cp -rn /path/to/zenlife-obsidian/templates/. "/path/to/YourVault/Templates/"
  ```
- **自訂 `SKILL.md` 提醒**：如果你先前手動修改過 `.agents/skills/*/SKILL.md` 裡的客製路徑，建議改將客製化規則寫進 Vault 的 `agent.md`、`02領域/AboutMe/` 或環境變數（如 `OBSIDIAN_VAULT`、`OBSIDIAN_REVIEW_CONTEXT_FILES`），這樣未來每次升級 Skill 都不需重複改檔。

### 4. 升級後快速確認
- 若有備份 Google OAuth 憑證，放回原位（或確認環境變數）並測試連線：
  ```bash
  <skill_dir>/scripts/.venv/bin/python <skill_dir>/scripts/fetch_google_data.py --non-interactive
  ```
- 對 Agent 試跑一句不影響資料的指令，確認新版已生效：
  - `幫我用我的風格潤飾這句話：今天把知識庫系統更新完成，流程順了很多。`
  - 或在終端機乾跑檢查：`python3 .agents/skills/obsidian-daily-review/scripts/process_inbox.py --vault "." --dry-run`

---

## 倉庫結構 (Repository Layout)

```text
├── skills/
│   ├── obsidian-automations/        # 排程自動服務總控（automations.md，支援本機 Antigravity 與遠端 Linux）
│   ├── obsidian-daily-review/       # 每日收件匣靈感彙整
│   ├── obsidian-import-card/        # 名片照片辨識與人脈管理
│   ├── obsidian-review/             # 日／週／月週期閉環復盤
│   ├── obsidian-thinking-diagrams/  # 四大視覺思考 Excalidraw 繪圖引擎（心智圖／概念圖／流程圖／系統思考圖）
│   ├── obsidian-wikilink-expander/  # 雙向連結詞條與空白筆記擴充
│   ├── vault-file-importer/         # 多格式外部檔案轉檔匯入
│   └── write-in-my-voice/           # 個人風格寫作、差距審計與定稿回寫演化
├── shortcuts/                       # 選用 Apple 捷徑（語音聽寫收集靈感至 00inbox/）
└── templates/                       # 初學者開箱範本包（可直接複製至 Vault 的 Templates/）
    ├── Input/                       # 多元學習輸入範本（YouTube、課程、AI、書籍、論文）
    └── Bases/                       # 11 份開箱即用的 Obsidian Bases 資料庫視圖
```

---

## 授權條款 (License)

本專案採用 [MIT License](./LICENSE) 釋出，歡迎自由使用、改作與分享。

---

## 📮 聯絡與贊助 (Support)

如果您喜歡這組 Obsidian Skills，歡迎透過以下方式聯繫作者或給予支持：

* **作者**: Linkc
* **個人網站**: [Linkc Portal](https://gavintux.github.io/yi/)
* **Blog**: [Linkc's Blog](https://2blog.ilc.edu.tw/linkc/)

<a href="https://www.buymeacoffee.com/gavintux" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>

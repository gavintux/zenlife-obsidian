---
name: obsidian-daily-review
description: Scan an Obsidian vault inbox folder to synthesize daily fleeting notes and voice transcripts into a structured Markdown summary with proper-noun calibration, semantic synthesis, SOP candidate tagging, 1-3 high-leverage next actions, incremental same-day appending, and safe archiving. 掃描 Obsidian Vault 暫存收件匣（Inbox），自動彙整指定日期（或當日）的碎片靈感與語音隨記，進行專名校準、語意分析、SOP 候選標註與關聯提煉，產出結構化靈感彙整並安全歸檔，支援同日多次增量追加與歷史日期補彙整。當使用者輸入「彙整今日」「整理今日靈感」「整理收件匣」「daily review」時啟用。
version: 1.6.0
triggers:
  - 彙整今日
  - 整理今日靈感
  - daily review
  - 整理收件匣
  - 彙整 [YYYY-MM-DD]
  - 整理 [昨天/前天/指定日期]
---

# 每日靈感彙整 Skill (Obsidian Daily Review)

當使用者輸入觸發語句或由 `obsidian-review` Skill／排程喚醒時，依序執行下列標準作業流程（SOP）。

## 環境與預設路徑 (Environment & Defaults)

- **Vault 根目錄 (`<vault_root>`)**：動態偵測當前工作目錄，或依使用者指定／環境變數 `OBSIDIAN_VAULT` 為準。
- **收件匣目錄**：預設 `00inbox/`（若目標 Vault 使用 `Inbox/` 或其他收件匣資料夾，自動配合目標 Vault 結構）。
- **彙整輸出目錄**：預設 `01專案/DailySummaries/`（非 PARA 結構時可改存 `DailySummaries/` 或 `Notes/`）。
- **選用個人脈絡與風格檔**：若 Vault 內存在個人背景／專名詞表（例如 `02領域/AboutMe/Context/`、`Glossary.md`）、個人寫作風格憲法（例如 `02領域/AboutMe/Judgment/我的寫作風格憲法.md`）或屬性與標籤規範檔（例如 `Style Guide.md`），自動讀取作為專名校準與白話語氣依據；若無則直接參照 Vault 既有筆記與下方預設白話規範。

## 執行流程 (Workflow)

### 步驟 0：解析目標日期 (Date Resolution)
1. **判斷目標日期 (`target_date`)**：
   - 若使用者明確提供日期（如 `彙整 2026-11-20`、`整理昨天`），將其解析為標準格式 `YYYY-MM-DD` 作為 `target_date`。
   - 若未提供日期或指令為「彙整今日」，`target_date` 預設為系統當前日期。
2. 設定後續所有流程（篩選、檔名、歸檔路徑）皆以 `target_date` 為基準。

### 步驟 1：掃描與前置檢查 (Scan & Verify)
1. 掃描 Obsidian Vault 收件匣根目錄：`00inbox/`（不含 `_archive/` 與子專案資料夾如 `cards/`）。
2. **篩選條件**：
   - 檔案類型：`.md` 檔案。
   - 時間範圍：檔名日期、建立日期或最後修改日期符合 `target_date`。
3. **空值防呆處理**：
   - 若收件匣無符合 `target_date` 的筆記，直接回報：「`{target_date}` 暫存收件匣內無符合條件的靈感筆記」，並立即終止流程，不進行後續寫入或移動操作。

### 步驟 2：專名校準、語意分析與關聯提煉 (Calibration & Semantic Synthesis)
對讀取到的筆記（特別是語音轉寫筆記）進行精準整理前，若 Vault 內存在 `02領域/AboutMe/Judgment/我的寫作風格憲法.md`，先讀取並套用「對內個人日誌模式」與去 AI 味規範：
1. **專有名詞與人名校準（防語音誤識）**：
   - 優先參照 Vault 內既有的個人背景／專名詞表與現有筆記檔名，校準常見人名、專案名與單位名稱。
   - 若遇陌生人名或專名有語音同音疑義，保留原讀音並加註 `[待核對]`，全篇維持單一寫法，避免同一名詞在同檔出現多個異體字。
2. **類型分類**：將靈感分類為【專案/任務】、【知識/概念】、【創意/洞見】或【生活雜記】。
3. **跨筆記脈絡連結**：找出不同筆記間的潛在重疊點、共同關鍵字或衝突處，並連結至 Vault 既有核心概念（實體優先用 `[[雙向連結]]`，不濫建標籤）。
4. **SOP／原則沉澱標註**：判斷哪些洞察具備「可重複使用」價值（標準化／替代／刪除），標記為 `SOP 候選` 並建議對應既有筆記，方便晚間 `obsidian-review` 承接。
5. **高槓桿下一步（Next Actions）**：嚴格聚焦產出 **1～3 項** 最高槓桿、動詞開頭、可立即執行的行動（避免製造冗長待辦清單與晚間復盤重工）。
6. **白話風格對齊（去顧問黑話與過長段落）**：
   - `## 🧠 深度洞察與關聯矩陣` 的每條核心主題嚴格控制在 **2～4 句白話短段**，先講重點、句號斷句，避免單段超過 150 字的顧問報告長句。
   - 遵守去 AI 味禁語規範：禁用「賦能、抓手、閉環、蒸餾、微學習節奏、定錨」等管理學／AI 黑話，並避免連續使用「不是……而是…… / 不僅……更……」排比。
   - 保留完整實名、專名校準與 `[待核對]` 機制不變（本檔為對內個人知識庫，不須去識別化）。

### 步驟 3：生成或增量更新結構化筆記 (Generate or Append Synthesis Note)
- **存放路徑**：`01專案/DailySummaries/`（或目標 Vault 指定目錄）
- **目標檔名**：`{target_date}_Daily_Synthesis.md`
- **同日重複執行與多次追加處理（Idempotency & Incremental Merge）**：
  - **情境 A：該日尚無彙整檔案**
    直接建立 `{target_date}_Daily_Synthesis.md`，使用下方「完整內容範本」寫入第一批（Batch #1）內容。
  - **情境 B：該日已存在 `{target_date}_Daily_Synthesis.md`（第二次及以後執行）**
    1. **嚴禁直接覆蓋**既有檔案，採「增量追加（Append）」方式更新。
    2. 更新 YAML Frontmatter：
       - `processed_notes_count`：累加本次處理筆數。
       - `run_count`：執行次數 +1。
       - `updated`：更新為當前日期（`YYYY-MM-DD`）。
    3. 在文件末尾追加 `## 🔄 第 N 批補充彙整（HH:mm）` 區塊（N 為累計批次），僅放入本次新增筆記的摘要、補充洞察與行動。

* **完整內容範本（首次建立時使用）**：
```markdown
---
categories:
  - "[[Journal]]"
type:
  - "[[Daily Summaries]]"
created: {target_date}
updated: YYYY-MM-DD
description: "{一句話提煉今日靈感主軸}"
tags:
  - review/daily
  - inbox/processed
processed_notes_count: {處理筆記數量}
run_count: 1
---

# 📅 {target_date} 每日靈感彙整

## 💡 原始筆記摘要（第 1 批 · HH:mm）
| 原筆記檔名 | 分類 | 核心摘要（50字內） | 關鍵標籤 |
| :--- | :--- | :--- | :--- |
| [[原筆記名稱]] | 專案 / 概念 / 洞見 / 雜記 | 簡要提煉（已校準專名） | #標準標籤 |

## 🧠 深度洞察與關聯矩陣
- **核心主題提煉**：{整合後的 1~2 個主要議題；每條限 2~4 句白話短段、先講重點、去顧問黑話}
- **關聯網絡延伸**：{連結至 Vault 既有 `[[筆記]]` 或知識概念}
- **SOP／原則沉澱候選**：{值得標準化或寫入既有規則檔的洞見；若無則填「無」}

## 🚀 高槓桿建議行動（限 1~3 項）
- [ ] **[優先級 - 高]** {具體行動 1}
- [ ] **[優先級 - 中]** {具體行動 2}

---
> *本摘要由 Daily Review Agent 自動提煉完成。*
```

* **追加區塊範本（第 2 次及以後執行時追加於文末）**：
```markdown
## 🔄 第 {N} 批補充彙整（HH:mm）

### 💡 新增筆記摘要
| 原筆記檔名 | 分類 | 核心摘要（50字內） | 關鍵標籤 |
| :--- | :--- | :--- | :--- |
| [[原筆記名稱]] | 專案 / 概念 / 洞見 / 雜記 | 簡要提煉（已校準專名） | #標準標籤 |

### 🧠 新增洞察與補充行動
- **補充脈絡**：{本次靈感與既有知識或先前批次的關聯}
- **SOP／原則沉澱候選**：{若有則標註，否則省略}
- [ ] **[優先級 - 高]** {新增高槓桿行動}
```

### 步驟 4：安全歸檔與清理 (Safe Archive / Cleanup)
1. **驗證產出**：確認 `{target_date}_Daily_Synthesis.md` 寫入成功且大小非 0。
2. **清理與封存**：
   - **預設模式**：將處理完畢的原始筆記移至歸檔資料夾 `00inbox/_archive/{target_date 的 YYYY-MM}/`。
   - **重名保護**：若歸檔資料夾已有同名筆記，自動更名為 `原檔名_{HHmm}.md`，避免歷史記錄被覆蓋。
   - **刪除模式（可選）**：若使用者明確指定「刪除原始筆記」，則將檔案移至 `.trash/`。
3. **完成回報**：提供總結（「已完成 `{target_date}` 的靈感彙整，本次處理 N 篇，累計 M 篇，來源筆記已移至封存資料夾」）。

## 搭配 Apple 捷徑（語音聽寫 + Gemini 校對快速收集靈感）

本倉庫另於頂層 [`shortcuts/靈感.shortcut`](https://github.com/gavintux/zenlife-obsidian/blob/main/shortcuts/%E9%9D%88%E6%84%9F.shortcut) 提供已去敏的選用 Apple 捷徑範本（為保持 Skill 套件本身維持純文字可審計，未將二進位 `.shortcut` 打包於本技能目錄內；該捷徑已移除原始 API Key 與個人裝置路徑，並內建匯入設定引導），讓你在 iPhone、iPad 或 Mac 上透過語音聽寫、交由 Gemini 2.5 Flash 自動校對錯字與標點後，一鍵存為 Markdown 筆記至收件匣（`00inbox/`）：

1. 至倉庫頂層下載 [`shortcuts/靈感.shortcut`](https://github.com/gavintux/zenlife-obsidian/blob/main/shortcuts/%E9%9D%88%E6%84%9F.shortcut)，在 iPhone／iPad／Mac 上點擊開啟並檢視步驟後加入「捷徑（Shortcuts）」App。
2. 匯入時系統會自動引導設定兩項參數：
   - **Gemini API Key**：將網址末尾的 `YOUR_GEMINI_API_KEY` 替換為你自己的 [Google AI Studio](https://aistudio.google.com/apikey) Gemini API Key（若未填寫或離線，捷徑仍會自動退回儲存原始語音聽寫文字）。
   - **儲存資料夾**：選擇你的 Obsidian Vault 收件匣資料夾（預設 `00inbox/`）。
3. 日常隨時啟動「靈感」捷徑口述想法，待同步回 Vault 後對 Agent 說「彙整今日」或「整理今日靈感」即可自動完成整理與歸檔。

## 獨立 CLI 腳本（選用）

若想透過排程或命令列執行，可使用 `scripts/process_inbox.py`：

```bash
python3 <skill_dir>/scripts/process_inbox.py --vault "<vault_root>" --date YYYY-MM-DD --dry-run
```

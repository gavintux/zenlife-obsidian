---
name: obsidian-automations
description: Manage scheduled Obsidian Vault automations from a single Markdown source of truth (automations.md with Service Name, Schedule, and Action), supporting both local Antigravity Automations (sidecar.json) and remote Linux servers (SSH + crontab with backup and managed block markers), plus first-time automations.md auto-bootstrap and anti-duplicate guards. 依據 Obsidian Vault 根目錄的 automations.md（服務名稱、啟用時間、執行動作）統一管理排程自動服務，支援選擇套用至「本機端 Antigravity Automations」或「遠端 Linux 伺服器（crontab）」，內建首次自動建置範本、crontab 備份納管、不覆蓋既有遠端 Prompt 與跨端防重複執行提醒。當使用者說「初始化自動服務」「啟用自動服務」「修改自動服務」「停用自動服務」「重啟自動服務」「查看自動服務」「start 自動服務」「restart 自動服務」「stop 自動服務」「同步 automations.md」「切換自動服務環境」時啟用。
version: 1.0.0
triggers:
  - 初始化自動服務
  - 啟用自動服務
  - 修改自動服務
  - 停用自動服務
  - 重啟自動服務
  - 查看自動服務
  - start 自動服務
  - restart 自動服務
  - stop 自動服務
  - 同步 automations.md
---

# Obsidian Automations（自動化排程總控技能）

本技能以 Obsidian Vault 根目錄的 `automations.md` 作為**單一設定來源（Single Source of Truth）**，依據每筆服務的「**服務名稱**、**啟用時間**、**執行動作**」，將自動化排程同步並操作於使用者選擇的目標環境：
- **本機端 Antigravity Automations**（`~/.gemini/config/sidecars/<sidecar-id>/sidecar.json`）
- **遠端 Linux 伺服器**（SSH + `crontab` 與遠端執行腳本／Prompt 檔）

目標 Vault 動態偵測當前工作目錄（或依使用者指定／環境變數 `OBSIDIAN_VAULT` 為準），不在技能檔內寫死個人伺服器位址或本機路徑。

---

## 執行流程（Workflow）

### 步驟 0：首次使用自動建置（First-Time Auto-Bootstrap）

當使用者說「**初始化自動服務**」，或執行任何排程操作時偵測到 `<vault_root>/automations.md` 尚未建立時（**絕不覆蓋已存在的 `automations.md`**）：

1. 從本技能隨附範本 [`assets/automations-template.md`](./assets/automations-template.md) 建立 `<vault_root>/automations.md`，並將 YAML `created` 填入當天日期 `YYYY-MM-DD`。
2. 詢問使用者 3 個簡短設定並協助回填至 `automations.md`：
   - 偏好預設執行環境（本機端 Antigravity／遠端 Linux 伺服器）
   - 所在時區（IANA 名稱，例如 `Asia/Taipei`）
   - 若選遠端 Linux：SSH 目標（如 `user@your-server`）與遠端腳本路徑（若暫不使用遠端可先略過）
3. 確認初始服務清單後，即可繼續執行後續動作。

---

### 步驟 1：解析操作意圖、目標環境與服務範圍

從使用者輸入解析以下三個維度：

1. **操作動作（Action）**：
   - `啟用` / `start`：建立或啟用指定服務排程。
   - `修改` / `modify` / `update`：調整 `automations.md` 的時間、動作或狀態，並同步套用至目標環境。
   - `停用` / `stop` / `disable`：暫停指定或全部服務排程。
   - `重啟` / `restart`：重新讀取 `automations.md` 全量對齊目標環境設定、檢查排程存活與語法，並提供驗證／手動試跑選項。
   - `狀態` / `status` / `查看`：比對 `automations.md` 與本機／遠端實際啟用狀態。

2. **目標環境（Target）**：
   - 若使用者已在指令中明確指定「本機 / Antigravity」或「遠端 / Linux / 伺服器」，直接採用。
   - 若**未明確指定**，務必使用 `ask_question`（或文字提問）讓使用者選擇，不要自行猜測：
     - 選項 1：`本機端 Antigravity Automations`
     - 選項 2：`遠端 Linux 伺服器（依 automations.md 的 SSH 設定）`
     - 選項 3：`兩者都處理（例如一邊啟用、另一邊停用以防重複）`
     > 若 `automations.md` 已設定預設執行環境，將該項列為 `(Recommended)` 首位。

3. **服務範圍（Scope）**：
   - 若使用者指名特定服務（如「停用 每日復盤 自動服務」、「修改 導入wiki 時間」），僅操作該服務（支援依服務名稱或 ID 模糊比對）。
   - 若未指名特定服務：
     - `啟用 / start`、`重啟 / restart`、`狀態 / status`：預設以 `automations.md` 內所有「啟用」列為目標（`stop` 則先確認要停用「全部服務」或「特定服務」）。
     - `修改 / modify`：若未說明要改什麼，先詢問要修改哪一筆服務的「啟用時間」或「執行動作」，或確認使用者是否已手動改好 `automations.md` 只需同步部署。

---

### 步驟 2：讀取並驗證 `automations.md`

讀取 `<vault_root>/automations.md`：

1. **解析環境設定**：讀取預設環境、時區（預設 `Asia/Taipei` 或主機系統 IANA 時區）、本機 Vault 絕對路徑與 Sidecar 目錄、遠端 SSH 目標、共用執行腳本與 Prompt 目錄。
2. **解析每筆服務資料**：
   - 支援標準表格，也容錯接受使用者簡寫的 3 欄表格或條列，每筆**必備三項**：
     1. **服務名稱**
     2. **啟用時間**：支援 5 欄標準 cron（如 `0 16 * * *`）、自然語言（如 `每日 16:00`、`每週一 06:00`、`每月 1 日 06:06`）或兩者並列（`每日 16:00 (0 16 * * *)`）。若僅有自然語言，自動換算為 5 欄 cron 並在預覽階段確認。
     3. **執行動作**：任務指令、對應 Skill 名稱或客製腳本路徑。
   - **選填與自動推導規則**：
     - `狀態`：未填時預設為 `啟用`。
     - `ID`：優先查「服務對照表」；若為新增服務未在對照表中，自動產生簡短英文 `kebab-case` ID（如 `daily-backup`），並同步補入對照表。
     - `本機 Sidecar ID`：預設依 `automations.md` 的命名規則（如 `vault-<id>`）。
     - `遠端執行指令`：優先查對照表（保留既有客製腳本或特定檔名）；新服務預設依「環境設定」組合，例如 `$HOME/bin/run-vault-job.sh "<id>" "$HOME/bin/prompts/<id>.txt"`。
3. **防呆檢核**：
   - 若欲操作的服務缺少必要欄位（名稱／時間／動作），或 5 欄 cron 語法不合法，立即停止並列出缺漏請使用者補齊，**絕不將無效設定寫入本機或遠端排程**。

---

### 步驟 3：同步更新 `automations.md`（若指令包含變更）

當使用者透過對話直接修改設定（例如「把 每日復盤 改到 21:30」「停用 深夜語音補跑」「新增一個每週五 18:00 整理專案的自動服務」）：
1. 先更新 `automations.md` 中對應列的「啟用時間」、「執行動作」或「狀態」（新增服務亦補上對照表列）。
2. 更新 YAML Frontmatter 的 `updated: YYYY-MM-DD`（與 `created` 同日時可省略）。
3. 如此確保 `automations.md` 永遠反映最新設定，跨裝置操作不會漂移。

---

### 步驟 4：變更前預覽與防重複執行檢核（Anti-Duplicate Guard）

在實際寫入 `sidecar.json` 或遠端 `crontab` 之前：

1. **防重複執行提醒**：若 Vault 會在本機與遠端伺服器間同步，兩端同時啟用同一組任務可能造成重複產出筆記或同步衝突。
   - 在其中一端執行 **`啟用 / start`** 時，簡短提醒並確認是否需要同步停用另一端的同名服務。
2. **簡要變更預覽**：針對跨主機或破壞性變更（修改／停用遠端 `crontab`、首次納管既有 cron、覆蓋遠端 Prompt 檔），先列出操作摘要（目標環境、受影響服務、Cron 與時區、具體動作），確認後再套用。

---

### 步驟 5：依目標環境執行（載入對應參考手冊）

按使用者選擇的目標環境，**務必先讀取對應參考文件再執行操作**：

- **選擇「本機端 Antigravity」**：讀取 [references/local-antigravity.md](./references/local-antigravity.md)
  - 核心原則：寫入／更新 `~/.gemini/config/sidecars/<sidecar-id>/sidecar.json`，保留既有已驗證的 `agent_permissions`，**嚴禁修改 `user_config.json` 或呼叫內部 RPC 強制開關 sidecar**，完成後提供 `[Open Automations Dashboard](sidecar://dashboard)` 與精確的 `display_name` 引導使用者操作。
- **選擇「遠端 Linux 伺服器」**：讀取 [references/remote-linux.md](./references/remote-linux.md)
  - 核心原則：修改 `crontab` 前必先備份；僅在固定標記區塊（`# >>> OBSIDIAN-AUTOMATIONS-BEGIN >>>` ～ `# <<< OBSIDIAN-AUTOMATIONS-END <<<`，或沿用遠端既有標記）內維護排程，絕不影響其他非 Vault 排程；**既有遠端 Prompt 檔與客製腳本預設不覆蓋**，僅在新增服務或使用者明確要求更新 Prompt 內容時才寫入。

---

### 步驟 6：驗證與結果回報

執行完成後，以簡潔表格回報結果：

```markdown
### 自動服務執行結果（<動作> · <目標環境>）

| 服務名稱 | ID | 啟用時間（<時區>） | 狀態 | 備註 / 驗證 |
| :--- | :--- | :--- | :--- | :--- |
| ... | ... | ... | ... | ... |
```

- **若為遠端 Linux**：附上備份路徑（如 `~/crontab.bak.<timestamp>`）、`crontab -l` 驗證結果與（重啟時）`cron`/`crond` 服務檢查結果。
- **若為本機 Antigravity**：列出每個建立／更新的 `display_name`，附上 `[Open Automations Dashboard](sidecar://dashboard)`，並提醒未核准的指令在背景會自動拒絕，建議先測試執行或於 Dashboard 點選 **Run Now** 驗證交付。

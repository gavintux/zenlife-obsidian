# 本機端 Antigravity Automations 操作手冊

當使用者選擇在 **本機端 Antigravity** 啟用、修改、停用、重啟或查看自動服務時，依本手冊操作 `~/.gemini/config/sidecars/<sidecar-id>/sidecar.json`。

---

## 核心安全鐵律

1. **嚴禁自行修改 `user_config.json` 開關排程**：不得編輯 `user_config.json` 設定 `"enabled": true/false`，亦不得呼叫內部 RPC 強制啟動或停用 sidecar。啟用與停用開關由使用者於 `[Open Automations Dashboard](sidecar://dashboard)` 親自操作。
2. **保留既有已驗證權限**：更新已存在的 `sidecar.json` 時，必須先讀取舊檔，保留原有已核准的 `agent_permissions`（含 `workspace_uris` 與 `access_grants`），切勿直接清空覆蓋。
3. **不捏造權限**：僅填入確定存在且必要的權限；嚴禁使用萬用字元（如 `command(*)`、`read_file(*)`、`write_file(*)`、`mcp(*)`）。
4. **固定 `args` 格式**：`args[0]` 必須是含 IANA 時區的單一字串（`CRON_TZ=<IANA_TZ> <5-field-cron>`），接著固定為 `"agentapi"`, `"new-conversation"`, `"--"`, `"<self-contained prompt>"`。

---

## `sidecar.json` 標準範本

存放路徑：`~/.gemini/config/sidecars/<sidecar-id>/sidecar.json`（例如 `~/.gemini/config/sidecars/vault-daily-review/sidecar.json`）。

```json
{
  "builtin": "schedule",
  "args": [
    "CRON_TZ=Asia/Taipei 9 21 * * *",
    "agentapi",
    "new-conversation",
    "--",
    "在 /path/to/YourVault 工作區中，讀取並遵循 .agents/skills/obsidian-review/SKILL.md，執行今日日誌模式復盤並產出或更新今日日誌。"
  ],
  "restart_policy": "always",
  "display_name": "每日復盤",
  "description": "每日 21:09 (Asia/Taipei) 執行 obsidian-review 日誌模式，產出或更新今日深度復盤日誌。",
  "agent_permissions": {
    "workspace_uris": [
      "file:///path/to/YourVault"
    ]
  }
}
```

> 實際寫入時，請將 `/path/to/YourVault` 與 `Asia/Taipei` 替換為 `automations.md`（或當前工作區）中的真實絕對路徑與 IANA 時區。

### 自包含 Prompt 撰寫原則
- 每次排程預設開啟全新對話（無前次記憶），Prompt 應明確寫出：
  1. 目標 Vault 絕對路徑（`<vault_root>`）
  2. 要讀取並遵循的 Skill 或工作流（例如 `obsidian-daily-review`、`obsidian-review`、`obsidian-import-card`）
  3. 具體判斷條件與預期產出（例如條件觸發類任務：明寫「先掃描 `00inbox/` 是否有今日建立或修改的語音筆記；若無則直接回報無須補跑並結束；若有才依序執行彙整今日與復盤今日」）
- 若使用者希望本機 Prompt 與遠端 Linux 伺服器的 `.txt` 檔一致，可先徵得同意後透過 SSH 唯讀抓取內容再寫入 `args`。

---

## 各動作對應操作

### 1. 啟用（`啟用` / `start`）
1. 檢查目標 `<sidecar-id>` 是否已有 `sidecar.json`：
   - 若不存在：依上述範本建立 `sidecar.json`。
   - 若已存在：讀取既有檔案，依 `automations.md` 更新 `args`（時間與 Prompt）、`display_name`、`description`，並完整保留既有 `agent_permissions`。
2. 寫入檔案前，先簡短向使用者宣告正在建立／更新 `<display_name>` 自動服務。
3. 完成後列出所有服務的精確 **`display_name`** 與 `<sidecar-id>`，引導使用者開啟 `[Open Automations Dashboard](sidecar://dashboard)` 啟用開關，並詢問是否要在當前對話先做一次測試執行以確認並補齊 `agent_permissions`。

### 2. 修改（`修改` / `modify`）
1. 確保 `automations.md` 已同步更新。
2. 讀取既有 `~/.gemini/config/sidecars/<sidecar-id>/sidecar.json`，僅更新有變動的欄位（排程時間、`display_name`、`description`、Prompt），保留既有 `agent_permissions`。
3. 提醒使用者於 `[Open Automations Dashboard](sidecar://dashboard)` 確認新排程已載入。

### 3. 停用（`停用` / `stop`）
1. 確認是否同步將 `automations.md` 對應列改為 `停用`。
2. 明確列出欲停用的 **`display_name`**，請使用者於 `[Open Automations Dashboard](sidecar://dashboard)` 關閉開關（嚴禁擅自改寫 `user_config.json`）。
3. 若使用者**額外明確要求徹底移除本機設定檔**，經二次確認後才移除或封存對應的 `sidecar.json`。

### 4. 重啟（`重啟` / `restart`）
1. 依 `automations.md` 重新對齊並驗證所有目標 `sidecar.json`（檢查 JSON 格式、`CRON_TZ`、`restart_policy: "always"`、`args` 結構）。
2. 回報驗證結果，並引導使用者在 `[Open Automations Dashboard](sidecar://dashboard)` 重新開關該自動服務，或點選 **Run Now** 立即測試一次。

### 5. 查看狀態與交付驗證（`狀態` / `status`）
1. 檢查 `~/.gemini/config/sidecars/<prefix>-*/sidecar.json` 與 `automations.md` 是否一致（比對時間、名稱、是否缺檔）。
2. 若使用者回報排程未如期產出，依以下順序排查：
   - **預期產出新鮮度**：檢查對應目標目錄（如 `01專案/DailySummaries/`、`Daily/`、`02領域/人脈名片/`、`wiki/`）最新檔案時間。
   - **Dashboard Runs 與 Transcript**：檢查 `<appDataDir>/sidecar_data/<sidecar-id>/events/`，確認是否成功觸發對話或遇到未核准權限自動拒絕。
   - **Scheduler Logs**：檢查 `<appDataDir>/sidecar_data/<sidecar-id>/logs/sidecar.log`（或手動觸發產生的 `<timestamp>_manual.log`）。

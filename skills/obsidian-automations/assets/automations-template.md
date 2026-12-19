---
categories:
  - "[[Rules]]"
created: YYYY-MM-DD
status: 🌿
description: Obsidian Vault 自動化排程總控表（Single Source of Truth），供 obsidian-automations Skill 統一管理本機 Antigravity 與遠端 Linux 排程服務。
tags:
  - obsidian
---

# Obsidian Automations 設定檔

本檔為 Obsidian Vault 自動化排程的**單一設定來源（Single Source of Truth）**。
在對話中輸入「**啟用｜修改｜停用｜重啟｜start｜restart｜stop｜查看 自動服務**」，AI 會依本檔內容套用至你選擇的 **本機端 Antigravity** 或 **遠端 Linux 伺服器**。

> 新增服務時，只需在下方「自動服務清單」新增一列，填寫 **服務名稱**、**啟用時間**、**執行動作** 即可；其餘 ID 與遠端對照可省略，由 Skill 自動推導。

---

## 環境設定

- **預設執行環境**：本機端 Antigravity（若已架設伺服器可改為「遠端 Linux 伺服器」）
- **時區（IANA）**：`Asia/Taipei`
- **本機 Antigravity**：
  - Vault 路徑：`/path/to/YourVault`
  - Sidecar 設定目錄：`~/.gemini/config/sidecars`
  - 命名規則：`vault-<id>`
- **遠端 Linux 伺服器（選用）**：
  - SSH 目標：`user@your-server-ip`
  - 共用執行腳本：`$HOME/bin/run-vault-job.sh`
  - Prompt 目錄：`$HOME/bin/prompts`

---

## 自動服務清單

| 服務名稱 | 啟用時間 | 執行動作 | 狀態 |
| :--- | :--- | :--- | :--- |
| 導入wiki | 每日 16:00 (`0 16 * * *`) | 掃描 `03資料/Clippings/` 與 `03資料/raw/` 待處理素材，依 `agent.md` 編譯至 `/wiki/` 知識庫 | 啟用 |
| 每日自動匯入名片 | 每日 16:30 (`30 16 * * *`) | 執行 `obsidian-import-card`，掃描 `00inbox/cards/` 名片照片並寫入 `02領域/人脈名片/` | 啟用 |
| 每日靈感彙整 | 每日 21:00 (`0 21 * * *`) | 執行 `obsidian-daily-review`，彙整今日 `00inbox/` 碎片靈感與語音筆記至 `01專案/DailySummaries/` | 啟用 |
| 每日復盤 | 每日 21:09 (`9 21 * * *`) | 執行 `obsidian-review` 日誌模式，產出或更新今日深度復盤日誌 | 啟用 |
| 每週復盤 | 每週一 06:00 (`0 6 * * 1`) | 執行 `obsidian-review` 週復盤模式，統整過去一週 Vault 變更與行事曆 | 啟用 |
| 每月復盤 | 每月 1 日 06:06 (`6 6 1 * *`) | 執行 `obsidian-review` 月復盤模式，回顧上月成長、專案進度與目標校準 | 啟用 |
| 深夜語音補跑 | 每日 23:53 (`53 23 * * *`) | 檢查 `00inbox/` 是否有當日語音筆記，若有才依序先執行「彙整今日」再執行「復盤今日」 | 停用 |

---

## 服務對照表（選填，自訂遠端腳本或檔名時填寫）

> 若「自動服務清單」新增服務而未列於此表，Skill 會自動以英文 kebab-case 建立 ID，遠端預設呼叫 `$HOME/bin/run-vault-job.sh "<id>" "$HOME/bin/prompts/<id>.txt"`，本機預設建立 `~/.gemini/config/sidecars/vault-<id>/sidecar.json`。

| 服務名稱 | ID | 遠端執行指令 | 本機 Sidecar ID |
| :--- | :--- | :--- | :--- |
| 導入wiki | `import-wiki` | `$HOME/bin/run-vault-job.sh "import-wiki" "$HOME/bin/prompts/import-wiki.txt"` | `vault-import-wiki` |
| 每日自動匯入名片 | `import-cards` | `$HOME/bin/run-vault-job.sh "import-cards" "$HOME/bin/prompts/import-cards.txt"` | `vault-import-cards` |
| 每日靈感彙整 | `daily-summary` | `$HOME/bin/run-vault-job.sh "daily-summary" "$HOME/bin/prompts/daily-summary.txt"` | `vault-daily-summary` |
| 每日復盤 | `daily-review` | `$HOME/bin/run-vault-job.sh "daily-review" "$HOME/bin/prompts/daily-review.txt"` | `vault-daily-review` |
| 每週復盤 | `weekly-review` | `$HOME/bin/run-vault-job.sh "weekly-review" "$HOME/bin/prompts/weekly-review.txt"` | `vault-weekly-review` |
| 每月復盤 | `monthly-review` | `$HOME/bin/run-vault-job.sh "monthly-review" "$HOME/bin/prompts/monthly-review.txt"` | `vault-monthly-review` |
| 深夜語音補跑 | `late-voice-check` | `$HOME/bin/run-late-voice-check.sh` | `vault-late-voice-check` |

# 遠端 Linux 伺服器（crontab）操作手冊

當使用者選擇在 **遠端 Linux 伺服器** 啟用、修改、停用、重啟或查看自動服務時，依本手冊透過 SSH 管理遠端 `crontab` 與 Prompt 檔案。

SSH 目標（`<ssh_target>`，例如 `user@your-server-ip`）、共用執行腳本（如 `$HOME/bin/run-vault-job.sh`）與 Prompt 目錄（如 `$HOME/bin/prompts`）一律讀取自 `<vault_root>/automations.md` 的「環境設定」區塊；若仍為預設佔位值，先請使用者填入真實伺服器位址。

---

## 核心安全鐵律

1. **修改 `crontab` 前必先備份**：每次寫入新 crontab 前，務必將現有內容備份至遠端 `$HOME/crontab.bak.<YYYYMMDD-HHMMSS>`。
2. **嚴守受控標記區塊（Managed Block）**：所有由本 Skill 管理的排程一律包在固定標記之間，絕不誤刪其他非 Vault 的 cron 任務（若遠端已使用既有專案標記如 `# >>> ZENLIFE-AUTOMATIONS-BEGIN >>>` 則自動沿用）：
   ```cron
   # >>> OBSIDIAN-AUTOMATIONS-BEGIN >>>
   ...
   # <<< OBSIDIAN-AUTOMATIONS-END <<<
   ```
3. **初次接管去重（Migration Deduplication）**：若遠端原本已有手動建立的 Vault 排程但尚未在標記區塊內，初次同步時必須將該批舊行整理移入標記區塊內，**先給使用者預覽 diff 並確認**，確保不會重複執行兩次，同時保留 crontab 頂部既有的環境變數（如 `CRON_TZ=Asia/Taipei`、`SHELL=/bin/bash`）。
4. **保護既有遠端 Prompt 與客製腳本**：
   - 對於已存在的 `$HOME/bin/prompts/*.txt`，若本次僅執行「啟用、停用、重啟或修改時間」，**嚴禁覆蓋原 Prompt 檔案**，以免洗掉伺服器上已調校好的提示詞。
   - 只有在**新增服務（遠端尚無對應 `.txt`）**，或**使用者明確指示要更新 Prompt 內容至遠端**並確認後，才備份舊檔並寫入新內容。
   - 客製腳本（如條件觸發型 `.sh`）僅檢查存在與可執行權限（`test -x`），未經明確指示絕不覆寫腳本內容。
5. **非互動 SSH 與金鑰安全**：
   - 所有 SSH 呼叫一律加上 `-o BatchMode=yes -o ConnectTimeout=10`，避免私鑰需要 passphrase 時連線無限卡住。
   - 若因私鑰密碼未載入 `ssh-agent` 而失敗，**切勿要求使用者在對話中貼上密碼**；請使用者先於本機終端機執行 `ssh-add --apple-use-keychain ~/.ssh/id_ed25519`（macOS）或 `ssh-add ~/.ssh/id_ed25519`（Linux）解鎖後再重試。

---

## 遠端排程區塊產生規則

依 `automations.md` 內的「自動服務清單」與「服務對照表」產生 managed block 內容：

- **啟用中（狀態 = `啟用`）**：
  ```cron
  # 1. 導入wiki（每日 16:00）
  0 16 * * * $HOME/bin/run-vault-job.sh "import-wiki" "$HOME/bin/prompts/import-wiki.txt"
  ```
- **已停用（狀態 = `停用` 或使用者指定停用）**：
  ```cron
  # 7. 深夜語音補跑（每日 23:53）[DISABLED]
  # [DISABLED] 53 23 * * * $HOME/bin/run-late-voice-check.sh
  ```
  > 保留被註解的原行，方便日後下達「啟用自動服務」時一鍵恢復且不遺失設定。
- **時區提醒**：若遠端伺服器系統時區與 `automations.md` 設定不同，提醒使用者於 crontab 頂部確認是否支援 `CRON_TZ=<IANA_TZ>`（多數 Vixie / Cronie / Debian cron 支援；精簡 cron 實作不支援時須改以系統時區換算）。

---

## 各動作標準步驟

### 步驟 A：檢查遠端現況（所有寫入動作前必做）
1. 讀取遠端時區、cron 服務狀態、執行中任務、`crontab -l` 與腳本／Prompt 目錄：
   ```bash
   ssh -o BatchMode=yes -o ConnectTimeout=10 <ssh_target> "date '+%Y-%m-%d %H:%M:%S %Z %z'; echo '---CRON_SERVICE---'; systemctl is-active cron 2>/dev/null || systemctl is-active crond 2>/dev/null || pgrep -a cron || echo 'unknown'; echo '---RUNNING---'; pgrep -af '/bin/run-' || echo '(none running)'; echo '---CRONTAB---'; crontab -l 2>/dev/null || echo '(empty)'; echo '---FILES---'; ls -la \$HOME/bin \$HOME/bin/prompts 2>/dev/null"
   ```

### 步驟 B：依動作套用變更

#### 1. 啟用（`啟用` / `start`）
- 確認目標服務在 `automations.md` 的時間與指令正確，且遠端對應腳本與 prompt 檔存在（若為全新服務且缺少 `.txt`，依 `執行動作` 建立 `$HOME/bin/prompts/<id>.txt`）。
- 備份原 crontab，將目標服務在 managed block 中設為啟用（無 `# [DISABLED]`），並移除標記外的舊重複行。
- 寫入新 crontab 後執行 `crontab -l` 驗證。

#### 2. 修改（`修改` / `modify`）
- 先確認 `automations.md` 已是最新設定。
- 若修改的是「啟用時間」或「遠端指令」：備份 crontab → 重新產生 managed block → 寫入並驗證。
- 若修改的是「執行動作」且使用者明確要同步 Prompt 內容至遠端：先備份原 `$HOME/bin/prompts/<file>.txt`（如 `.bak`），再更新內容。

#### 3. 停用（`停用` / `stop`）
- 備份原 crontab。
- 在 managed block 中將目標服務（單一或全部）加上 `# [DISABLED] ` 前綴註解（若原在標記外，一併移入標記內並註解，確保確實停止）。
- 寫入新 crontab 並用 `crontab -l` 驗證目標任務皆已停用。
- 詢問／確認是否同步將 `automations.md` 對應列改為 `停用`。

#### 4. 重啟（`重啟` / `restart`）
1. 備份原 crontab，依 `automations.md` 全量重新對齊 managed block 並寫入。
2. 檢查遠端 `cron` / `crond` 守護行程與是否有卡住（hang）的排程程序；若發現異常，明確回報並經使用者確認後再決定是否終止卡住程序或重啟系統排程服務。
3. 詢問使用者是否要立即手動試跑某個指定任務進行煙霧測試（smoke test）。

#### 5. 查看狀態（`狀態` / `status`）
- 執行步驟 A，將遠端 `crontab -l` 的實際設定與 `automations.md` 逐筆比對，清楚標示：
  - `同步一致（啟用中）`
  - `已停用（註解）`
  - `設定漂移（時間或指令與 automations.md 不符）`
  - `尚未納管（位於標記區塊外）`
  - `遠端多出（automations.md 尚未收錄）`
  - `缺檔警告（缺少腳本或 prompt .txt）`

---

## 安全寫入 Crontab 的建議做法

先將完整的目標 crontab（保留頂部環境變數 + 所有非 Vault 原有行 + 新產生的 managed block）寫入本機暫存檔，再以單一 SSH 指令完成「備份 → 寫入 → 讀回驗證」，避免 shell 引號跳脫錯誤：

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 <ssh_target> "crontab -l > \$HOME/crontab.bak.<YYYYMMDD-HHMMSS> 2>/dev/null || true; crontab - && crontab -l" < /path/to/rendered.crontab
```

> **歷史文件**　舊版二進位附件已停用。請使用 [Local 1 安裝器](../local/README.md)。以下保留當時的封裝及測試紀錄。

# Xperia 1 V 全新安裝包 RC2

**會刪除兩槽共用的 userdata，包括所有照片、帳號、App、檔案與指紋設定，並取代 boot_b。既有資料不能靠切回 A 槽還原。** 有任何需要保留的資料，請先自行移到其他裝置並確認可讀。不要用於日常通訊或緊急求救。包含 Sony 韌體與 Dolby 執行庫，尚未核實再散布授權。

## 適用範圍

- 原測試機為已解鎖的 Xperia 1 V XQ-DQ72 512 GB，Customized TW 67.2.A.3.178 Android 15，A 槽可正常啟動且已標記成功。測試機曾取得 root，B 槽沿用先前移植的啟動鏈，並非兩槽全原廠。工具不需要 root，不處理解鎖、不更新 Sony 韌體、不還原 B 槽的其他分區。不同區域版本、不同 B 槽或正在執行 OTA 的手機請勿使用。
- Linux 電腦，Python 3.10 以上，Android SDK Platform-Tools 37.0.1，USB 權限需涵蓋 ADB、Sony Fastboot 和 Linux 救援 Fastboot。使用可容納 4 GiB 以上檔案的檔案系統，同時保留分卷、ZIP 和解壓目錄時至少預留 14 GiB 空間。電腦接電、停用自動睡眠，僅接這台手機，使用穩定直連資料線。手機電量建議 60% 以上。
- 系統採用 Arch Linux ARM、Denial 0.7.5、7.3.7-pdx234-p0 及 43 個固定版本離線套件。初始充電上限設為 80%，可在系統設定中修改。未加入移植時使用的診斷 SSH、主機公鑰、測試帳號或個人資料。保留 Phonewave 正常 USB 網路與救援 Fastboot。不要重新鎖定 Bootloader。

## 安裝

1. 從 [RC2](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/v2026.12.19-rc2) 下載兩個 part、PARTS.sha256、SHA256SUMS、INSTALL.md、PAYLOAD.sha256 和 versions.tsv，放在同一空目錄。保留附件原檔名和內容以便校驗。GitHub 自動產生的 Source code、RC1 及建置材料皆不適用。若已經有本機完整 ZIP 及 SHA256SUMS，請略過分卷校驗與合併兩行。勿將 ZIP 直接交給手機 Recovery 或 fastboot update。

```bash
set -e
sha256sum -c PARTS.sha256
cat pdx234-20261219-rc2-full.zip.part00 pdx234-20261219-rc2-full.zip.part01 > pdx234-20261219-rc2-full.zip
sha256sum -c SHA256SUMS
echo "92f9d961b1660ae928a34afa96bba59d16aa0dca23965c9d7a0d992f25fa0c7d  pdx234-20261219-rc2-full.zip" | sha256sum -c -
unzip pdx234-20261219-rc2-full.zip -d pdx234-rc2
cd pdx234-rc2
python3 install.py
```

實測 ZIP 大小為 3,046,170,166 bytes。隨包文件的私人字樣來自原測試版本。

2. 在 Android 開啟 USB 偵錯並授權自己的電腦，確認沒有待套用的系統更新。執行 `python3 install.py --check`，這一步只讀取手機狀態，不能核實 B 槽其他分區或 OTA 是否合併完成。分區容量和 A 槽成功標記會在確認安裝後、第一次寫入前才核對。若工具未加入 PATH，可附加 `--adb /path/to/adb --fastboot /path/to/fastboot`。
3. 確認可以清空整部手機的使用者資料後，執行 `python3 install.py --install`。按提示手動輸入 `ERASE XQ-DQ72 USERDATA`。保持同一條線、同一插孔，不要碰音量鍵。僅在 Sony 解鎖警告明確要求繼續時短按電源鍵。過程會多次黑屏和重啟，寫入 5 段系統映像期間可能數分鐘沒有新輸出。
4. 安裝器先在硬體 Fastboot 寫入臨時 boot_b 並選 B。由 Phonewave 救援 Fastboot 寫入 userdata 和 43 個套件。第二個臨時 boot_b 在手機上核對雜湊、安裝套件、逐一比對版本、建立音訊設定、設定 80% 上限。成功後自動回到硬體 Fastboot，電腦再寫入最終 RC1 boot.img 並重啟。請勿在中途手動返回 Fastboot。
5. 本機從確認到最終重啟共 8 分 27 秒，其中 5 段系統寫入約 366 秒，期間沒有進度文字。請依實際輸出判斷進度。等待首次設定，點按語言再返回，確認觸控正常後建立新帳號。保持自動旋轉關閉，測試觸控、休眠喚醒及 Wi-Fi。數據機、電話、簡訊、行動數據及 GNSS 不可用。首次開機的系統套件狀態可在手機執行 `pacman -Q denial denial-flutter-engine phonewave-system` 和 `sudo slot-success status` 檢查。

## 中斷時

首個寫入動作後，若 USB 斷線、超時或提示失敗，先保留終端輸出及手機現況。不要直接從中途手動刷下一個映像，不要在 Sony Fastboot 寫入 userdata，也不要重複傳送部分套件。請先分辨是硬體 Fastboot、Phonewave 救援模式還是已進入 Linux。必要時可關機後按住音量＋接上 USB，確認硬體 Fastboot 和原機識別碼，若 A 槽原本正常且未更動可用 `fastboot set_active a` 再 `fastboot reboot` 切回 Android。因共用分區已被替換，Android Recovery 可能要求再次清除資料。若無法確定 A 槽或韌體狀態請停止。

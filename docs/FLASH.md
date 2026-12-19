> **歷史文件**　舊版二進位附件已停用。請使用 [Local 1 安裝器](../local/README.md)。以下保留當時的封裝及測試紀錄。

# Xperia 1 V 既有系統更新包 · 2026.12.19-rc1

從 Sony Android 全新安裝請使用 [RC2](../full/INSTALL.md)。

**適用於原測試機的既有 Denial 0.7.5 環境。** 只更換 `boot_b`。這份 ZIP 要在電腦解壓縮。請勿用 Recovery、ADB sideload 或 `fastboot update` 安裝整包。

## 先判斷是否適用

- Sony Xperia 1 V，XQ-DQ72，Customized TW 67.2.A.3.178，原測試機的 512 GB 分區配置。Bootloader 已解鎖，B 槽為已成功開機的使用中槽。
- 手機已裝有本專案的 Arch Linux ARM、Denial 0.7.5、Phonewave 系統服務與既有 UCM 設定。保留 B 槽原有的啟動鏈、Sony vendor 和 modem 韌體。核心會使用該分區內的 DSP 檔案。
- 目前還在 Android、剛回原廠、只有通用 Denial 映像、沒有可用的舊版 boot_b，或裝置條件不明時，請停在離線驗證。這個包不含根檔案系統，無法單獨完成首次安裝。
- 本版未簽章。切勿重新上鎖。兩槽共用 userdata，換槽不能還原資料。這個工具不會切槽、清除資料或寫入其他分區，但寫入失敗或不相容仍可能無法開機。事先保留可開機的舊版 boot_b 檔案並確認其雜湊。已知風險還包括行動通訊及 GNSS 不可用、自動旋轉可能凍結。請勿用作緊急通訊設備。

## 1 · 下載與驗證

從[RC1 Release](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/v2026.12.19-rc1)下載 `pdx234-20261219-rc1-boot-b.zip` 和 `SHA256SUMS`。使用 Python 3.10 以上及 [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools)。以下是 Linux 操作範例。每一步確認成功再往下做。

```bash
grep '  pdx234-20261219-rc1-boot-b.zip$' SHA256SUMS | sha256sum -c -
unzip pdx234-20261219-rc1-boot-b.zip -d pdx234-rc1
cd pdx234-rc1
sha256sum -c SHA256SUMS
python3 flash.py
```

不帶參數的腳本只檢查檔案，完全不碰 USB。`boot.img` 應為 100663296 bytes，SHA-256 為 `543d078a7019bf691164026b2c8f6bf5e04fd56192dc19cc0e1638b3553e40ab`。雜湊只能用來核對檔案，不能證明開機相容性。

## 2 · 只讀檢查

儲存工作，讓電量充足，移除其他 Android 裝置。先在手機確認版本，關閉自動旋轉。用手機終端機正常重啟到 Bootloader。

```bash
sudo systemctl reboot --reboot-argument=bootloader
```

若選單正常但無終端機，可拔線正常關機，完全關機後按住音量＋接回電腦，約 5 秒放開。黑屏時從電腦核對。請使用直連 USB 資料埠。

```bash
fastboot devices
read -r -p "Xperia Fastboot serial: " SERIAL
python3 flash.py --serial "$SERIAL"
```

請在自己的電腦輸入目標序號，不要貼到 issue。程式只接受一台裝置，核對序號、解鎖狀態、B 槽成功標記及兩個分區容量。程式無法從這些值驗證實際型號、Sony 韌體、剩餘電量或已安裝系統。條件不符時不要修改腳本強行刷入。若只想檢查，執行 `fastboot -s "$SERIAL" reboot` 結束即可。

## 3 · 寫入與重啟

僅在上述條件全部符合且已有舊版映像可供回退時，執行下列命令。按提示輸入 `XQ-DQ72 DENIAL boot_b` 才會寫入。腳本會再次檢查映像與手機，唯一寫入命令是 `fastboot -s … flash boot_b …/boot.img`。

```bash
python3 flash.py --serial "$SERIAL" --write-boot-b
```

看到 `Fastboot accepted boot_b` 後再執行以下命令。若寫入失敗或逾時，保留 Fastboot 連線，先查明結果，不要直接重啟或重複嘗試。

```bash
fastboot -s "$SERIAL" reboot
```

只在 Sony 解鎖提示停留時短按一次電源鍵。進桌面後第一次解鎖需輸入原憑證。此更新沒有測試用遠端診斷服務。請在手機本機檢查。

```bash
uname -r
systemctl --failed --no-pager
sudo slot-success status
```

預期核心為 `7.3.7-pdx234-p0`，確認 B 槽成功，再試觸控、指紋、相機和聲音。不要為了測試而重設硬體 PIN 或刪除指紋。既有 80% 充電上限如已啟用，應於開機後恢復。

## 4 · 回退

無法啟動時回到 Bootloader Fastboot，核對 `fastboot devices`、序號與 `fastboot -s "$SERIAL" getvar current-slot`。只在確定仍是同一部手機且目前是 B 槽時，使用自己留存、已驗證可開機的同環境舊映像。若已自動回到其他槽，先停止操作。

```bash
fastboot -s "$SERIAL" flash boot_b /absolute/path/to/known-good-boot_b.img
```

寫入成功後才執行 `fastboot -s "$SERIAL" reboot`。本步驟只能回復啟動映像，不能回退安全儲存或找回被其他操作清除的資料。不要清空 userdata 或變更 A 槽。

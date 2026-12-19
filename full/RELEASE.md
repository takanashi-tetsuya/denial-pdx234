> **歷史文件**　舊版二進位附件已停用。請使用 [Local 1 安裝器](../local/README.md)。以下保留當時的封裝及測試紀錄。

## Xperia 1 V XQ-DQ72 · RC2 clean install from Sony Android

**[English installation guide](https://github.com/takanashi-tetsuya/denial-pdx234/blob/main/docs/Xperia-1-V-Denial-EN.md#installing-rc2-from-sony-android)** · [繁體中文安裝教學](https://github.com/takanashi-tetsuya/denial-pdx234/blob/main/full/INSTALL.md)

**Wipes shared userdata.** Tested on one unlocked XQ-DQ72 512 GB running Sony Android 15 on A with a previously modified B slot. No cellular service or GNSS. Keep auto-rotation off. Download both ZIP parts and all five companion files below. Ignore GitHub’s automatic source archives. The original files retain their private test labels so that the hashes remain verifiable. Redistribution permissions for the bundled proprietary components have not been verified.

**清空 Android 與 Denial 共用的 userdata。** 僅適用於已解鎖、A 槽為 67.2.A.3.178、512 GB 的原測試配置。請先讀取隨附的 INSTALL.md。附件保留原始測試版的私人封存字樣，內容及校驗碼均未改動。電話、簡訊、行動數據、GNSS 不可用，保持自動旋轉關閉。

已在原測試機從 Sony Android 15 A 槽經 USB 偵錯進入 Denial 救援，完成 5 段寫入、43 個套件部署及最終 B 槽啟動。手機顯示首次設定，語言點按及返回成功。Fastboot 回報 A、B 槽均已標記成功，使用中為 B。A 槽曾取得 root，B 槽沿用既有啟動鏈，尚未驗證雙槽皆為未修改的原廠映像。

### 在 Linux 合併

下載兩個 part 檔、PARTS.sha256、SHA256SUMS、INSTALL.md、PAYLOAD.sha256 和 versions.tsv，全部放在同一空目錄。請勿單獨刷寫分卷。GitHub 自動產生的 Source code 也不能刷機。

```bash
set -e
sha256sum -c PARTS.sha256
cat pdx234-20261219-rc2-full.zip.part00 pdx234-20261219-rc2-full.zip.part01 > pdx234-20261219-rc2-full.zip
sha256sum -c SHA256SUMS
unzip pdx234-20261219-rc2-full.zip -d pdx234-rc2
cd pdx234-rc2
python3 install.py
```

請再依 INSTALL.md 執行只讀檢查和安裝。保留分卷、ZIP 及解壓目錄時，建議預留 14 GiB。GitHub Actions 從封存原始碼編譯設備樹，核對通過才重建兩個安裝映像。最終核心與模組沿用實機驗證的 RC1。不同壓縮環境下 ZIP 雜湊可能不同，刷入內容由固定的 PAYLOAD.sha256 逐一核對。

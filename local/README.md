# Xperia 1 V 一鍵安裝 Denial 0.7.5

**全新安裝會取代 boot_b，清除兩槽共用的 userdata。** 照片、檔案、帳號、App 和指紋設定都會消失。請先在其他裝置備份並確認能開啟。切回 A 槽不能取回資料。電話、簡訊、行動數據、VoLTE、GNSS 不可用，請保留另一台手機，並關閉系統自動旋轉。

[English instructions](../docs/Xperia-1-V-Denial-EN.md) · [原實機紀錄](../full/TEST.md) · [校驗清單](../full/PAYLOAD.sha256)

## 適用條件

- 僅限已解鎖的 **XQ-DQ72 512 GB、Customized TW、Android 15 67.2.A.3.178**。從可用的 Sony A 槽正常開機，確認沒有待套用的 OTA 或快照合併。測試機的 B 槽曾用過 LineageOS 及 Denial，安裝器不會更換 B 槽其他啟動分區。**兩槽均為原廠的手機尚未驗證。無法確認 B 槽相容性時，請只用 --check。**
- Linux、Python 3.10+、curl、Android Platform-Tools（實測 37.0.1）、erofs-utils（實測 1.9.4）、liblz4（實測 1.10.0）、e2fsprogs 的 debugfs。確保 adb、fastboot 和 mkfs.erofs 在 PATH，普通帳號有 Android、Sony Fastboot 和救援 Fastboot 的 USB 權限。若 EROFS 版本或壓縮結果不同，映像雜湊不符就會停止。不要調整校驗碼來繞過檢查。
- 電腦接電並停用睡眠，快取所在磁碟至少留 10 GiB 並支援大於 4 GiB 的檔案，另計自行準備的 Sony 韌體。建議電量 60% 以上。只接這台 Xperia，使用直連的可靠資料線。

## 開始

1. 下載 [Local 1 的 Source code](https://github.com/takanashi-tetsuya/denial-pdx234/archive/refs/tags/v2026.12.19-local1.zip)，解壓並在有 install.sh 的目錄開啟終端。也可使用 Git 取得同一標籤。無需合併舊版 ZIP。
2. 在原廠 Android 啟用 USB 偵錯並授權自己的電腦。無需 root、無需先重置。若已有下列 Sony 檔案，可預先放在 install.sh 旁的 stock 目錄。
3. 執行一次下列指令。若解壓程式未保留執行權限，改用 `sh install.sh`。

```sh
./install.sh
```

腳本先透過 ADB 讀取固定清單中的 45 個系統檔案，逐一比對 SHA-256，沒有讀取個人相簿或帳號。若 Android 不允許讀取某些檔案，請在提示時輸入自己同版本 Sony 韌體解壓後的目錄，直接貼路徑，不加引號。只需提供提示所列的檔案。按 Enter 即可取消。

```text
super_X-FLASH-ALL-25B1.sin
modem_X-FLASH-ALL-25B1.sin
bluetooth_X-FLASH-ALL-25B1.sin
```

程式會下載約 453 MB 的[通用元件](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/v2026.12.19-local1)和 2.38 GB 的 [Denial 基礎映像](https://packages.denialwm.org/images/denial-mobile-2026.12.06.zip)，在本機建立三張映像，核對全部 48 個檔案後，再次核對 USB 裝置和電池。**不要直接刷入任何 ZIP 或 SIN。**

4. 只有在可以清空資料時，才於提示輸入 `ERASE XQ-DQ72 USERDATA`。其他輸入會在重啟前取消。進入 Sony Fastboot 後才會核對分區大小、解鎖狀態及 A 槽成功標記。無法自動核實 B 槽其他分區或 OTA 狀態。
5. 保持連線和同一插孔。只有 Sony 警告頁明確要求時才短按電源鍵。腳本會寫入臨時 boot_b、選擇 B 槽，透過救援 Fastboot 傳送五段 userdata 和 43 個套件，再用第二張臨時映像安裝套件、建立音訊設定、設定 80% 充電上限。等手機自行返回硬體 Fastboot，腳本會寫入最終 boot_b 並重啟。**切勿中途手動回 Fastboot。** 原 RC2 從確認到重啟約 8 分 27 秒，其中約六分鐘無新輸出。此次另需下載及組裝時間。
6. 首次設定出現後試點語言、前進與返回。設定完成後可在手機終端執行 `sudo slot-success status` 核對 B 槽。若寫入後中斷，保留輸出並先確認所處模式。不要重跑或手動補刷。參見[中斷處理](../full/INSTALL.md#中斷時)。

## 可選檢查

| 指令 | 用途 |
| --- | --- |
| `./install.sh --check` | 讀取 Android、提取並重建全部檔案，無重啟或刷寫 |
| `./install.sh --verify-only --stock /path/to/firmware` | 只從三個 SIN 建置，完全不用手機 |
| `./install.sh --check --cache /path/to/cache --offline` | 只用指定快取的兩個 ZIP 驗證，不連網 |

兩個公開 ZIP 會留在 `$XDG_CACHE_HOME/pdx234`，預設為 `~/.cache/pdx234`。原廠檔案和產生的映像只在本機的 private-* 暫存目錄處理，正常結束、取消或一般錯誤時清理。電腦突然斷電可能殘留，勿分享該目錄。使用者自行準備的檔案不會被刪除。

## 驗證與維護

已從三個原廠 SIN 實際重建。boot、installer 和 provision 三張映像與 RC2 逐位元組相同。ADB 讀取及刷寫流程另用模擬測試覆蓋，新腳本尚未對實機重新清空安裝。先前公開過的舊檔案可能已有副本，撤下無法回收已下載內容。

[export.py](export.py) 從本機封存的 RC2 目錄輸出通用元件，排除兩份檔案系統內各 46 個檔案，清空核心裡三段 GPU 韌體及自製音訊橋接器的 Music 參數。只保留原 AVB 雜湊尾部，重建結果必須符合實測版。無需重新簽署。[audit.py](audit.py) 比對本機參考檔案、檢查 ZIP 成員及解壓後的 43 個套件。這項技術檢查涵蓋列出的移植輸入，並非所有第三方軟體的授權審查。

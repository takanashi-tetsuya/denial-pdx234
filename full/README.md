> **歷史文件**　舊版二進位附件已停用。請使用 [Local 1 安裝器](../local/README.md)。以下保留當時的封裝及測試紀錄。

# RC2 全新安裝與建置

請先讀取[安裝條件與風險](INSTALL.md)、[分卷合併方法](RELEASE.md)及[實機範圍](TEST.md)。請在開始寫入前確認已備份兩槽共用分區中的重要資料。沒有為其他機型、區域韌體、容量或已上鎖裝置設計。

## 在 GitHub Actions 執行

進入 [Actions → Xperia 1 V full installer](https://github.com/takanashi-tetsuya/denial-pdx234/actions/workflows/pdx234.yml)，在 main 上選 Run workflow。需要倉庫寫入權限。兩個開關預設關閉。

| 開關 | 用途 |
| --- | --- |
| `kernel_check` | 另外交叉編譯 ARM64 Image 與核心模組來檢查可建置性。耗時較久，結果僅用於檢查。要把新核心納入另一版，需要整合匹配的模組、韌體、EROFS、AVB 資訊及實機驗證，再更新鎖檔 |
| `publish` | 在本倉庫建立 `v2026.12.19-rc2` 草稿，上傳兩個分卷及校驗資料。逐一核對 GitHub 回報的 SHA-256 後才轉成預發行版。關閉時只建置及驗證，不保留雲端附件 |

工作流程只接受指定倉庫的 main 手動觸發，使用內建 GITHUB_TOKEN。已有相同標籤的 Release 會停止，避免覆蓋封存。若上傳失敗，先檢查草稿與檔案雜湊。RC2 已發布，重建時請保持 publish 關閉。

## 建置邊界

1. 從 RC1 讀取原始碼快照及乾淨的 boot.img，驗證 [RC1 雜湊](../release/SHA256SUMS)、[三個提交](../sources.lock)、Git 物件與差異。每次都由 linux-perpetua 原始碼編譯 pdx234 DTB，要求與實測 DTB 逐位元組相符。
2. 從 [rc2-build-inputs](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/rc2-build-inputs)取得 [固定雜湊](INPUTS.sha256) 的建置材料。包含 43 個已封裝套件、AOSP avbtool 1.3.0 和臨時 EROFS。臨時映像仍包含本機所需的 Sony 與 Dolby 元件。工作流程核對 EROFS 中每個檔案與安裝腳本，再組裝兩個 boot v4 映像並驗證 AVB 雜湊。最終 boot.img 保留 RC1 的核心、模組及使用者空間執行檔。
3. 從 [Denial 伺服器](https://packages.denialwm.org/images/denial-mobile-2026.12.06.zip) 下載固定版本，驗證原 ZIP 與 userdata.img。若上游刪除該檔或換檔，建置會停止。已發布的完整分卷可以離線安裝，不依賴該伺服器。
4. 以 [PAYLOAD.sha256](PAYLOAD.sha256) 驗證所有映像、套件與版本表。將完整 ZIP 切成兩份，串接後核對總雜湊。不將測試機資料、USB 診斷程式、SSH 金鑰或帳號匯入包中。

為了重建相同的 ZIP，打包時取用 [RC2 隨包說明原稿](archive/INSTALL.md)。當中的私人封存字樣反映打包時的狀態。現在的[公開安裝教學](INSTALL.md)涵蓋分卷和實測步驟。

## 本地重建

準備有 Python 3.11 以上、GNU tar、cpio、erofs-utils、unzip、Git 及 ARM64 核心編譯工具的 Linux。將 RC1 兩個附件和建置輸入 TAR 放入同一個空目錄。從本倉庫根目錄依序執行以下命令。

```bash
work=/absolute/path/to/inputs
bash full/ci.sh "$work" compile false
bash full/ci.sh "$work" package
```

可用 `OFFLINE_BASE=/absolute/path/to/denial-mobile-2026.12.06.zip` 指定本機官方檔案。輸出在工作目錄與 `out/`，這兩階段不接觸手機。用相同的 erofs-utils 1.9.4、LZ4 1.10.0 與 avbtool 亦可自行生成臨時 EROFS。請在上述 compile 步驟完成後，於獨立目錄進行以下核對。

```bash
mkdir "$work/rebuilt"
cp "$work/kit/boot.img" "$work/rebuilt/"
PATH="$work/inputs:$PATH" python3 -B full/build.py "$work/rebuilt" "$work/inspection"
cmp "$work/rebuilt/installer.img" "$work/kit/installer.img"
cmp "$work/rebuilt/provision.img" "$work/kit/provision.img"
```

# Sony Xperia 1 V · Denial for pdx234

[English overview and tested installation guide](docs/Xperia-1-V-Denial-EN.md) · [Developer guide](docs/Build-and-test.md)

**實驗版 RC2 · 從 Android 全新安裝** ｜ [完整包與分卷](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/v2026.12.19-rc2) ｜ [合併與校驗](full/RELEASE.md) ｜ [從 Sony Android 安裝](full/INSTALL.md) ｜ [實機紀錄](full/TEST.md) ｜ [GitHub Actions 建置](full/README.md)

> **RC2 會覆寫兩槽共用的 userdata 和 boot_b。** 已從測試機的 Sony Android 15 A 槽完成安裝，通過首次設定觸控和 B 槽成功標記檢查。測試機曾取得 root，B 槽沿用既有啟動鏈。未在兩槽皆為原廠的裝置上驗證。**電話、簡訊、行動數據、VoLTE 和 GNSS 不可用。請保持自動旋轉關閉。**

**既有系統更新與原始碼封存版 v2026.12.19-rc1** ｜ [刷機包及離線原始碼](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/v2026.12.19-rc1) ｜ [更新與回退教學](docs/FLASH.md) ｜ [原始碼還原及編譯](docs/BUILD.md) ｜ [校驗碼](release/SHA256SUMS)

這是 Sony Xperia 1 V 上原生啟動 Arch Linux ARM 與 Denial Wayland 桌面的非官方移植。以 2026 年 12 月 19 日在一台 **XQ-DQ72、Customized TW 67.2.A.3.178** 的整合測試為基準，保存三個 PR 的實際原始碼、提交紀錄、裝置樹、設定與本機整合成果。即使上游不合併，仍可在離線環境還原。

> **RC1 附件僅供既有 Denial 0.7.5 測試環境更新 boot_b。** 沒有 userdata、完整 Sony 系統、個人帳號、指紋範本或測試用 USB 診斷服務。RC1、RC2 與[建置材料](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/rc2-build-inputs)含 Sony 韌體及 Dolby 等專有元件，尚未核實再散布授權。建置材料僅供維護者使用，不可直接刷寫。

## 版本與驗證範圍

| 項目 | 狀態 |
| --- | --- |
| 原整合版 | 實機可開機，B 槽成功。原始映像 SHA-256 為 `391422d7529475b42290da04eed412e7ce88a97bd6b8e7a7785b42bc196d7129`，含實驗服務，未上傳 |
| RC1 封存版 | 移除測試用 USB 服務、配對公鑰、診斷程式和測試媒體。內嵌救援 init 不再啟動 Dropbear 或互動串口 shell。保留正常啟動、USB 網路與救援 Fastboot。既有根檔案系統自行設定的服務不受影響 |
| RC1 離線檢查 | boot v4、96 MiB、原 B 槽標頭及回滾索引、未簽章 AVB 雜湊、核心內建 DTB、EROFS、960 個核心模組與額外 NFC 模組、應用、指紋、Sony 韌體、Dolby 及服務啟用清單。RC2 已使用相同的 RC1 boot.img 在測試機開機 |
| RC1 boot.img | `543d078a7019bf691164026b2c8f6bf5e04fd56192dc19cc0e1638b3553e40ab` |

### 實機功能紀錄

| 功能 | 最近實機整合或歷史測試 |
| --- | --- |
| 顯示和輸入 | 雙 DSI、DSC、1644 × 3840，取樣約 120.2 Hz。曾實測調光、休眠喚醒、觸控及兩段快門。SONY 標誌旁偶有彩塊，進入桌面即消失，原因未明 |
| 指紋 | ET617 實際解鎖通過。重啟首次解鎖需要輸入憑證。熄屏直接指紋喚醒未支援。硬體 PIN 可能改變持久安全狀態 |
| 相機 | 四顆感測器均列出。整合版主攝和超廣角 JPEG 通過。早期版本驗過長焦 3.54×–5.21× 光學變焦、對焦和前置方向。實景錄影待驗證，追加 15 段合成錄影有 1 段少一幀 |
| 聲音 | 兩側功放保護、靜音播放、錄影收音切換與還原通過。早期外放及收音有實測。Dolby DAP 僅用於受保護的喇叭路由，耳機直通。最近整合版未重新試聽 |
| 充電 | 整合版已恢復 80% 上限。先前 PPS 輸入峰值 25.03 W，另已實測自動停充。無線充電未驗證 |
| 連線 | Wi-Fi HTTPS、USB 網路通過。早期藍牙配對、NFC-F Suica 存在偵測、USB-C 雙方向 DP 4K60 及 α6700 五種 USB 串流輸入通過。沒有 NFC 支付。4K 串流預覽為 1080p |
| 不可用 | MPSS 曾在開機約 312 秒停止回應，整合版保持離線。電話、簡訊、行動數據、VoLTE、GNSS 不可用，請勿依賴本機緊急通訊。系統自動旋轉曾造成凍結，請保持關閉 |
| 待驗證 | microSD、外接硬碟讀寫、RJ45 傳輸、DP 音訊、耳機音訊與按鈕、長時間續航等 |

## 封存來源

| 專案 | 上游提交 | 封存內容 |
| --- | --- | --- |
| [linux-perpetua #142](https://github.com/denialwm/linux-perpetua/pull/142) | `a9bd7410e` | [核心與硬體差異](patches/linux-perpetua.patch) · [整合版設定](release/kernel.config) · [DTB](release/pdx234.dtb) |
| [Phonewave #85](https://github.com/denialwm/phonewave/pull/85) | `b30e3d7be` | [裝置服務、Braun、音訊、指紋、NFC](patches/phonewave.patch) |
| [denial-apps #15](https://github.com/denialwm/denial-apps/pull/15) | `b6be692e7` | [Sony USB Viewfinder 和 Xperia Video](patches/denial-apps.patch) |

原整合版從 Phonewave `82df0a0` 編譯，實機另套用 `5e9b356` 的停充回讀修正，封存提交包含該修正與後續文件。完整基底和提交見 [sources.lock](sources.lock)。上游軟體與各個檔案沿用各自授權，Sony、Dolby 及其他供應商元件保留原有權利。本次移植及封裝使用 Codex 協助。

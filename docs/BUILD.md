> **歷史文件**　舊版二進位附件已停用。請使用 [Local 1 安裝器](../local/README.md)。以下保留當時的封裝及測試紀錄。

# 版本封存、離線還原與編譯

## 不依賴 PR 的原始碼

請從 [RC1](https://github.com/takanashi-tetsuya/denial-pdx234/releases/tag/v2026.12.19-rc1) 下載兩個附件及 SHA256SUMS，放在同一個新目錄。下列命令使用 Linux、Bash 和 Git。先核對這裡的[檔案雜湊](../release/SHA256SUMS)。需要數 GB 可用空間，重編核心另外預留空間。

```bash
sha256sum -c SHA256SUMS
tar -xf pdx234-20261219-sources.tar
bash sources/restore.sh trees
unzip pdx234-20261219-rc1-boot-b.zip -d update
python3 update/flash.py
```

`sources/restore.sh` 在全新目錄還原三個 Git 倉庫，逐一執行 `git fsck --full`、核對 HEAD 並重新產生差異比對。快照包含基底與移植提交所需的物件，較早上游歷史在 shallow 邊界截止。沒有遠端網址、存取憑證或 Git hooks。GitHub 自動產生的 Source code ZIP 只有封存倉庫本身，完整三棵樹請取附加的 TAR。也可用 [patches](../patches) 中的差異套用在 [sources.lock](../sources.lock) 的第三欄基底上。第四欄為移植後提交。

## 解包 RC1 與核心

在上述目錄指向本封存倉庫的絕對路徑。需 Python 3.10+、GNU cpio、erofs-utils。解包會產生私人韌體及核心建置輸入，請勿加入 Git。

```bash
ARCHIVE=/absolute/path/to/denial-pdx234
python3 -B "$ARCHIVE/tools/unpack.py" update/boot.img inspection
```

`inspection/inputs` 含 RC1 的嵌入式 initramfs 及三個 GPU 韌體檔案。`inspection/root/7.3.7-pdx234-p0` 是同版模組、服務、韌體及應用的 EROFS 內容。核對原始核心內的 DTB 可執行以下指令。

```bash
python3 - "$ARCHIVE/release/pdx234.dtb" <<'PY'
from pathlib import Path
import sys
if Path(sys.argv[1]).read_bytes() not in Path("inspection/Image").read_bytes():
    raise SystemExit("DTB mismatch")
print("Embedded DTB OK")
PY
```

用 ARM64 Linux 核心建置環境重編，需 GNU 交叉工具鏈、pahole、zstd、OpenSSL 和 libelf 等。設定保留整合版差異，兩個本機路徑改由以下命令指定。這是重編流程，工具鏈及時間不同會使二進位雜湊不同。

```bash
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
SRC="$PWD/trees/linux-perpetua"
OBJ="$PWD/build-pdx234"
mkdir "$OBJ"
cp "$ARCHIVE/release/kernel.config" "$OBJ/.config"
"$SRC/scripts/config" --file "$OBJ/.config" \
  --set-str INITRAMFS_SOURCE "$PWD/inspection/inputs/sdp.cpio" \
  --set-str EXTRA_FIRMWARE_DIR "$PWD/inspection/inputs/firmware"
make -C "$SRC" O="$OBJ" LOCALVERSION=-pdx234-p0 olddefconfig
make -C "$SRC" O="$OBJ" LOCALVERSION=-pdx234-p0 -j4 Image modules
cmp "$ARCHIVE/release/pdx234.dtb" "$OBJ/arch/arm64/boot/dts/qcom/sm8550-sony-xperia-yodo-pdx234.dtb"
```

## 使用者空間及封裝

在 `trees/phonewave/devices/pdx234/README.md` 查閱原廠輸入清單及各功能所需相依項目。由原始碼重建選用元件仍需匹配的 Sony 韌體、開發依賴、Arch Linux ARM sysroot 和 `PDX234_FEATURES="fingerprint dap nfc"`。封存只包括執行需要的選定檔案，沒有完整原廠分區或這些外部建置依賴。應用的說明在 `trees/denial-apps/apps/sony-usb/README.md` 及 `apps/xperia-video/README.md`。

```bash
(cd trees/phonewave && devices/pdx234/tests/check && make -C services/camera/braun check)
make -C trees/denial-apps/apps/sony-usb check
make -C trees/denial-apps/apps/xperia-video check
```

[repack.py](../tools/repack.py) 記錄如何從本機指定雜湊的整合版移除診斷並重封裝，不接受任意映像。封存版使用 erofs-utils 1.9.4 和 avbtool 1.3.0。原實驗映像不隨倉庫提供。不必取得它即可使用 ZIP 內的更新或從 RC1 抽取輸入。一般 Phonewave 封裝產物並不等於本機整合版，勿將檢查用 Image、DTB 或未驗證的 boot.img 直接寫到手機。

`tools/freeze.sh NEW_DIR KERNEL PHONEWAVE DENIAL_APPS` 可從符合鎖檔的三個 Git 工作目錄再次產生離線快照。`python3 -B tools/test_flash.py` 使用模擬 Fastboot 測試寫入限制，不接觸真機。

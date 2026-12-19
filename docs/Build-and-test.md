# Xperia 1 V · Developer build and test guide

**Target** — XQ-DQ72 (pdx234) · Sony Customized TW 67.2.A.3.178 · Denial 0.7.5 · 19 December 2026

[Port overview and camera tutorial](Xperia-1-V-Denial-EN.md) · [Board build instructions](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/devices/pdx234/README.md) · [Phonewave image layout](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/image/README.md)

You can finish steps 1 and 2 on a Linux PC without a phone or proprietary files. Step 3 builds the kernel for inspection. Steps 4 and 5 are for maintainers with a configured Arch Linux ARM builder and matching Sony inputs. **The commands in this developer guide do not write phone partitions.** For the clean install tested on the XQ-DQ72, use the [RC2 installation guide](Xperia-1-V-Denial-EN.md#installing-rc2-from-sony-android). The [release build workflow](https://github.com/takanashi-tetsuya/denial-pdx234/blob/main/full/README.md) reuses the verified RC1 kernel and modules and checks a freshly compiled DTB.

## 1. Get the code

Use a fresh Bash session in an empty working directory. Run the blocks in order in the same shell. The kernel checkout is large. Use a path without spaces. Keep the Git metadata because the Phonewave checks use `git ls-files`. The package recipes also use the Phonewave commit history for version numbers.

```bash
set -euo pipefail
mkdir pdx234-work
cd pdx234-work
export WORK="$PWD"

checkout_snapshot() {
    local repo="$1" revision="$2"
    git init -q "$repo"
    git -C "$repo" remote add origin "https://github.com/takanashi-tetsuya/$repo.git"
    if [[ "$repo" == phonewave ]]; then
        git -C "$repo" fetch origin "$revision"
    else
        git -C "$repo" fetch --depth=1 origin "$revision"
    fi
    git -C "$repo" checkout --detach FETCH_HEAD
    test "$(git -C "$repo" rev-parse HEAD)" = "$revision"
}

checkout_snapshot linux-perpetua a9bd7410e2014ff40de48981fc8d0af329cb2725
checkout_snapshot phonewave b30e3d7be380b6be2dded87c4b12a4e08127413f
checkout_snapshot denial-apps b6be692e7cb969767bf442bb25c5ca2b80d8d0c5
```

The integration build started from Phonewave `82df0a0`. The charge-limit correction tested on the handset was committed as [5e9b356](https://github.com/takanashi-tetsuya/phonewave/commit/5e9b35661ac30a2d6753625997eb82754a36baba). The snapshot above includes that fix and the subsequent documentation update.

## 2. Run the host checks

Use Python 3.11+, Bash, GNU Make 4.3+, a host C compiler, ShellCheck, ALSA utilities including `alsaucm` and the UCM configuration files. Braun requires Rust 1.88+ with Cargo, rustfmt and Clippy. The viewer needs Wayland client headers, wayland-scanner, wayland-protocols and the TurboJPEG **development** package. For Xperia Video, install GTK 3 and FFmpeg with libx264 and ffprobe. Its simulated camera uses a local Unix socket pair.

```bash
cd "$WORK/phonewave"
devices/pdx234/tests/check
make -C services/camera/braun check

cd "$WORK/denial-apps"
make -C apps/sony-usb check
make -C apps/xperia-video check
```

On the pinned revisions the board checks completed, Braun passed 65 tests, the viewer passed 10 negotiation tests and 15 decoder cases, and the recorder passed 4 tests. The camera inputs are simulated. These checks do not establish that a lens, microphone or USB accessory works on a particular phone.

| Symptom | First thing to check |
| --- | --- |
| Many unrelated devices suddenly have no matching `phone.conf` rules | Run `git -C "$WORK/phonewave" ls-files '*tail-units' '*/tail-units/*'`. A ZIP or tar export lacks the Git index used to collect these files. |
| `turbojpeg.h` missing | Install the development headers and linker files for the host architecture. The shared runtime alone is insufficient. |
| `PermissionError` in `test_slot` | The test needs a local `AF_UNIX` socket pair. Run it as a normal user in a build environment that permits local sockets. |
| ALSA reports no physical card | This test uses a virtual card. Check the exit code and the UCM speaker-gate result before diagnosing the phone. |

## 3. Build the kernel and inspect the device tree

Install a Linux ARM64 kernel build toolchain, including AArch64 GCC and binutils, kmod, zstd, flex, bison, bc, development headers for OpenSSL and libelf, and the usual kernel build dependencies. Install pahole if required by your configuration. See [the kernel build layout](https://github.com/takanashi-tetsuya/linux-perpetua/blob/a9bd7410e2014ff40de48981fc8d0af329cb2725/devices/README).

The default block produces an **inspection build**. To prepare the packaging variant instead, first read step 4 and set `PDX_FW` to an absolute directory containing the three matching GPU files laid out exactly as shown below. Use a fresh output directory for each variant.

```bash
cd "$WORK/linux-perpetua"
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
export OBJ="$WORK/out-pdx234"
mkdir "$OBJ"
devices/config pdx234 "$OBJ"

if [[ -n "${PDX_FW:-}" ]]; then
    fw=(qcom/a740_sqe.fw qcom/gmu_gen70200.bin qcom/sm8550/Sony/yodo/a740_zap.mbn)
    for file in "${fw[@]}"; do
        test -s "$PDX_FW/$file"
    done
    scripts/config --file "$OBJ/.config" \
        --set-str EXTRA_FIRMWARE_DIR "$PDX_FW" \
        --set-str EXTRA_FIRMWARE "${fw[*]}"
    make O="$OBJ" olddefconfig
fi

make O="$OBJ" -j4 Image modules
devices/check pdx234 "$OBJ"
test -s "$OBJ/arch/arm64/boot/Image"
test -s "$OBJ/arch/arm64/boot/dts/qcom/sm8550-sony-xperia-yodo-pdx234.dtb"
```

The board configuration selects the built-in DTB. Check the `Image carries this device tree` result. The separate DTB is useful for inspection. This build does not reproduce the test handset’s embedded initramfs or its additional boot configuration.

## 4. Assemble the kernel release for Phonewave

**Stop here if you do not have the matching Sony files.** For the packaging variant, mirror the three firmware paths from step 3 under `PDX_FW` before compiling. The vendor source for the last file is `firmware/a740_zap.mbn`. Phonewave checks for the Sony-specific destination in the kernel configuration.

Use your own original `stock/boot.img` and `stock/libcammw.so` and a `snapshot/files/vendor/` tree under `$PHONEWAVE_VAULT/pdx234/`. Preserve the paths in the [vendor manifest](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/devices/pdx234/boot/vendor.sha256) and the [DSP manifest](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/devices/pdx234/boot/tail/stock-firmware.sha256). The latter is relative to `vendor/firmware_mnt/image/`. Keep these files and generated images private. A stock firmware partition is still needed for non-cellular hardware even when telephony is off.

From the same kernel checkout, turn the configured build into the [Phonewave release layout](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/devices/README.md#boot-images). Use a new release directory.

```bash
cd "$WORK/linux-perpetua"
grep '^CONFIG_EXTRA_FIRMWARE=' "$OBJ/.config" | grep -F 'qcom/sm8550/Sony/yodo/a740_zap.mbn'
export RELEASE="$WORK/release-pdx234"
mkdir "$RELEASE"
mkdir "$RELEASE/artifacts"
make O="$OBJ" INSTALL_MOD_PATH="$RELEASE/modules-root" INSTALL_MOD_STRIP=1 modules_install
cp "$OBJ/arch/arm64/boot/Image" "$OBJ/System.map" "$OBJ/Module.symvers" "$RELEASE/artifacts/"
cp "$OBJ/arch/arm64/boot/dts/qcom/sm8550-sony-xperia-yodo-pdx234.dtb" "$RELEASE/artifacts/pdx234.dtb"
cp "$OBJ/.config" "$RELEASE/artifacts/kernel.config"
(
    cd "$RELEASE/modules-root"
    find lib -type f -name '*.ko*' -print0 | sort -z | xargs -0 -r sha256sum
) > "$RELEASE/artifacts/modules.sha256"
test -s "$RELEASE/artifacts/modules.sha256"
python3 - <<'PY'
import hashlib, json, os, pathlib, subprocess
r = pathlib.Path(os.environ["RELEASE"])
version = (pathlib.Path(os.environ["OBJ"]) / "include/config/kernel.release").read_text().strip()
assert (r / "modules-root/lib/modules" / version).is_dir()
manifest = dict(device="pdx234", release=version,
                kernel_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted((r / "artifacts").iterdir())})
(r / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
PY
```

## 5. Package the base components on a configured builder

Use an Arch-based Phonewave builder with `makepkg`, an Arch Linux ARM target sysroot, the AArch64 Rust target, cross GCC with static libc, GNU m4, alsatplg, erofs-utils, avbtool and unpack_bootimg. Set `PHONEWAVE_VAULT` and `PHONEWAVE_SYSROOT` to your absolute local paths before running this block. Run as the package builder user.

```bash
cd "$WORK/phonewave"
export PHONEWAVE_KERNEL="$WORK/linux-perpetua"
export PHONEWAVE_CACHE="$WORK/phonewave-cache"
export PHONEWAVE_VAULT="${PHONEWAVE_VAULT:?Set the private vault root}"
export PHONEWAVE_SYSROOT="${PHONEWAVE_SYSROOT:?Set the Arch Linux ARM sysroot}"
test -s "$PHONEWAVE_VAULT/pdx234/stock/boot.img"
test -d "$PHONEWAVE_SYSROOT/usr/lib"
unset PDX234_FEATURES PHONEWAVE_PUBLISHED
image/pack braun alsa-ucm-phonewave
devices/pdx234/boot/build-boot.sh "$RELEASE" "$WORK/base/boot.img"
avbtool verify_image --image "$WORK/base/boot.img"
```

Expected outputs are ARM64 packages in `$PHONEWAVE_CACHE/image/packages/` and a private, unsigned boot image. The builder refuses to overwrite an existing output. An AVB hash check confirms integrity only. It cannot demonstrate bootloader acceptance or that the OS will start.

- **Optional features.** The base block intentionally leaves fingerprint, Dolby and NFC out. For a separate build use the [optional component recipes](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/devices/pdx234/README.md#optional-components), including `PDX234_FEATURES="fingerprint dap nfc"`, the matching dependency revisions, kernel build tree and a new output path. Fingerprint also needs the matching libfprint, fprintd and secure services in the target system.
- **Applications.** Stage both apps for ARM64 with the target libraries, using the [viewer](https://github.com/takanashi-tetsuya/denial-apps/blob/b6be692e7cb969767bf442bb25c5ca2b80d8d0c5/apps/sony-usb/README.md#build) and [recorder](https://github.com/takanashi-tetsuya/denial-apps/blob/b6be692e7cb969767bf442bb25c5ca2b80d8d0c5/apps/xperia-video/README.md) instructions. The host test executable is for your PC. Include the staged files and rebuilt packages in the target root filesystem.
- **Integration boundary.** The earlier integration test used an existing root filesystem, a local initramfs, additional kernel settings and slot-specific boot metadata. RC2 installs a clean root filesystem and uses the same tested RC1 boot image after provisioning. The public packaging path with the shared `init_boot` still needs a first-boot test. Stop at the host artifacts. Do not substitute this boot image for the integrated test build.

## 6. Check an already running integration

Only for a handset that already boots the matching Denial setup. These read-only checks show the running kernel, failed system units and available DRM outputs.

```bash
uname -r
systemctl --failed --no-pager
for status in /sys/class/drm/card*-*/status; do
    if test -r "$status"; then
        printf '%s  ' "$status"
        cat "$status"
    fi
done
```

1. Keep auto-rotation off. Check the internal panel, touch, brightness, power-key wake and scrolling. A connected DRM output alone does not prove 120 Hz.
2. If you already have an enrolled finger, enter your PIN once after boot. Lock, wake and touch the reader. Do not reprovision credentials just to run a check.
3. From the unlocked desktop, fully press the shutter key. Take one main and one ultrawide shot, open both, then test front orientation and telephoto focus separately. The [external camera guide](Xperia-1-V-Denial-EN.md#how-to-use-an-α6700-as-a-video-source) covers the α6700.
4. If an 80% limit was already enabled, confirm the saved setting after a restart. Seeing the setting restored and observing an actual charge cutoff are separate tests.
5. For a useful report, note the exact step that failed and the first relevant error. A short redacted excerpt is enough. Keep raw logs, Sony dumps and credentials private.

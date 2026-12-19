#!/usr/bin/env bash
# RC2 CI. The token is confined to the separate download and publication steps.
set -euo pipefail
umask 022
repo=$(cd "$(dirname "$0")/.." && pwd)
cd "$1"
case "$2" in
  compile)
    sha256sum --strict -c "$repo/release/SHA256SUMS"
    sha256sum --strict -c "$repo/full/INPUTS.sha256"
    mkdir -p kit inputs
    tar --no-same-owner -xf pdx234-rc2-inputs.tar -C inputs
    export PATH="$PWD/inputs:$PATH"
    unzip -q pdx234-20261219-rc1-boot-b.zip boot.img -d kit
    python3 -B "$repo/tools/unpack.py" kit/boot.img inspection
    tar --no-same-owner -xf pdx234-20261219-sources.tar
    cmp sources/sources.lock "$repo/sources.lock"
    bash sources/restore.sh trees
    export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-
    src=$PWD/trees/linux-perpetua
    obj=$PWD/kbuild
    mkdir "$obj"
    cp "$repo/release/kernel.config" "$obj/.config"
    "$src/scripts/config" --file "$obj/.config" \
      --set-str INITRAMFS_SOURCE "$PWD/inspection/inputs/sdp.cpio" \
      --set-str EXTRA_FIRMWARE_DIR "$PWD/inspection/inputs/firmware"
    build() { make -s -j2 -C "$src" O="$obj" LOCALVERSION=-pdx234-p0 "$@"; }
    build olddefconfig
    build qcom/sm8550-sony-xperia-yodo-pdx234.dtb
    cmp "$obj/arch/arm64/boot/dts/qcom/sm8550-sony-xperia-yodo-pdx234.dtb" "$repo/release/pdx234.dtb"
    if [[ $3 == true ]]; then
      build Image modules
      sha256sum "$obj/arch/arm64/boot/Image"
    fi
    # Release only the known, tested kernel and matching drivers.
    python3 -B "$repo/full/build.py" kit inspection inputs/provision.erofs
    mv inputs/packages kit/
    cp "$repo/full/versions.tsv" "$repo/full/PAYLOAD.sha256" kit/
    python3 -B "$repo/full/test_install.py"
    python3 -B "$repo/tools/test_flash.py"
    if [[ ${GITHUB_ACTIONS:-} == true && $PWD == "$RUNNER_TEMP/rc2" ]]; then
      python3 -c "import shutil; [shutil.rmtree(d) for d in ('kbuild','trees','inspection','sources')]"
    fi
    ;;
  package)
    if [[ -n ${OFFLINE_BASE:-} ]]; then
      cp --reflink=auto "$OFFLINE_BASE" base.zip
    else
      curl --proto '=https' --proto-redir '=https' --retry 3 --fail --location --silent --show-error \
      -o base.zip https://packages.denialwm.org/images/denial-mobile-2026.12.06.zip
    fi
    echo '1df32991690296a087b768eefa43de86d39f7f921c34ef14196f2928a92c6666  base.zip' | sha256sum -c -
    unzip -p base.zip denial-mobile-2026.12.06/userdata.img >kit/userdata.img
    unlink base.zip
    (cd kit && sha256sum --strict -c PAYLOAD.sha256)
    mkdir out
    name=pdx234-20261219-rc2-full.zip
    python3 -B "$repo/full/pack.py" kit "$name"
    python3 -m zipfile -t "$name"
    sha256sum "$name" >out/SHA256SUMS
    split -b 1500M -d -a 2 "$name" "out/$name.part"
    test "$(find out -name '*.part*' | wc -l)" -eq 2
    test "$(cat out/*.part* | sha256sum | cut -c1-64)" = "$(cut -c1-64 out/SHA256SUMS)"
    cp "$repo/full/archive/INSTALL.md" "$repo/full/"{PAYLOAD.sha256,versions.tsv} out/
    (cd out && sha256sum *.part* INSTALL.md PAYLOAD.sha256 versions.tsv >PARTS.sha256)
    ;;
  *) exit 2 ;;
esac

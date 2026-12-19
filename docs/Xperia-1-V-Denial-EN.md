# [DEV][pdx234] Sony Xperia 1 V running native Linux | Denial 0.7.5 on Arch Linux ARM | RC2

**19 December 2026** · [Local 1 installer](../local/README.md) · [Installation](#installing-rc2-from-sony-android) · [Known issues](#known-issues) · [Source and builds](Build-and-test.md)

> **Experimental. Installing wipes both slots’ shared user data.** Calls, SMS, mobile data, VoLTE and GNSS are unavailable. Keep another phone for emergency calls and navigation. Leave system auto-rotation off because it can freeze the phone.

I started this port as a computer science student to learn how phone drivers work. One of my first tests got as far as the SONY logo. Now I can press the shutter button on an unlocked Xperia, open Denial’s Camera and move the telephoto lens through its **3.54× to 5.21× optical zoom range**. I can also connect my α6700 and use the phone as a field monitor.

This unofficial port boots Linux directly. [Denial](https://github.com/denialwm/denial) provides the Wayland desktop on Arch Linux ARM. Some hardware depends on Sony firmware that remains on the phone. Local 1 assembles the same RC2 images on your PC using files from your phone or its matching Sony firmware. The old full downloads have been retired.

**What changed in RC2?** I tested a clean install from a running Sony Android system all the way to Denial’s language screen. It took about 8½ minutes from confirmation to the final reboot. I verified touch navigation and B-slot success. This was one previously modified handset. The camera, audio and fingerprint results come from earlier tests.

| Test setup | Details |
| --- | --- |
| Phone | Sony Xperia 1 V, XQ-DQ72, 512 GB, pdx234, Snapdragon 8 Gen 2 |
| Starting system | Sony Android 15, Customized TW 67.2.A.3.178, slot A, unlocked bootloader, previously modified B |
| Installed system | Denial 0.7.5, Arch Linux ARM, Linux `7.3.7-pdx234-p0` |
| PC | Linux, Android SDK Platform-Tools 37.0.1 |

## Installing RC2 from Sony Android

**Back up the phone elsewhere and check that the backup opens. This replaces `boot_b` and overwrites `userdata` shared by A and B.** Android apps, photos, accounts, files and fingerprint settings will be lost. The installer makes no backup. Selecting A later cannot recover the data. There is no need to factory-reset the phone before starting from a working Android installation.

### 1. Check your starting point

I tested one **unlocked XQ-DQ72, 512 GB, Customized TW, Android 15 build `67.2.A.3.178`**. Sony Android was running on slot A. Its kernel had been rooted. The installer used ordinary authorized USB debugging and never requested root.

**Slot B retained boot partitions from a previous LineageOS installation and had already run Denial.** The installer keeps the other B-slot boot partitions in place. I have not validated a phone with untouched Sony firmware on both slots. If you cannot establish that your B-slot boot chain is compatible, stop after the read-only checks. Do not install LineageOS just to reproduce my setup.

- Start with Android fully booted on A and no pending OTA update or snapshot merge. If you are on B, stop. The installer cannot verify the region, OTA state or contents of the other boot partitions.
- The bootloader must already be unlocked. Read [Sony’s unlocking guide](https://opendevices.sony.net/aosp-on-xperia-open-devices/get-started/unlock-bootloader) first. Unlocking has its own data loss and device risks. Keep the bootloader unlocked while custom images are installed.
- Use Linux with Python 3.10+, curl, e2fsprogs (debugfs), mkfs.erofs and liblz4. Tested with erofs-utils 1.9.4 and liblz4 1.10.0. A different compression result stops the installer. Install [Android Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and check USB access for ADB and both Fastboot modes. Have 10 GiB free in your cache directory in addition to any Sony files. Charge to at least 60%, connect only this phone, and keep the PC awake.

### 2. Get the script

Download and extract [Local 1 source](https://github.com/takanashi-tetsuya/denial-pdx234/archive/refs/tags/v2026.12.19-local1.zip). Enable USB debugging on Android and authorize this PC. Open a terminal in the directory containing install.sh. The script downloads the 453 MB component bundle and the 2.38 GB official Denial image. Never flash either ZIP.

### 3. Run the local installer

```sh
./install.sh
```

Use `sh install.sh` if your archive tool dropped the executable bit. The script reads 45 specific system files over ADB without requesting root. If files are inaccessible, enter the directory containing your own matching Sony firmware when prompted. You can also put these files in a folder named `stock` next to the script beforehand.

```text
super_X-FLASH-ALL-25B1.sin
modem_X-FLASH-ALL-25B1.sin
bluetooth_X-FLASH-ALL-25B1.sin
```

For a rehearsal, use `./install.sh --check` instead. To test with no phone, use `./install.sh --verify-only --stock /path/to/firmware`. I reproduced all 48 RC2 payload hashes using the three Sony files. I have not repeated the physical wipe with this wrapper. The hardware times below exclude downloading and assembly.

### 4. Confirm the wipe

Read the warning. To proceed, type `ERASE XQ-DQ72 USERDATA` at the prompt. Pressing Enter without that phrase cancels before reboot. Do not pre-wipe, change slots, hold a volume key or manually enter Fastboot during installation. If Sony explicitly asks you to press Power to continue, press it briefly once. Otherwise let the installer handle the reboots.

| Elapsed in my run | What happened |
| --- | --- |
| 0:00–0:31 | Android rebooted into Sony Fastboot. The script checked the layout, wrote `installer.img` to `boot_b`, selected B and entered Phonewave rescue. |
| 0:31–6:37 | Rescue wrote the Linux root to `userdata`. The terminal was quiet for about six minutes before `5/5 sparse writes acknowledged` appeared. Keep USB connected. |
| 6:37–7:32 | The PC sent all packages up to `Packages 43/43`. |
| 7:32–8:23 | The script installed `provision.img` on B. The phone checked and installed packages, linked the audio profile, set the 80% charging preference and returned to hardware Fastboot automatically. |
| 8:23–8:27 | The script wrote the final `boot.img` to B and rebooted. Wait for Denial’s language screen. |

Those are timestamps from one run. A temporarily black screen can be normal. **Never force the provisioning stage back to Fastboot.** The host uses that automatic return as its signal to proceed. The rescue stage is the only place where this installer writes `userdata`. Do not run `fastboot flash userdata` in Sony Fastboot.

### 5. Confirm the installation

At the language screen I selected an option, advanced one page and went back. Check that your taps register in both directions. In Sony Fastboot I then read `current-slot: b`, `slot-successful:a: yes` and `slot-successful:b: yes`. After a normal reboot, the phone identified itself again as `7.3.7-pdx234-p0` over USB.

Complete setup on the phone. Leave system auto-rotation off. After at least a minute, you can check the system in a **terminal on the phone**.

```bash
uname -r
pacman -Q denial denial-flutter-engine phonewave-system
systemctl --failed --no-pager
sudo slot-success status
```

Expect kernel `7.3.7-pdx234-p0`, Denial `0.7.5-1`, engine `1:0.7.5-1` and Phonewave `2026.12.17.r56-2`. Check that B is marked successful before repeated reboots. I did not create a new account or repeat the hardware tests below during this clean-install run. The build has no development USB diagnostic login.

### If something stops

- **Before any write**, resolve the reported mismatch. An unauthorized device needs the Android USB debugging prompt. A wrong model, slot or partition layout is a reason to stop.
- **After the first write**, keep the last terminal output and identify the current mode. Do not blindly rerun the installer, resend packages, or flash the next image by hand. If the final boot stays in rescue or B is unconfirmed, stop cycling power.
- **Returning to Android** is possible only if you have a known-good A slot. With the phone powered off, hold Volume Up while connecting USB. In Sony hardware Fastboot, check `fastboot devices`, `fastboot getvar current-slot` and `fastboot getvar slot-successful:a`. Confirm the original device, a successful A and no pending update. With only that phone connected, `fastboot set_active a` followed by `fastboot reboot` selects Android. Recovery may require another factory reset. If you are unsure about A, stop and obtain a recovery plan for your exact variant.

[Installation report](https://github.com/takanashi-tetsuya/denial-pdx234/blob/main/full/TEST.md) · [Installer source](https://github.com/takanashi-tetsuya/denial-pdx234/blob/main/full/install.py) · [Developer build guide](Build-and-test.md)

## Hardware results from the earlier integration build

- **Display and touch.** The ANA6707 OLED runs at 1644 × 3840 over two four-lane DSI links with DSC. I measured approximately 120.2 Hz across 64 samples. That measures panel timing. An app can still render at a lower frame rate.
- **Fingerprint unlock.** I unlocked the phone with the ET617 reader in the power button. Enter your PIN or password once after boot. For subsequent unlocks, wake the screen and touch the reader. Fingerprint-only wake from screen off is still missing.
- **Cameras.** Braun, Denial’s camera service, found all four sensors. I captured and decoded a 3000 × 4000 JPEG from the main camera and a 3024 × 4032 JPEG from the ultrawide in memory. The front and telephoto sensors were detected, but I did not repeat those two capture tests on this build.
- **Power and networking.** The saved 80% limit survived a reboot. Slot B was marked successful. Wi-Fi passed an HTTPS request, and USB networking remained available. BlueZ brought up the Bluetooth controller.
- **Media and sensors.** Both speaker protection checks passed with muted playback. The recording input switched to the video profile and back. Hardware decoding passed short tests at 1080p and 4K for H.264, HEVC, VP9 and AV1. H.264 encoding passed a decode check. Accelerometer, gyroscope, heading and ambient light events arrived.

## What I tested on earlier builds

These results are useful if you are working on a particular driver. I haven't repeated every accessory and listening test after rebuilding the three projects together.

| Feature | Result on this handset |
| --- | --- |
| Camera and physical shutter | Full press opened Camera from an unlocked session. Main IMX888 and ultrawide IMX563 supported tap focus and 16-frame still processing. IMX650 moved through 3.54×–5.21× in both directions. Front IMX663 preview and new photos were upright. |
| External camera | Sony α6700 live preview at 720p30, 1080p30/60 and 4K15/30. The 4K modes feed a 1920 × 1080 preview. The viewer does not record. |
| USB-C display and hub | 4K60 DisplayPort picture with the plug in either orientation. The α6700 also streamed through a UGREEN USB 3 hub. |
| Charging and sleep | USB PD PPS input peaked at 25.03 W in a 29–40% charging run. Automatic cutoff at 80% was verified separately. Timed suspend and power-key wake on battery worked. |
| Sound | Both speakers played independently and together. The optional Dolby speaker path processed audio. Three microphone paths were tested with tones. The 3.5 mm jack detected insertion and removal. |
| Bluetooth, NFC and fingerprint | Android phone pairing survived reboot. A physical Suica was detected and removed, including a detection after resume. This checks NFC-F presence only. Fingerprint enrolment survived reboot and an unenrolled finger was rejected. |

## Known issues

**The modem is the biggest blocker.** During bring-up, MPSS could register with the network, then stop answering around 312 seconds after boot. Even a successful initial IMS registration did not last. RC2 keeps the modem offline even though the package list includes radio software. An uptime longer than five minutes with the modem off tells us nothing about modem stability.

**Leave system auto-rotation off.** I reproduced a freeze halfway through rotation with the USB camera disconnected. The external viewfinder has a separate rotate gesture that works with system rotation disabled.

**Early boot display.** A small rectangle of random colours sometimes appears next to the SONY logo before Linux takes over. It disappears on the desktop. I have not established the cause or observed any lasting display problem.

**Recording and audio.** Xperia Video is a separate prototype for the internal cameras. One of 15 additional synthetic clips contained 59 of 60 expected frames. Real-world recording and A/V sync still need testing. The RC2 audio profile needs a listening test and a live microphone recording.

**Still open.** Wireless charging, microSD and USB disk I/O, Ethernet traffic, DisplayPort audio, headset audio and buttons, extended battery drain and long 120 Hz sessions. NFC payments and the Sony Android apps Photo Pro, Video Pro and Cinema Pro are outside this port.

## Source code and build notes

During integration, one unexpected battery reading affected boot confirmation. The phone reported charge thresholds of `0/80`. The restore service expected `75/80` and failed, leaving slot B unconfirmed. On this driver a zero start threshold means the cutoff minus five points. Accepting that readback fixed the service and allowed the slot to be marked successful.

The three PRs cover different parts of the port. The links below also point to the exact source snapshots so changes to a PR won't silently change the instructions.

1. **[linux-perpetua #142](https://github.com/denialwm/linux-perpetua/pull/142)** — [kernel source](https://github.com/takanashi-tetsuya/linux-perpetua/tree/a9bd7410e2014ff40de48981fc8d0af329cb2725), [device tree](https://github.com/takanashi-tetsuya/linux-perpetua/blob/a9bd7410e2014ff40de48981fc8d0af329cb2725/arch/arm64/boot/dts/qcom/sm8550-sony-xperia-yodo-pdx234.dts), [device configuration](https://github.com/takanashi-tetsuya/linux-perpetua/blob/a9bd7410e2014ff40de48981fc8d0af329cb2725/devices/pdx234/kernel.config) and [hardware notes](https://github.com/takanashi-tetsuya/linux-perpetua/blob/a9bd7410e2014ff40de48981fc8d0af329cb2725/devices/pdx234/README.md).
2. **[Phonewave #85](https://github.com/denialwm/phonewave/pull/85)** — [board setup and private input requirements](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/devices/pdx234/README.md), [detailed test matrix](https://github.com/takanashi-tetsuya/phonewave/blob/b30e3d7be380b6be2dded87c4b12a4e08127413f/FEATURES.md#pdx234-sony-xperia-1-v-sm8550), camera service, audio, charging policy and optional fingerprint, Dolby and NFC components.
3. **[denial-apps #15](https://github.com/denialwm/denial-apps/pull/15)** — [Sony USB Viewfinder](https://github.com/takanashi-tetsuya/denial-apps/blob/b6be692e7cb969767bf442bb25c5ca2b80d8d0c5/apps/sony-usb/README.md) for external UVC cameras and [Xperia Video](https://github.com/takanashi-tetsuya/denial-apps/blob/b6be692e7cb969767bf442bb25c5ca2b80d8d0c5/apps/xperia-video/README.md) for internal cameras.

## How to use an α6700 as a video source

If your Denial setup already includes the viewer and UVC support, this is the quickest way to check the USB path.

1. Disable system auto-rotation on the Xperia, unlock it and keep the screen awake.
2. On the α6700, go to **Setup → USB → USB Connection Mode** and select **USB Streaming**. Under **Network → Streaming → USB Streaming**, start with **720p30**. [Sony’s menu guide](https://helpguide.sony.net/ilc/2320/v1/en/contents/211h_usb_streaming.html) covers the camera settings.
3. Connect the camera directly to the Xperia or through a USB 3 hub with the Xperia as host. For 1080p and 4K use a 5 Gbit/s or faster data path throughout, including the cable and the hub port.
4. **Standby** on the camera is expected here. Launch **Sony USB Viewfinder** on the Xperia. The camera should switch to **Output**. Pan the camera to check that the picture updates.
5. Tap the centre to rotate the preview by 90°. Tap the top edge to close it. To try another mode, close the app, change the camera setting and reopen the app. Locking the phone also ends the session.

If the camera stays on Standby, check that the viewer has opened and the phone can see a UVC capture device. If it says Output but the screen stays black, report that separately. Those symptoms occurred at different stages of development.

## Where help would be useful

I would especially like to hear from anyone who has debugged **MPSS on SM8550**. On a working port, what happens to GLINK traffic and IPCC interrupt counts between minutes four and six after boot? A short comparison with the same firmware and power state would be more useful than another screenshot of initial network registration.

For reports, include your exact model, Sony firmware, three source revisions, enabled optional features, the steps you followed and what happened. If a failure is time-dependent, include uptime and whether USB was connected. Please remove serial numbers, account details, network identifiers and any SIM or biometric data from log excerpts.

Thanks to the Denial, Phonewave and linux-perpetua maintainers, the upstream Linux Qualcomm and Xperia developers, Marijn Suijten for the [Sony panel work](https://patchew.org/linux/20251222-drm-panels-sony-v2-0-82a87465d163%40somainline.org/), and Sony’s open-source contributors. I used Codex during development, testing and documentation.

# iOS 7.1.2 on an iPhone 6 (n61ap, A8): process log

Status on 2026-12-28: everything is built on the Mac. iOS 7.1.2 is installed on the phone. **It works: on the fifth boot iOS 7.1.2 reached Setup and the home screen, and touch works.** The fix for the borders and the wallpapers works too: Settings fills the screen and the wallpapers are there (sixth boot, 09:02:36). Safari, Mail, Weather, Notes, Reminders and Calculator work since the seventh boot. The camera works since the ninth boot, with known quirks. **Wi-Fi works since the tenth boot (13:17).** **Safari and the App Store load since the twelfth boot (13:56)**; before that, every web request waited for a frozen system service, see "Web requests time out". Maps, Weather and Stocks open but show no data.

## What was borrowed
| Source | Used for |
|---|---|
| Skeuse (iPhone SE, iOS 6/7 on a 10.2.1 kernel) | The approach: old 32-bit userland on a newer 64-bit kernel. Also its cache patch sites (marked `[S]` in `tools/patch_cache7_a8.py`) and overlay ideas |
| refract (newer iOS on A8) | Reference for the A8 boot route: gaster, then iBSS, then iBEC |
| bobikA8 (already on this Mac) | iOS 8.4.1 kernel, loaders and device tree that already ran on this phone, plus SSH ramdisk parts and tools |

## Decisions
1. **First plan: iOS 10.2.1 kernel, as Skeuse does. Dropped.** Skeuse's kernel patch is made for A9 with 16K pages; the iPhone 6 kernel uses 4K pages. Skeuse's own porting tool reported 43 of 43 patches placed, but my check found one 12 KB block and one AppleSPU patch in the wrong place. That output (`build/kernel/skeuse-kernel-ios7-n61.auto.delta`) must not be used.
2. **Current plan: iOS 8.4.1 kernel.** It has 4K pages, the same HFS+ disk layout, a boot chain that already works on this phone, and an interface close to iOS 7's.

## Changes made
- **Kernel, 4 bytes:** the 32-bit shared region base moves from 0x20000000 to 0x2c000000, where iOS 7's system cache lives.
- **System cache, 37 patches:** five call translators, a key store stand-in, screen-size fixes, one renumbered display call, board identity and sandbox stubs. The stale page hashes were refreshed.
  - `posix_spawn` attributes grow from 0x50 to 0x60 bytes.
  - The display swap request grows from 312 to 336 bytes (it was 332 until the second boot, which was wrong).
  - The "default framebuffer" call gets the two inputs the 8.4.1 kernel wants.
  - The brightness correction call moves from number 49 to 50.
  - Worker thread classes and requests are translated in both directions.
- **System files:** iPhone 6 touch, Wi-Fi, audio and motion firmware from 8.4.1; software drawing (there is no iOS 7 driver for the A8 GPU); cellular, software update and erase services parked in `/System/Library/Disabled7`.
- **Not included:** Skeuse's patch that makes lockdownd always report "Activated".

## Checks so far
| Check | Result |
|---|---|
| Firmware and ramdisk source hashes | match |
| Kernel differs from the original by exactly 4 bytes | pass |
| Three translators in an ARM emulator (`tools/test_caves.py`, `tools/test_wq.py`) | pass |
| Archive owners and modes against the original image | 0 mismatches; only the 5 parked service files are absent from their usual place |
| Erase script without its flag | refuses |
| Control boot of the installed iOS 8.4.1 through these boot files (`device/0-control-boot-ios8.sh`) | pass: the phone reports 8.4.1, 12H321, over USB |
| SSH ramdisk, iOS 12.0 version | **failed**: all files sent, SSH never answered; the phone was found back in DFU mode about 100 s later (cause unknown) |
| SSH ramdisk, iOS 8.4.1 version | pass on the second build; the first never appeared over USB |
| iOS 7 system and data partitions | copied; the system cache matches byte for byte; `fsck_hfs` is clean on both |
| First iOS 7 boot (2026-12-28, 01:02) | loaders and kernel accepted; no USB device for over a minute and no restart into recovery. The screen shows iOS 7's `launchd` starting, both disks checked and mounted, and the touchscreen firmware loading. Then no more output. USB never gets a device configuration. Next: read the logs |

## Ramdisk notes (2026-12-28)
- The user confirmed erasing the phone. The erase has **not** been run: it needs a working ramdisk first.
- The iOS 12.0 ramdisk was replaced by bobikA8's iOS 8.4.1 restore ramdisk, which uses the same kernel and storage driver as the installed system. SSH tools were added, plus `libiconv.2` and `libcharset.1` from the iOS 12 ramdisk.
- `nand-enable-reformat=1` was removed from the restore iBEC's boot arguments, so a boot attempt cannot reformat the storage.
- The Mac's USB log did not show why the phone went quiet. The phone's screen showed only a small grey cursor.
- Found and fixed before the third attempt (which of these caused the hang is not known yet):
  - The tool pack had replaced iOS 8.4.1's `launchctl`, `cat` and `sed` with newer ones. The stock versions are kept now.
  - `libiconv.2` and `libcharset.1` had SHA-256 signatures only; iOS 8 needs SHA-1. Both were re-signed with both types.
  - The ramdisk had been enlarged from 60 MB to 85 MB. It is back to the original size.
  - `serial=3` sent all boot text to a debug cable. Removed, so text should appear on the screen.

- **Third attempt: pass.** SSH came up 7 seconds after the kernel started (8.4.1 kernel, iPhone7,2). System partition 3.03 GB, data partition 12.8 GB, plus a 10 MB "Baseband Data" partition that the install leaves alone.
- The phone holds 2 photos and a music library (2,719 files, about 3.8 GB of media in all). They cannot be copied from the ramdisk: reading any protected file hangs, because the phone's keys are locked. The install script's own backup step was removed for the same reason.

- The user confirmed again that nothing on the phone matters and that it is backed up on another Mac. **Both partitions were then formatted.** The data partition's old mount stayed stuck in the kernel (left over from the hung reads), so it will be formatted again and filled after a fresh ramdisk boot; the system partition was filled in this session.

## First iOS 7 boot: what went wrong
- **Seen:** `launchd` and a few services started, then everything went silent within one second. No crash messages. The system logger never wrote a line.
- **Cause (shown by running the kernel's own code in an emulator):** iOS 7 asks the kernel for worker threads with a priority of 0 to 3 and an "extra thread" flag in bit 16. The 8.4.1 kernel expects a class flag in bits 8 to 13 and the extra flag in bit 31. It read every iOS 7 request as "default, normal". 7 of the 8 request types got a thread for the wrong queue, so their work was never done.
- **My mistake:** I had ported only the kernel-to-iOS half of Skeuse's translation. The other half is in Skeuse's iOS 6 patcher; its iOS 7 patcher uses a different workaround (draining all queues).
- **Fix:** a second translator in `_pthread_workqueue_addthreads_np` (38 bytes at 0x38267640). Round trip in `tools/test_requests.py`: 7 of 8 wrong before, 8 of 8 right after.
- Whether this is the only problem is not known until the next boot.

## Known risks
- The order of the four edge-blend values in the display request is not proven. The kernel does read each as two 16-bit halves, which is what the translator writes.
- Keybag and Secure Enclave behaviour with iOS 7's keybagd, code-signing checks on iOS 7 programs, and screen layout at 750x1334 are all unknown until first boot.

## Running it
**Normal use:** `Start iPhone 6/Start iPhone 6.command` (made by `startkit/make_kit.sh`) starts the phone from DFU without any other files. Tested with stand-ins for the USB tools: it sends the same files in the same order as `device/3-boot-ios7.sh`. Not yet used on the real phone.

Every boot is tethered: the phone has to be put in DFU mode and booted from this Mac.
1. `device/0-control-boot-ios8.sh`: boots the existing iOS 8.4.1 through these boot files. Changes nothing.
2. `device/1-boot-ramdisk.sh`: SSH ramdisk, lists the disks. Changes nothing.
3. `device/2a-system.sh`: copies iOS 7.1.2 onto a freshly formatted system partition and checks it.
4. `device/2b-data.sh --erase-this-iphone`: **erases the data partition** and fills it.
5. `device/3-boot-ios7.sh`: boots iOS 7. `device/6-boot-and-watch.sh` does the same and records the USB state afterwards.
6. `device/4-pull-logs.sh`: from the ramdisk, copies logs back to the Mac.
7. `device/8-ramdisk-and-update.sh`: from DFU, starts the ramdisk and writes a changed system cache to the phone.

`device/5-finish-and-boot.sh --erase-this-iphone` chains steps 2, 4 and 5 (it needs DFU mode twice).

Way back: bobikA8's `downgrade` command (iOS 8.4.1), or a normal restore to iOS 12.5.8 while Apple still signs it.

## Second iOS 7 boot: the display never appears
- **Seen:** this time the system came up much further. The logs show all the main services running: lockdownd, mediaserverd, wifid, configd, locationd, and backboardd (the graphics/UI server). But the screen stays on the verbose-boot text and no UI is drawn. `backboardd` is killed and relaunched by the watchdog every two minutes because it never finishes starting.
- **The decisive log line (from the kernel itself):**
  ```
  kernel: CLCDTransaction size mismatch.  Returning error 0xE00002BC.
  backboardd: CADisplayIOMFB: swap_end returned error e00002bc
  ```
  (0xE00002BC = the generic "error" return.) On later relaunches a second message appears: `IOMobileFramebuffer::swap_submit: trying to display default transaction when default framebuffer has not been allocated` — a knock-on effect once the first swap has failed.
- **What it means:** the kernel rejects backboardd's screen update because it has the wrong size.
- **Also seen:** `libMobileGestalt ... screen parameters are unexpected: MGScreenClass750x1334x2x326`. iOS 7 does not know this screen. Nothing shows that it causes the failure.

## Why the display failed: my translator was 4 bytes short
**Correction.** An earlier version of this section said that the kernel expects 332 bytes, that backboardd takes a path my translator does not sit on, and that the translation had to move into the kernel. All three were wrong. No kernel change is needed.

- The kernel's check is at 0xffffff8002b94160: `cmp w21, #0x150`. It accepts exactly **336** bytes. Apple's own arm64 iOS 8.4.1 library sends 336.
- My translator **was** being used. It sent 332, so the kernel refused it.
- **Where 332 came from:** I copied it from iOS 8.4.1's 32-bit library. The structure starts with 64-bit timestamps, so 64-bit code pads it to 336. On a stock iPhone 6 the 64-bit library does the submitting, which is probably why Apple's 32-bit size never caused trouble.
- The kernel reads nothing in the last 4 bytes, so they are sent as zero.
- The "default framebuffer has not been allocated" message appears when the watchdog kills backboardd. It is a side effect.

### Two more mismatches, found by comparing every iOS 7 display call with the kernel's call table
| Call | iOS 7 | 8.4.1 kernel | Fix |
|---|---|---|---|
| 3, default framebuffer | no inputs | 2 inputs (width, height); 0 means "use the panel's size" | small shim passes 0, 0 |
| 49, brightness correction | 1 input | 49 is now "set display size"; brightness correction is 50 | number changed to 50 |

Neither is known to have caused a visible failure. Calls 1, 2, 45 and 46 are only reserved numbers in this kernel; iOS 7 ignores the results of 45 and 46. The screen-refresh callback was checked too: the kernel sends six 32-bit words and iOS 7 reads six. No change needed. The surface library's kernel calls match iOS 8.4.1's, apart from two functions where the comparison covers extra code; those were not looked into.

### Tests (`tools/test_display.py`)
The cache's own code runs in an ARM emulator up to the kernel call. The size that arrives then goes through the real kernel check in an ARM64 emulator.

| Cache | Size sent | Kernel check |
|---|---|---|
| Original iOS 7.1.2 | 312 | size mismatch |
| Build used for the second boot | 332 | size mismatch (same as on the phone) |
| New build | 336 | accepted |

The new cache differs from the previous one in 4 blocks of 4 KB: three with the changes above and one with their page hashes. The older translator tests still pass.

**Not known yet:** whether iOS 7 draws its interface after this. The tests cover the size check, not what the display hardware does with the update.

### Installing it (2026-12-28, 08:18)
- The ramdisk would not mount the system partition (`Invalid argument`). Holding the buttons for DFU cuts iOS 7 off without unmounting, and this partition has no journal, so the kernel refuses it until it is marked clean. `fsck_hfs -y` fixed that; it reported the volume as OK. Scripts 4 and 8 now do this first.
- The same refusal was already in the last log pull (`logs/device/pull-012052/mounts.txt`), where I missed it. The data partition is journaled and was not affected.
- Four 4 KB blocks were written. The first read-back check failed because SSH refused a login. The repeated check compared the whole file: identical. Both partitions check out clean.

## Third iOS 7 boot (2026-12-28, 08:20)
- Loaders and kernel accepted; the kernel was started at 08:20:51.
- About two minutes later the Mac still saw no USB device from the phone. The first two boots looked the same from the Mac, so this says nothing about the display fix.
- **On the screen (user's photo):** the boot text turned into unreadable, slanted, repeated lines. About a minute later the screen was black.
- **What that suggests, not proven yet:** something changed how the display reads its image, which did not happen in the first two boots. Slanted, repeated text is what the text console's memory looks like when it is read with the wrong row length or pixel format. Whether the black screen is iOS 7 drawing black, a crash, or the backlight being off is not known.
- The user also reported that the backlight was on while the picture was black.
- **Logs (`logs/device/pull-082711`): the size fix works.** "CLCDTransaction size mismatch", "swap_end returned error" and "default framebuffer has not been allocated" no longer appear at all.
- **There is a second problem.** backboardd logs its normal startup for about one second, then nothing. The watchdog kills it after about 130 s, twice, and then gives up. The second boot stopped at the same point, so this hang was probably there before the size fix too.
- iOS 7's own stack reports do not help: they end with "unrecognized magic value 0xb", because iOS 7 cannot read the 8.4.1 kernel's format.

## Finding the hang: a stack sampler (2026-12-28, 08:32)
- `tools/sampler/` is a small armv7 program started by launchd. At 15, 30, 60, 100 and 170 seconds it writes the stacks of backboardd and SpringBoard to `/var/log/sampler.txt`; at 30 seconds it covers every process. It only reads.
- Checks: every function it uses exists in iOS 7's libraries; an emulator run gives the expected output. The check found one bug that would have crashed it on the phone: Xcode's linker left the Thumb bit out of the program's start address.
- Installed with `device/9-install-sampler.sh` (`--remove` takes it off). Both files were read back and match; both partitions check out clean.
- It worked on the fourth boot (08:34): five rounds, 56 to 61 processes each.

## What backboardd was waiting for (fourth boot, `logs/device/pull-084046`)
Each one waits for the next:
1. **SpringBoard** (home screen) waits for backboardd to check it in.
2. **backboardd** asks `lsd` for the list of installed apps. Its display threads are idle and healthy.
3. **lsd** asks `installd`.
4. **installd** asks for the passcode lock state, which opens **AppleKeyStore** in the kernel. That call never returns.

keybagd, securityd, wifid, locationd, profiled, imagent and others were stuck on the same thing. This may also explain why Wi-Fi and USB do not work; not checked yet.

**Why it never returns:** AppleKeyStore needs the Secure Enclave, whose firmware is loaded after startup by a program (`seputil` on iOS 8). iOS 7 has no such program. Skeuse's notes describe the same symptom.

**Why the firmware is not simply loaded:** it must be signed for this phone. The signed copy was on the system partition that iOS 7 replaced, and I found no copy on this Mac. Skeuse did load its firmware under iOS 7, but the key store still never answered.

## Key store stand-in (2026-12-28, 08:45)
- Follows Skeuse's approach and answers, but sits in the system cache (IOKit's `IOServiceOpen` and `IOConnectCallMethod`) instead of being injected into every service. Code: `tools/keystore_standin.c`.
- It answers "no passcode set", passes keys through, and refuses everything else. All other drivers go to the kernel as before.
- **Security: there is no encryption behind it.** Passwords and keys saved on this iOS 7 are stored effectively unprotected. Passcode and Touch ID will not work.
- **keybagd is parked** (`device/10-park-service.sh`). Without a key bag it reboots the phone into recovery mode. Before, it was stuck and never got that far.
- Tests (`tools/test_keystore.py`): iOS 7's own lock-state function hangs with the previous cache and returns "no passcode" with the new one; 10 further checks pass. The earlier translator and display tests still pass.
- One build failed because the compiled code referred to data outside itself; the patcher refused it. `tools/build_cache.sh` now replaces the old cache only if every step works.
- Installed: three 4 KB blocks written, whole file compared, both partitions check out clean.
- Fifth boot started 08:46:49. After about 95 seconds the Mac still saw no USB device from the phone, as on every boot so far. The user reports that Setup ran through without trouble and the home screen works.

## After the first working boot (2026-12-28, 08:52)
**Reported by the user:** the home screen and Phone fill the screen; Settings and Setup are small with borders; animations are slow; the wallpaper is black and Settings lists none.

**Borders: cause found, fix built.**
- iOS 7 marks an app as "old 3.5-inch" unless it finds a launch image for the current screen size. On this screen it looks for `-375w-667h`; iOS 7 only ships `-568h`.
- Apps that provide views to other apps skip that check. Of 17 apps checked only Phone has that permission, which matches what the user saw.
- Fix: SpringBoard and UIKit now always ask for `-568h`, and Photos treats 750x1334 as a tall screen. Six small changes in the system cache.
- Test: `tools/test_fullscreen.py` runs the real iOS 7 code: `-375w-667h` before, `-568h` after.
- Setup has no launch image at all, so it probably keeps its borders. Some apps may look odd, because they were designed for 568 points.

**Slow animations: expected.** iOS 7 has no driver for the A8 graphics chip, so the processor draws everything. Skeuse solved this on the A9 with a large set of extra 64-bit graphics files. That would be a separate project here.

**Black wallpaper: cause found.** iOS 7 builds the default file name as `default` plus the same screen-size suffix, so it looked for `default-375w-667h` instead of `default-568h`. The border fix covers this too.

**Empty wallpaper list in Settings: not explained.** All 33 pictures are on the phone and in its photo database with correct paths. Check again after the next boot.

**Installed 09:01:** six 4 KB blocks written, whole file compared, both partitions check out clean. Sixth boot started 09:02:36.
- **Result, reported by the user: scaling works everywhere they looked, all wallpapers are listed, and the default one shows by itself.**

### Wi-Fi: why the driver refuses iOS 7
- The iOS 8 driver only accepts a client with the entitlement `com.apple.wlan.userclient` (checked in the kernel at 0xffffff800296a3b8). iOS 7's `wifiFirmwareLoader` has none.
- The permission alone is probably not enough. The iOS 8 loader hands over four files: firmware, NVRAM, regulatory and transmit limits. The iOS 7 loader only knows the first two.
- iOS 8's own loader cannot be used, because it is 64-bit and iOS 7 here only has the 32-bit libraries.
- Message sizes differ too. Both use the same three calls (0 = open, 2 = prepare, 3 = complete), but prepare takes 48 bytes and returns 88 on iOS 8, against 8 and 36 on iOS 7.
- The fix is described under "Wi-Fi fix" below.

### Other findings in the logs (`logs/device/pull-085918`)
- **Wi-Fi does not work.** `wifiFirmwareLoader` finds the Wi-Fi driver, but the driver refuses its connection (`newUserClient: new initWithTask fail`). It retries every 10 seconds. BlueTool (Bluetooth) also reports missing firmware.
- **Camera crashes at startup** (11 times), in `-[PLCameraController _setupCamera]`. The iOS 7 camera plug-in for this chip is missing; Skeuse had to write one.
- **SpringBoard contacts the parked cellular service about once a second** and logs each failure. Extra load, but small.
- **backboardd uses most of the processor time**, which fits drawing without the graphics chip.

## Crashing apps
Three separate causes, found in the logs of the fifth boot:

| Apps | Cause | Fix | State |
|---|---|---|---|
| Safari, Mail, Weather, Calculator and 8 more programs | The kernel kills them at launch: `container path not properly rooted`. iOS 8 keeps app data in `/private/var/mobile/Containers/Data/...`; iOS 7's path is shorter and fails a length check. | Re-signed without `container-required`, with `no-container` and `platform-application` (`tools/resign_container_apps.py`) | **works** (seventh boot) |
| Reminders, Notes | CoreImage uses a graphics driver that does not exist here and crashes in `CI::GLESContext::init` | CoreImage always draws in software (4 bytes in the cache) | **works** (seventh boot) |
| Camera | iOS 7's camera plug-in for this chip is missing, so there is no camera to find | Port Skeuse's plug-in (below) | **works** (ninth boot), with known quirks |

- Skeuse uses the same re-signing idea. `platform-application` is my addition: this kernel ignores `no-container` without it, and Weather and seven others lack it.
- **Trade-off: these 12 programs, Safari included, now run without a sandbox.** A malicious web page would have an easier time on this phone.
- `tools/test_container.py` runs the kernel's own check: all 12 originals are killed, all 12 new ones start.
- `tools/test_coreimage.py`: the old cache asks for the graphics chip, the new one for software drawing.

- **Seventh boot (09:17 to 09:33): no program was killed at launch and no app crashed.** Safari, Mail, Weather, Notes, Reminders and Calculator all started; Safari ran for minutes. Only `backupd` still crashes. Mail cannot create its search index (its protected files need the passcode encryption that is missing here).
- Installed with `device/11-install-apps.sh` (Apple's originals are kept in `/System/Library/Disabled7/apps`; `--restore` puts them back) and `device/7-update-cache.sh` (2 blocks). Both verified, both partitions clean.

### Camera: what is known
- The same crash also took down SpringBoard once (sixth boot, 00:09:12 phone time), because it loads the camera code too. So the camera must not be opened from the lock screen or Control Center for now.
- Firmware, sensor files and sensor modes are inside iOS 8.4.1's own `H6ISP.mediacapture`. That plug-in is 64-bit, so iOS 7 cannot load it, but `tools/camera/extract_ios8.py` takes the data out.
- The 8.4.1 driver (`AppleH6CamIn`) does the same things as the iOS 10 one Skeuse uses, but the calls are numbered differently:

| Call | Skeuse (iOS 10) | iOS 8.4.1 |
|---|---|---|
| open / close / is powered / send buffers | 0 / 1 / 4 / 5 | the same; the driver must be opened with type 0x2a |
| load firmware | 6 | 8; third value is the first byte of `sensor-type` in the device tree (0x2a here) |
| load set file | 7 | 9 |
| send command | 9 | 11 |
| power on / off | 10 / 11, no arguments | 12 / 13, once per camera |
| module parameters | 13, per camera, 0x364 bytes | 15, both cameras at once, 0x5cc bytes |
| sensor power | 21 | 23 |
| sensor mode information | 31, 0x74 bytes | 36, 0x70 bytes |

- Finished pictures: the driver returns the surface IDs of all finished buffers in one message (from the third argument on), so the plug-in looks buffers up by ID.
- Not needed here: Skeuse's replacement for the picture scaler. iOS 7 and 8.4.1 use the same call numbers and sizes for the scaler, the picture buffers (IOSurface) and the photo (JPEG) encoder.
- Needed: Skeuse's HDR fix (`tools/camera/hdrfix.c`), because there is no graphics driver.

### Camera: the port
- `tools/camera/h6isp_mediacapture.c` is Skeuse's plug-in (GPL, notice kept) changed for the 8.4.1 driver. `tools/camera/build.sh` builds it into `build/camera`.
- The plug-in asks the driver which sensors this phone has and picks the set file and mode from iOS 8's tables. Which sensors those are is only known after the first start; the log will say.
- **Crash guard:** if starting the camera crashes three times in a row, the plug-in reports "no camera", so the phone still starts.
- Log: `/private/var/logs/mediaserverd/h6isp.log`, and the system log.
- `tools/test_camera.py` runs the ARM plug-in in an emulator against a stand-in for the driver that enforces the kernel's call table. It covers 6 rear and 3 front sensors in every size iOS 7 asks for: command order and sizes, picture shape, colours, photos, stop and restart, the crash guard. All 78 checks pass. The stand-in cannot show whether the real sensor delivers pictures.
- `device/12-install-camera.sh` installs it (`--rotate-rear` or `--rotate-front` if a picture is upside down, `--remove` to undo).
- **Limits for now:** rear photos are 1024x768, because the plug-in keeps 8 pictures in memory. Video recording is unlikely to work: this phone's video encoder is different from the one iOS 7 knows.

## Eighth and ninth boot (28 December, 09:36 and 09:43)
- **Eighth boot:** the touchscreen did not respond on the lock screen. A restart fixed it. The cause is unknown; it was the first boot with the camera plug-in.
- **Ninth boot:** touch works. The camera takes good photos and the flash works.
- Known quirks of the back camera, reported by the user, who does not want them fixed: the live picture stays black, the flash fires without need, and autofocus keeps retrying.
- **Possible sleep problem (not confirmed):** the ninth boot ran from 09:43 until 11:07. The phone was unplugged at 10:54; the last log line at 11:07 is iOS going to sleep on battery (97%). Nothing was logged after that, and at 13:12 the phone was in recovery mode. While plugged in it had run for over an hour. No crash report was written. Logs: `logs/device/pull-131504`.

## Wi-Fi fix
Symptom: the switch is greyed out in Settings, and Control Center shows an error. Three separate things were in the way:

| Problem | Fix | Where |
|---|---|---|
| The driver never gets its firmware: iOS 7's loader lacks the permission and speaks an older protocol | New 32-bit loader, ported from Skeuse's. Changed for 8.4.1: 48-byte prepare message, no call 4 (this driver has none) | `tools/wifi/wifi_loader.c`, `tools/wifi/build.sh` |
| iOS 7 sends Wi-Fi requests of 32 bytes; this kernel expects 36 with a 64-bit pointer. Scan and current-network data have other sizes, and three requests have new numbers | Translator inside `ioctl` in the shared cache, so every program gets it | `tools/wifi/wlan_ioctl.c`, `tools/patch_cache7_a8.py` |
| The kernel answers only programs with `com.apple.wlan.authentication`, or process 0 | One changed instruction: any root process is allowed. Ordinary apps stay locked out | `tools/make_kernel_ios7_n61.py` |

- Tests (`tools/test_wifi_requests.py`): iOS 7's own `wifid` code sends 120 different requests through the translator, against size rules read from the kernel. 142 checks pass.
  - Four requests (get 80; set 56, 80, 91) are not supported by this driver. Two more (get 115, statistics; set 120, AWDL) stay refused because their data has another size.
- Tests (`tools/test_wifi_loader.py`): the loader runs against a stand-in driver with the phone's real firmware. The prepared NVRAM text equals the output of Apple's own iOS 8 loader for all 11 files. 95 checks pass.
- All older cache tests pass with the new cache. It differs from the one on the phone in 3 blocks of 4 KB.
- **Limits of these tests:** the driver is a stand-in, so real firmware start, scanning, joining and DHCP can only be checked on the phone. Saving Wi-Fi passwords may fail, because the key store is a stand-in too. `wirelessproxd` does not run as root and stays refused.
- Install: `device/14-wifi-session.sh` (logs, loader, cache), then a second DFU and `device/6-boot-and-watch.sh`. The new kernel is sent from the Mac at each boot.
- Undo: `device/13-install-wifi.sh --remove`. The previous kernel is `build/boot/Kernelcache.ios7.boot9.img4`, the previous cache is in `build/cache7-boot9`.
- **Installed 13:15:** loader and 3 cache blocks written, both compared with the Mac's copies, both partitions check out clean.

### Result: tenth boot (28 December, 13:17)
- **Wi-Fi works.** Reported by the user: the switch in Settings can be used and joining their network worked.
- **New: Safari** shows an empty tab and crashes after about 10 seconds. It ran for minutes on the seventh boot, without a network. See "Web requests time out" below.
- Maps, Weather and Stocks show no data. The user suspects that the servers are gone. The logs show a problem on the phone as well; see below.

## Web requests time out (28 December, logs of the tenth boot: `logs/device/pull-132623`)
What the logs show:
- **Safari does not crash; it hangs.** iOS ends it with `failed to launch in time` (code 0x8badf00d) after about 20 seconds. It used 0.02 seconds of processor time, so it waits for something.
- **It is not only Safari.** SpringBoard, `geod` and `identityservicesd` report `The request timed out` for Apple addresses, even for requests that started after Wi-Fi had an address.
- Nearly every program logs `SCNetworkReachability fallback status not available, timeout`, about 2 seconds each time. This also happened on earlier boots without a network. The surrounding code deals with cellular fallback, so the parked cellular service is the likely reason.
- The sandbox denies network access to Maps, `geod`, `mediaserverd` and `mobileassetd`. Safari and Weather run without a sandbox, so this does not explain them directly. Cause and fix: next section.

Checked and ruled out: iOS 7's web code opens connections with the system call `connectx`. I suspected that its arguments had changed in iOS 8. The 8.4.1 kernel still uses the same order.

**Test program for the phone** (`tools/netprobe`, installed 13:35 with `device/15-install-netprobe.sh`, `--remove` takes it off):
- It waits for a Wi-Fi address, then tries nine steps separately: DNS sent directly, connections to the router and to www.apple.com, the system's name lookup, the network check, iOS 7's connection library, and web requests with and without encryption. Results: `/var/log/netprobe.txt`.
- A second copy records what Safari waits for, 6, 12 and 18 seconds after each start: `/var/log/safariwatch.txt`.
- It only contacts the router and www.apple.com and opens no way into the phone.
- `tools/netprobe/test_netprobe.py` runs it in an emulator with a small fake network; all checks pass. This caught a bug that would have crashed it on the phone: Xcode's linker leaves out the Thumb marker in function addresses, so it is now built as ARM code.

### Result of the test program (eleventh boot, 13:36, `logs/device/pull-134714`)
| Step | Result |
|---|---|
| DNS sent directly; name lookup by the system | work |
| Connections with `connect` and `connectx`; plain HTTP by hand | work |
| Network check (SCNetworkReachability) | right answer, but takes 4 to 5 seconds |
| iOS 7's connection library | connects, never reports it |
| HTTP and HTTPS through iOS 7's web code | no answer after 35 seconds |

**Cause, from the recorded stacks:**
1. `networkd` starts and registers with `fseventsd` for changes to a settings file. It never gets the answer and stays in that call (`f2d_register_rpc`). So it never serves anyone.
2. After every successful connection, iOS 7's web code asks `networkd` whether the connection is cellular (`tcp_connection_is_cellular`). It waits without a time limit. The recordings show this wait in configd, SpringBoard, itunesstored, Mail, passd, locationd and the test program.
3. Safari's main thread asks `configd` at launch whether the Wi-Fi has a login page. `configd` is stuck in the same wait, so Safari never finishes launching.
4. The slow network check has the same root: it waits 2 seconds for `networkd`'s word on cellular fallback.

**Not explained:** why `fseventsd` does not answer. It answers a simpler request (the current event number) and is idle afterwards. The registration appears to be received, but no trace of it remains in the process.

**Fix, four small changes in the system cache** (`tools/patch_cache7_a8.py`):
- `FSEventStreamStart` reports success without registering. Programs then start normally but are not told about changed files. On this phone nobody received such notices before either.
- "Is this connection cellular?" is always answered with no. There is no cellular service on this phone.
- The network check no longer waits for cellular fallback.

Test: `tools/test_webwait.py` runs the changed functions in an emulator, 6 checks pass, and the old cache fails them. All earlier cache tests still pass. Installed at 13:54 together with the sandbox fix; the cache on the phone matches and both partitions are clean. 

### Result: twelfth boot (28 December, 13:56)
Reported by the user:
- **Safari opens at once and websites load quickly.**
- The App Store loads.
- Maps, Weather and Stocks try to load but show nothing. Likely reason: the old servers are gone. Not checked in the logs, and the user does not need it fixed.

Still to do: remove the test program (`device/15-install-netprobe.sh --remove`) the next time the phone is in the ramdisk. Until then it contacts the router and www.apple.com after each start.

## Sandbox rules were read in the wrong order
- A sandbox profile starts with a table of 114 entries, one per operation (read a file, open a network connection and so on). iOS 8 added five operations and dropped four, so the positions moved. Outgoing network is number 70 in iOS 7 and 72 in iOS 8. The kernel therefore read the wrong rule and usually denied the request.
- iOS 7's order is derived from the 61 profiles that exist in both versions. The entries agree with Apple's iOS 8 profiles in 6712 of 6954 cases after the fix, and in 5660 before. Two of the differences per profile are the settings operations.
- **Fix:** `tools/patch_sandboxd7.py` puts the tables of all 63 built-in profiles into the kernel's order (1620 bytes). The rules themselves stay, so the sandbox stays on.
- Check: every denial that the tenth boot logged for a program with a built-in profile is explained by this. After the fix each of them reads `allow` or iOS 7's own rule.
- Not covered: `sandboxd` itself and `iaptransportd`, whose profiles are not in this table.
- Built and signed (`build/sandbox/sandboxd`), installed on 28 December at 13:54 and running since the twelfth boot without reported problems. Its effect was not checked separately. Installer: `device/16-install-sandboxd.sh` (`--remove` restores Apple's file).

## Installer for other people
- `installer/1-build.sh` repeats every build step that was done by hand here; `installer/2-install.sh` erases a phone and installs the result in one go. Guide: `INSTALL.md`.
- **Correction:** the start files are not signed for one phone, as the README said at first. They use the general iPhone 6 ticket (`IM4M8`) that comes with bobikA8.
- **Build check:** run from a copy that held only the published files, with Apple's Python 3.9. Start files, kernel, system cache, `sandboxd`, Wi-Fi loader and camera plug-in are byte-identical to the ones on the phone. The ramdisk holds the same 456 files; only the image's time stamps differ.
- **System image check:** compared with the image first installed here, entry by entry (69,811 files and folders). The only differences are the later fixes: 12 re-signed programs, cache, `sandboxd`, Wi-Fi loader, camera plug-in with its data, and the parked key bag service. The data image is identical.
- Left out on purpose: the debug log setting in `asl.conf` and the test programs `ios7sampler` and `netprobe`.
- **Install check:** only against a simulated phone, 15 situations (wrong model, no activation record, wrong storage layout, cable pulled, damaged copy and so on). Nothing is erased before all checks passed. **Not yet run on a real phone.** One ramdisk session does both partitions; here it took two, because an earlier failed backup had blocked the data partition.
- iOS 7 cannot check Activation Lock on this phone. The installer therefore requires the phone's own activation record from bobikA8's backup.

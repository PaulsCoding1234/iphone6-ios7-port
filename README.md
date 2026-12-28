# iOS 7.1.2 on the iPhone 6

Runs iOS 7.1.2 on an iPhone 6 (iPhone7,2 / n61ap, A8), a phone that shipped with iOS 8. The 32-bit iOS 7 system of the iPhone 5 runs on a patched 64-bit iOS 8.4.1 kernel. Most of the work is in translating system calls that changed between the two versions.

[PROCESS.md](PROCESS.md) is the full log: what was tried, what failed, how each cause was found and how it was fixed.

## What works
| Works | Does not work |
|---|---|
| Home screen, Setup, touch, full-screen apps, wallpapers | Bluetooth |
| Wi-Fi, Safari, App Store | Cellular, Touch ID, passcode encryption |
| Camera, with a black live picture and constant refocusing; flash | Smooth animations (no iOS 7 driver for the A8 GPU, so drawing is done in software) |
| Mail, Notes, Reminders, Calculator open | Maps, Weather and Stocks open but show no data |

**The start is tethered:** after every shutdown the phone has to be started from a Mac.
**Installing erases the phone,** and saved passwords are not protected by encryption on this system. Use a phone you do not depend on.

## Starting the phone
1. Connect it to the Mac and run `startkit/start.command` from a folder made with `startkit/make_kit.sh`.
2. Put the phone in DFU mode: hold Home and Power for about 10 seconds, let go of Power, keep holding Home for about 10 more. The screen stays black.
3. The script does the rest.

## What is here
| Folder | Content |
|---|---|
| `tools/` | Patchers for the kernel, the shared cache and `sandboxd`; the camera plug-in, Wi-Fi loader and test programs; emulator tests |
| `device/` | Scripts that install to the phone, start it and copy logs. `lib.sh` holds the shared parts |
| `startkit/` | Makes a stand-alone folder that starts the phone |

## What is not here
This is a record of a working port, not a one-click installer. Left out on purpose:
- **Apple's files:** firmware, kernels, system caches, and the start files built from them. They are Apple's property, and the start files are signed for one phone.
- **Device logs and backups,** because they contain personal data.

To rebuild you need the firmware listed in PROCESS.md, the bobikA8 downgrade tool (set `BOBIKA8` to its folder), Xcode, and Python with `capstone` and `unicorn`. Some steps used temporary folders on the original Mac, so expect to adapt paths.

## Credits and licence
- [Skeuse](https://github.com/KiwiOnGit/Skeuse) by KiwiOnGit: the approach, several cache patch sites, and the camera plug-in that `tools/camera/h6isp_mediacapture.c` is based on.
- [refract](https://github.com/CelestialSayuki/refract) by CelestialSayuki: reference for the A8 start route.
- bobikA8: the iOS 8.4.1 kernel, loaders and tools this builds on.

Licensed under the GNU General Public License, version 2 or later; see [LICENSE](LICENSE). Not affiliated with Apple.

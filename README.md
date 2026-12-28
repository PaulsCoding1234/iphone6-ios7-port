# iOS 7.1.2 on the iPhone 6

Runs iOS 7.1.2 on an iPhone 6 (iPhone7,2 / n61ap, A8), a phone that shipped with iOS 8. The 32-bit iOS 7 system of the iPhone 5 runs on a patched 64-bit iOS 8.4.1 kernel. Most of the work is in translating system calls that changed between the two versions.

**Want to try it? See [INSTALL.md](INSTALL.md).** It is experimental and erases the phone.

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
1. Connect it to the Mac and double-click `Start iPhone 6.command` in the folder `Start iPhone 6` that the build script made.
2. Put the phone in DFU mode: hold Home and Power for about 10 seconds, let go of Power, keep holding Home for about 10 more. The screen stays black.
3. The script does the rest.

## What is here
| Folder | Content |
|---|---|
| `tools/` | Patchers for the kernel, the shared cache and `sandboxd`; the camera plug-in, Wi-Fi loader and test programs; emulator tests |
| `device/` | The single steps used during development: install one fix, start the phone, copy logs. `lib.sh` holds the shared parts |
| `installer/` | The two scripts for a new installation: build, then install |
| `startkit/` | Makes a stand-alone folder that starts the phone |

## What is not here
- **Apple's files:** firmware, kernels, system caches, and the start files built from them. They are Apple's property. The build script makes them on your Mac from firmware that you download from Apple.
- **bobikA8,** the separate tool that installs iOS 8.4.1 first and whose iOS 8.4.1 kernel, loaders and USB tools this builds on.
- **Device logs and backups,** because they contain personal data.

## Credits and licence
- [Skeuse](https://github.com/KiwiOnGit/Skeuse) by KiwiOnGit: the approach, several cache patch sites, the programs that unpack iOS 7 (fetched by the build script), and the camera plug-in that `tools/camera/h6isp_mediacapture.c` is based on.
- [refract](https://github.com/CelestialSayuki/refract) by CelestialSayuki: reference for the A8 start route.
- [bobikA8](https://discord.com/invite/Ex3RWhcpVQ) by Dethrider (Discord server): the iOS 8.4.1 kernel, loaders and tools this builds on.

Licensed under the GNU General Public License, version 2 or later; see [LICENSE](LICENSE). Not affiliated with Apple.

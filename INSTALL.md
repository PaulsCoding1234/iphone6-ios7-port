# Installing iOS 7.1.2 on an iPhone 6

**Experimental.** The files these scripts build are the same as on the one phone this was developed on, but the install script itself has only been tested against a simulated phone. If you try it, please open an issue and say how it went.

## Before you start
- **Everything on the phone is erased.** Back it up first. Use a phone you do not depend on.
- **Every start needs your Mac.** After a shutdown or an empty battery the phone does not start on its own.
- **These do not work:** phone calls, mobile data, Touch ID, Bluetooth. Saved passwords are not protected by encryption. iOS 7 has had no security updates since 2014, so do not use it for banking or important accounts.
- **Only your own phone:** it must have been activated normally by its owner. The installer refuses a phone without its own activation record.
- **Going back:** put the phone in recovery mode and restore it with Finder. That installs Apple's current iOS for it.

## What you need
| | |
|---|---|
| Phone | iPhone 6 (iPhone7,2). Not the 6 Plus, 6s or any other model |
| Computer | A Mac with 12 GB of free space. Tested only on Apple Silicon |
| Cable | Direct USB connection, no hub |
| [Homebrew](https://brew.sh) | for one small tool, `ldid` |
| bobikA8 | the tool that puts iOS 8.4.1 on the phone first. It is a separate project by Dethrider and not included here. Download it from the [BobikA8 Discord server](https://discord.com/invite/Ex3RWhcpVQ) (needs a Discord account) |

## Step 1: iOS 8.4.1 with bobikA8
Get the archive for your Mac from the Discord server linked above: `macOS-arm64` for Apple Silicon, `macOS-x86_64` for Intel. Only use the download from that server.

This port was made with the Apple Silicon version whose program file has this checksum. Another version may work too; the build script in step 2 tells you if its files differ.
```sh
shasum -a 256 ~/Desktop/bobikA8/bobikA8
# 4f5e694c4f75458e365716408a14b4b3623041be446d7288c6a6a929e80f4ce5
```

Then follow bobikA8's own readme. In short:
1. Restore the phone to iOS 12.5.8 with Finder and set it up normally, so that it is activated.
2. Run bobikA8's `dump`. It saves the phone's activation record.
3. Run bobikA8's `downgrade` and answer **Y** to the jailbreak question. iOS 7 needs that version of the kernel.
4. Check that the phone starts iOS 8.4.1 with bobikA8's `boot`.

Keep the whole bobikA8 folder. The scripts look for it on the Desktop; if it is somewhere else, put `BOBIKA8=/path/to/bobikA8` in front of the commands below.

## Step 2: build
```sh
xcode-select --install
brew install ldid-procursus
git clone https://github.com/PaulsCoding1234/iphone6-ios7-port.git
cd iphone6-ios7-port
installer/1-build.sh
```
This does not touch the phone. It offers to download iOS 7.1.2 for the iPhone 5 (1.4 GB) from Apple, applies all changes, and compares the result with the files that are known to work. If it stops, fix what it names and start it again; it continues where it stopped.

## Step 3: install
```sh
installer/2-install.sh
```
Type `ERASE` when asked, and put the phone in **DFU mode** each time the script asks (twice):
1. Hold Home and Power together for about 10 seconds.
2. Let go of Power, but keep holding Home for about 10 more seconds.
3. The screen must stay black. An Apple logo or a cable picture means: try again.

Copying takes a few minutes. The script checks the phone before it erases anything. If something fails later, put the phone in DFU mode and start the script again.

## Every start after that
Step 2 made a folder called `Start iPhone 6`. Double-click `Start iPhone 6.command` in it and put the phone in DFU mode. **Keep this folder and a copy of it.** Please do not share it: it contains Apple's files.

## If something goes wrong
| Problem | Try |
|---|---|
| macOS blocks `gaster` or another bobikA8 tool | Allow it in System Settings > Privacy & Security |
| "no phone in DFU mode was found" | Repeat the button steps; use another cable or port |
| The Discord invite no longer works | Open an issue, so that the link can be updated |
| "files differ from the ones that work" | You probably have another bobikA8 version. Open an issue |
| The screen stays black for more than 3 minutes after the start | Put the phone in DFU mode and start it again |

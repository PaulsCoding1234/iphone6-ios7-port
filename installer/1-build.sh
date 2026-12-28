#!/bin/bash
# Step 1: builds everything on this Mac. Does not touch a phone. Can be stopped and started again; finished steps are skipped (--clean starts over).
#   usage: installer/1-build.sh [--clean]      BOBIKA8=/path/to/bobikA8 if it is not on the Desktop
set -euo pipefail; cd "$(dirname "$0")/.."; W="$PWD"; BK="${BOBIKA8:-$HOME/Desktop/bobikA8}"; B="$W/build"; ST="$B/.done"
IPSW=iPhone5,1_7.1.2_11D257_Restore.ipsw; URL="https://secure-appldnld.apple.com/iOS7.1/031-4773.20140627.undN4/$IPSW"; IPSW_SHA1=bf9be36c5141da03213507d2ca1813421fed83e3
SKEUSE=https://github.com/KiwiOnGit/Skeuse.git; SKEUSE_REV=fbdb7b05c14fc7733c6c135f9e9e2b95611178b2
say(){ printf '\n== %s\n' "$*"; }; die(){ printf '\nSTOP: %s\n' "$*" >&2; exit 1; }
finish(){ local rc=$?; mount | grep -qF " on $I8 (" && hdiutil detach "$I8" >/dev/null 2>&1; [ $rc = 0 ] || printf '\nThe build did not finish. No phone was touched. Fix the cause above and start this script again; it continues where it stopped.\n' >&2; exit $rc; }
I8="$B/ios8"; trap finish EXIT
[ "${1:-}" = --clean ] && rm -rf "$B"
step(){ [ -e "$ST/$1" ] && { echo "already done: $2"; return 1; }; say "$2"; }; ok(){ touch "$ST/$1"; }      # a step only counts as done when everything in it worked

say "Checking this Mac"
[ "$(uname -s)" = Darwin ] || die "this needs macOS (it uses Apple's command line tools)"
xcrun --find ld >/dev/null 2>&1 && xcrun --sdk macosx --show-sdk-path >/dev/null 2>&1 || die "Apple's command line tools are missing. Run: xcode-select --install"
command -v ldid >/dev/null || die "ldid is missing. With Homebrew: brew install ldid-procursus"
command -v git >/dev/null && command -v python3 >/dev/null || die "git or python3 is missing. Run: xcode-select --install"
T="$BK/bin/macOS-$(uname -m)"; [ -x "$T/img4" ] || die "bobikA8 not found in $BK. Set BOBIKA8 to its folder."
O8=("$BK"/output/*/8.4.1); [ -e "${O8[0]}/boot/Kernelcache.im4p" ] || die "bobikA8 has not made its iOS 8.4.1 files yet. Run its 'downgrade' first (answer Y to Jailbreak)."
[ ${#O8[@]} = 1 ] || die "bobikA8 has files for more than one phone. Keep only the iPhone 6's folder in $BK/output."
O8="${O8[0]}"; M="$BK/assets/backup/legacy-ios-kit/IM4M8"; [ "$(plutil -extract ProductType raw "$O8/build.plist")" = iPhone7,2 ] || die "bobikA8's files are for another model. Only the iPhone 6 (iPhone7,2) works, not the 6 Plus."
[ "$(plutil -extract Jailbreak raw "$O8/build.plist")" = yes ] || die "bobikA8's kernel was made without its jailbreak option. iOS 7 was only made to run on the other one: run 'downgrade' again and answer Y."
free=$(df -g "$W" | awk 'NR==2{print $4}'); [ -e "$ST/pack" ] || [ "$free" -ge 12 ] || die "12 GB of free space needed, $free GB available"
mkdir -p "$ST" "$B/src" "$B/boot" "$W/firmware"; echo "ok"

if step python "Python packages (in build/venv only)"; then rm -rf "$B/venv"; python3 -m venv "$B/venv"; "$B/venv/bin/pip" -q --disable-pip-version-check install -r installer/requirements.txt; ok python; fi
export PATH="$B/venv/bin:$PATH"
if step skeuse "Skeuse's helper programs"; then rm -rf "$B/src/Skeuse"; git clone -q "$SKEUSE" "$B/src/Skeuse"; git -C "$B/src/Skeuse" -c advice.detachedHead=false checkout -q "$SKEUSE_REV"; ok skeuse; fi
SK="$B/src/Skeuse/tools"; TBD="$SK/ondevice/tbd"

if step ipsw "iOS 7.1.2 for the iPhone 5 (iPhone5,1)"; then F="$W/firmware/$IPSW"
  if [ ! -f "$F" ]; then echo "Not found: firmware/$IPSW"; read -r -p "Download it from Apple now (1.4 GB)? [y/N] " a; [[ "$a" == [yY]* ]] || die "put the file into the firmware folder and start again"
    curl -fL --retry 5 -C - -o "$F.part" "$URL"; mv "$F.part" "$F"; fi
  echo "checking the file"; [ "$(shasum "$F" | cut -d' ' -f1)" = "$IPSW_SHA1" ] || die "firmware/$IPSW is damaged or not Apple's file. Delete it and start again."; ok ipsw; fi
if step extract "Unpacking the iOS 7.1.2 system"; then rm -rf "$B/ios7"; mkdir -p "$B/ios7/pristine"; ( cd "$B/ios7"
    unzip -o -q -j "$W/firmware/$IPSW" 058-4435-009.dmg -d .; K=$(awk '/^RootFSKey/{print $3}' "$B/src/Skeuse/docs/keys_7.1.2_iPhone5,1.txt")
    python3 "$SK/vfdecrypt.py" 058-4435-009.dmg rootfs7.dmg "$K" | tail -1; rm 058-4435-009.dmg; python3 "$SK/hfsx.py" extract rootfs7.dmg pristine owners.json | tail -1; rm rootfs7.dmg; chmod -R u+rwX pristine ); ok extract; fi
I7="$B/ios7/pristine"; DSC=System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s

mount8(){ mount | grep -qF " on $I8 (" && return; mkdir -p "$I8"; local d; d=("$O8"/custom-8.4.1/*.dmg)
  if [ ! -f "${d[0]}" ]; then d=("$B"/src/ios8/*.dmg); [ -f "${d[0]}" ] || { mkdir -p "$B/src/ios8"; n=$(unzip -Z1 "$O8/custom-8.4.1.ipsw" | grep -E '^058-24566-[0-9]+\.dmg$'); unzip -q -o "$O8/custom-8.4.1.ipsw" "$n" -d "$B/src/ios8"; d=("$B"/src/ios8/*.dmg); }; fi
  hdiutil attach -readonly -nobrowse -mountpoint "$I8" "${d[0]}" >/dev/null 2>&1 && return
  mkdir -p "$B/src/ios8"; cp -c "${d[0]}" "$B/src/ios8/copy.dmg" 2>/dev/null || cp "${d[0]}" "$B/src/ios8/copy.dmg"      # already open elsewhere: use a copy
  hdiutil attach -readonly -nobrowse -mountpoint "$I8" "$B/src/ios8/copy.dmg" >/dev/null 2>"$B/hdiutil.log" || { cat "$B/hdiutil.log"; die "the iOS 8.4.1 image could not be opened"; }; }

if step cache "iOS 7's system library cache"; then tools/build_cache.sh "$I7/$DSC" | tail -2; ok cache; fi
if step boot "Start files"; then img(){ "$T/img4" -i "$1" -o "$2" -M "$M" -T "$3" >/dev/null 2>&1 || die "img4 failed for $2"; }
  for x in iBSS:ibss iBEC:ibec DeviceTree:rdtr; do img "$O8/boot/${x%%:*}.im4p" "$B/boot/${x%%:*}.img4" "${x##*:}"; done
  python3 tools/make_kernel_ios7_n61.py "$O8/boot/Kernelcache.im4p" "$B/boot/Kernelcache.ios7.im4p" >/dev/null; img "$B/boot/Kernelcache.ios7.im4p" "$B/boot/Kernelcache.ios7.img4" rkrn; ok boot; fi
if step programs "Changed programs: apps, sandbox, Wi-Fi, camera"; then mount8
  python3 tools/resign_container_apps.py "$I7" "$B/apps7" | tail -1
  mkdir -p "$B/sandbox"; python3 -m pyimg4 im4p extract -i "$B/boot/Kernelcache.ios7.im4p" -o "$B/sandbox/kernel.raw" >/dev/null; python3 tools/patch_sandboxd7.py "$B/sandbox/kernel.raw" "$I7/usr/libexec/sandboxd" "$I8/usr/libexec/sandboxd" "$B/sandbox/sandboxd" | sed -n 1p; rm "$B/sandbox/kernel.raw"
  ldid -e "$I7/usr/libexec/sandboxd" >"$B/sandbox/ent.xml"; python3 -c 'import plistlib,sys; p=sys.argv[1]; e=plistlib.load(open(p,"rb")); e["platform-application"]=True; plistlib.dump(e,open(p,"wb"))' "$B/sandbox/ent.xml"; ldid -Hsha1 -Icom.apple.sandboxd -S"$B/sandbox/ent.xml" "$B/sandbox/sandboxd"
  tools/wifi/build.sh "$TBD" >"$B/wifi.log" 2>&1 || { cat "$B/wifi.log"; false; }; tools/camera/build.sh "$I8" "$TBD" >"$B/camera.log" 2>&1 || { cat "$B/camera.log"; false; }
  V="$B/overlay"; rm -rf "$V"; mkdir -p "$V/usr/libexec" "$V/System/Library/MediaCapture/H6ISP"; cp -R "$B/apps7/" "$V/"; cp "$B/sandbox/sandboxd" "$B/wifi/wifiFirmwareLoader" "$V/usr/libexec/"
  cp "$B/camera/H6ISP.mediacapture" "$V/System/Library/MediaCapture/"; cp "$B"/camera/H6ISP/*.bin "$V/System/Library/MediaCapture/H6ISP/"; find "$V" -type f -exec chmod 755 {} +; chmod 644 "$V"/System/Library/MediaCapture/H6ISP/*.bin; ok programs; fi
if step pack "The complete system (takes a few minutes)"; then mount8; rm -rf "$B/ios7/root"; cp -cRp "$I7" "$B/ios7/root"
  python3 tools/build_rootfs_n61.py "$B/ios7/root" "$B/ios7/owners.json" "$B/cache7/dyld_shared_cache_armv7s" "$I8" "$B/flash" "$B/overlay" | tail -2; rm -rf "$B/ios7/root" "$B/src/ios8"; ok pack; fi
if step ramdisk "The installer ramdisk"; then mkdir -p "$B/ramdisk8"; tools/build_ramdisk.sh "$BK" "$T" "$B/boot" "$B/ramdisk8"; ok ramdisk; fi

say "Comparing with the files that are known to work"; bad=0
while read -r h kind f; do [[ "$h" == \#* || -z "$h" ]] && continue; [ "$(shasum -a 256 "$B/$f" 2>/dev/null | cut -d' ' -f1)" = "$h" ] && { echo "  same       $f"; continue; }
  [ "$kind" = compiled ] && echo "  different  $f  (made by your Mac's compiler or signing tool; usually harmless)" || { echo "  DIFFERENT  $f"; bad=1; }; done <installer/known-good.txt
[ $bad = 0 ] || [ "${ALLOW_UNTESTED:-}" = 1 ] || die "files differ from the ones that work, probably because of another bobikA8 version. Please open an issue. To go on at your own risk: ALLOW_UNTESTED=1"
startkit/make_kit.sh "$W/Start iPhone 6"; touch "$ST/all"
say "Done"; echo "Next step (erases the phone): installer/2-install.sh"

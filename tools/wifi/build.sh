#!/bin/bash
# Builds the Wi-Fi firmware loader. usage: build.sh TBD_DIR (stub libraries, repos/Skeuse/tools/ondevice/tbd)
set -euo pipefail; cd "$(dirname "$0")/../.."; T="$1"; O=build/wifi; mkdir -p $O
xcrun clang -target armv7s-apple-ios6.0 -Os -marm -fno-stack-protector -Wall -Wno-incompatible-library-redeclaration -isysroot "$(xcrun --sdk iphoneos --show-sdk-path)" -c tools/wifi/wifi_loader.c -o $O/wifi_loader.o
xcrun ld -arch armv7s -execute -pie -platform_version ios 6.0 6.0 -e _main -undefined dynamic_lookup -o $O/wifiFirmwareLoader $O/wifi_loader.o "$T/CoreFoundation.tbd" "$T/IOKit.tbd" "$T/libSystem.tbd"
printf '%s' '<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>com.apple.wlan.userclient</key><true/></dict></plist>' > $O/ent.xml
ldid -Hsha1 -Icom.apple.wifiFirmwareLoader -S$O/ent.xml $O/wifiFirmwareLoader; xcrun otool -hL $O/wifiFirmwareLoader; xcrun otool -l $O/wifiFirmwareLoader | grep -A3 -E "LC_MAIN|LC_UNIXTHREAD"; xcrun nm -u $O/wifiFirmwareLoader | tr '\n' ' '; ldid -e $O/wifiFirmwareLoader | grep -c userclient

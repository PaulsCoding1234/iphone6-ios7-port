#!/bin/bash
# Builds the iPhone 6 camera plug-in and collects its data. usage: build.sh IOS8_ROOT TBD_DIR
set -euo pipefail
cd "$(dirname "$0")/../.."; I8="$1"; T="$2"; O=build/camera; mkdir -p $O/H6ISP
python3 tools/camera/extract_ios8.py "$I8" $O/H6ISP tools/camera/h6_tables.h
for f in h6isp_mediacapture hdrfix; do
  xcrun clang -target armv7s-apple-ios6.0 -O2 -marm -fno-stack-protector -Wall -Wno-unused-function -isysroot "$(xcrun --sdk iphoneos --show-sdk-path)" -c tools/camera/$f.c -o $O/$f.o
done
xcrun ld -arch armv7s -dylib -platform_version ios 6.0 6.0 -install_name /System/Library/MediaCapture/H6ISP.mediacapture \
  -exported_symbol _H6ISPCaptureDeviceCreate -undefined dynamic_lookup -o $O/H6ISP.mediacapture $O/h6isp_mediacapture.o $O/hdrfix.o "$T/libSystem.tbd"
ldid -Hsha1 -S $O/H6ISP.mediacapture
xcrun otool -hL $O/H6ISP.mediacapture; xcrun nm -gU $O/H6ISP.mediacapture; ls -l $O/H6ISP.mediacapture

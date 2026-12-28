#!/bin/bash
# Builds netprobe (armv7, iOS 7) without an SDK, checks every import against iOS 7 and signs it.
set -e; cd "$(dirname "$0")/../.."; O=build/netprobe; mkdir -p $O; PY="${PY:-python3}"
clang -target armv7-apple-ios7.0 -isysroot /var/empty -marm -ffreestanding -Os -fno-stack-protector -Wall -Wno-unused-function -c tools/netprobe/netprobe.c -o $O/s.o
U=$(nm -u $O/s.o | sort -u)
$PY - $U <<'P'
import sys; sys.path.insert(0,"tools"); from dsc_abi import C
c=C("build/cache7/dyld_shared_cache_armv7s"); sy=set()
for l in c.i:
    if l.startswith("/usr/lib/system/") or l=="/usr/lib/libSystem.B.dylib": sy|=set(c.syms(l))
bad=[w for w in sys.argv[1:] if w not in sy]; print("imports",len(sys.argv)-1,"missing in iOS 7:",bad); sys.exit(bool(bad))
P
printf -- '--- !tapi-tbd-v2\narchs: [ armv7, armv7s ]\nplatform: ios\ninstall-name: /usr/lib/libSystem.B.dylib\nexports:\n  - archs: [ armv7, armv7s ]\n    symbols: [ dyld_stub_binder, %s ]\n...\n' "$(echo $U | sed 's/ /, /g')" >$O/libSystem.tbd
clang -target armv7-apple-ios7.0 -isysroot /var/empty -nostdlib -L$O -lSystem $O/s.o -o $O/netprobe
# -marm: Xcode's linker leaves the Thumb bit out of LC_MAIN and of function addresses in data; ARM code does not need it
printf '<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>task_for_pid-allow</key><true/><key>get-task-allow</key><true/><key>platform-application</key><true/></dict></plist>' >$O/ent.xml
ldid -Hsha1 -S$O/ent.xml $O/netprobe
for m in net watch; do cat >$O/local.netprobe.$m.plist <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>Label</key><string>local.netprobe.$m</string><key>ProgramArguments</key><array><string>/usr/libexec/netprobe</string><string>$m</string></array><key>RunAtLoad</key><true/></dict></plist>
P
plutil -convert binary1 $O/local.netprobe.$m.plist; done; file $O/netprobe

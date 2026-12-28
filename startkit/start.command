#!/bin/bash
# Starts iOS 7 on the iPhone 6 (n61ap) from DFU mode. Double-click it in Finder. It writes nothing to the phone's storage.
cd "$(dirname "$0")" || exit 1; I=./bin/irecovery; G=./bin/gaster; LOG="${TMPDIR:-/tmp}/start-iphone6.log"
end(){ echo; echo "$1"; [ -t 0 ] && { echo; read -r -p "Press Return to close. "; }; exit "$2"; }
q(){ "$I" -q 2>/dev/null | awk -F': ' -v k="$1" '$1==k{print $2}'; }
wait_mode(){ local e=$((SECONDS+$2)); while [ $SECONDS -lt $e ]; do [[ "$(q MODE)" =~ $1 ]] && return 0; sleep 1; done; return 1; }
send(){ "$I" -f "boot/$1" >>"$LOG" 2>&1 || end "Sending $1 failed. Put the phone in DFU mode again and restart this script." 1; }
for f in bin/irecovery bin/gaster boot/iBSS.img4 boot/iBEC.img4 boot/DeviceTree.img4 boot/Kernelcache.ios7.img4; do [ -s "$f" ] || end "Missing file: $f" 1; done
shasum -a 256 -c checksums.txt >"$LOG" 2>&1 || end "A file in this folder is damaged (see $LOG)." 1
cat <<'T'
Put the iPhone 6 in DFU mode, connected to this Mac:
  1. Hold Home and Power together for about 10 seconds.
  2. Let go of Power, but keep holding Home for about 10 more seconds.
  3. The screen must stay black. An Apple logo or a cable picture means: try again.

Waiting for the phone ...
T
wait_mode '^DFU' "${WAIT:-900}" || end "No phone in DFU mode was found." 1
[ "$(q CPID)" = 0x7000 ] && { [ "$(q MODEL)" = n61ap ] || [ "$(q BDID)" = 0x06 ]; } || end "This is not the iPhone 6 these files were made for." 1
echo "Found it. Preparing (up to a minute) ..."; ok=
for i in 1 2 3 4; do
  "$G" pwn >>"$LOG" 2>&1 & p=$!; n=0; while kill -0 $p 2>/dev/null && [ $n -lt 40 ]; do sleep 1; n=$((n+1)); done; kill $p 2>/dev/null; wait $p 2>/dev/null
  "$I" -q 2>/dev/null | grep -qi '^PWND' && { "$G" reset >>"$LOG" 2>&1; ok=1; sleep 1; break; }
done
[ -n "$ok" ] || end "That did not work. Put the phone in DFU mode again and restart this script." 1
echo "Sending the start files ..."
send iBSS.img4; sleep 3; wait_mode 'Recovery|DFU' 20 || end "The phone disappeared. Put it in DFU mode again and restart this script." 1
send iBEC.img4; sleep 4; wait_mode 'Recovery|DFU' 20 || end "The phone disappeared. Put it in DFU mode again and restart this script." 1
if [[ "$(q MODE)" == DFU* ]]; then "$I" -c go >>"$LOG" 2>&1; sleep 3; wait_mode 'Recovery' 20 || end "The second start file did not run. Put the phone in DFU mode again and restart this script." 1; fi
send DeviceTree.img4; "$I" -c devicetree >>"$LOG" 2>&1; send Kernelcache.ios7.img4; "$I" -c bootx >>"$LOG" 2>&1
end "Done. iOS 7 is starting; the lock screen should appear within a minute or two." 0

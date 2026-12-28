# Shared helpers. Reads bobikA8's tools, never writes into its folder.
W="$(cd "$(dirname "$0")/.." && pwd)"; BK="${BOBIKA8:-$HOME/Desktop/bobikA8}"; T="$BK/bin/macOS-$(uname -m)"; L="$W/logs/device"; mkdir -p "$L"
say(){ printf '%s %s\n' "$(date +%H:%M:%S)" "$*" | tee -a "$L/run.log"; }
die(){ say "STOP: $*"; exit 1; }
q(){ "$T/irecovery" -q 2>/dev/null | awk -F': ' -v k="$1" '$1==k{print $2}'; }
mode(){ q MODE; }
wait_mode(){ # wait_mode REGEX SECONDS
  local e=$((SECONDS+$2)) m; while [ $SECONDS -lt $e ]; do m="$(mode)"; [[ "$m" =~ $1 ]] && { echo "$m"; return 0; }; sleep 1; done; return 1; }
is_n61(){ [ "$(q CPID)" = 0x7000 ] && { [ "$(q MODEL)" = n61ap ] || [ "$(q BDID)" = 0x06 ]; }; }
send(){ "$T/irecovery" -f "$1" >/dev/null 2>&1 || die "sending $(basename "$1") failed"; say "sent $(basename "$1")"; }
cmd(){ "$T/irecovery" -c "$1" >/dev/null 2>&1; say "command: $1 (rc $?)"; }
pwn(){ say "waiting for DFU (up to ${1:-1500}s)"; wait_mode '^DFU' "${1:-1500}" >/dev/null || die "no phone in DFU"
  is_n61 || die "this is not the iPhone 6 (n61ap)"
  local i; for i in 1 2 3 4; do say "gaster pwn, try $i"; (cd "$L" && "$T/gaster" pwn >"$L/gaster.log" 2>&1) & local p=$!; local n=0
    while kill -0 $p 2>/dev/null && [ $n -lt 40 ]; do sleep 1; n=$((n+1)); done; kill $p 2>/dev/null; wait $p 2>/dev/null
    if "$T/irecovery" -q 2>/dev/null | grep -qi '^PWND'; then "$T/gaster" reset >>"$L/gaster.log" 2>&1; say "pwned DFU"; sleep 1; return 0; fi; done; die "gaster did not succeed (see gaster.log)"; }
loaders(){ # loaders IBSS IBEC -> ends at the iBEC prompt
  send "$1"; sleep 3; wait_mode 'Recovery|DFU' 20 >/dev/null || die "phone gone after iBSS"
  send "$2"; sleep 4; local m; m="$(wait_mode 'Recovery|DFU' 20)" || die "phone gone after iBEC"
  if [[ "$m" == DFU* ]]; then cmd go; sleep 3; wait_mode 'Recovery' 20 >/dev/null || die "iBEC did not start"; fi; say "iBEC running"; }
P=2222; SO=(-p $P -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5 -o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa)
proxy(){ if [ -f "$L/iproxy.pid" ] && kill -0 "$(cat "$L/iproxy.pid")" 2>/dev/null; then return; fi; nohup "$T/iproxy" $P 22 >"$L/iproxy.log" 2>&1 & echo $! >"$L/iproxy.pid"; sleep 1; }
r(){ SSHPASS=alpine "$T/sshpass" -e ssh "${SO[@]}" root@127.0.0.1 "export PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/bin; $*"; }   # ramdisk's fixed default login
rt(){ # rt SECONDS CMD: run on the phone with a time limit, ending only our own ssh process
  local n=$1 o p i; shift; o="$(mktemp)"; SSHPASS=alpine "$T/sshpass" -e ssh "${SO[@]}" root@127.0.0.1 "export PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/bin; $*" >"$o" 2>&1 </dev/null & p=$!
  for ((i=0;i<n*2;i++)); do kill -0 $p 2>/dev/null || break; sleep .5; done
  if kill -0 $p 2>/dev/null; then kill $p 2>/dev/null; cat "$o"; rm -f "$o"; echo "[time limit ${n}s]"; return 124; fi; wait $p; i=$?; cat "$o"; rm -f "$o"; return $i; }

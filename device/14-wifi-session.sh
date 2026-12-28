#!/bin/bash
# One DFU: copies the logs, installs the Wi-Fi loader, updates the system cache. A second DFU then boots iOS 7 with the new kernel (6-boot-and-watch.sh).
D="$(cd "$(dirname "$0")" && pwd)"; "$D/4-pull-logs.sh" && "$D/13-install-wifi.sh" && "$D/7-update-cache.sh" "$D/../build/cache7-boot9/dyld_shared_cache_armv7s"

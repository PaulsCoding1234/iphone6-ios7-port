#!/bin/bash
# build_cache.sh PRISTINE_CACHE : patches and re-signs a fresh copy into build/cache7. Replaces the old file only if every step worked.
set -eo pipefail; cd "$(dirname "$0")/.."; O=build/cache7; mkdir -p $O; cp "$1" $O/new; chmod 644 $O/new
python3 tools/patch_cache7_a8.py $O/new; python3 tools/resign_cache.py $O/new; mv $O/new $O/dyld_shared_cache_armv7s

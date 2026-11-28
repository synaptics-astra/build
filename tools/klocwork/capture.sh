#!/bin/sh
# Capture locally; this script never analyzes or uploads to a server.
set -eu
if [ "$#" -lt 1 ]; then
    printf 'Usage: %s PROFILE_OUTPUT_DIR [make targets ...]\n' "$0" >&2
    exit 2
fi
profile_dir=$(CDPATH= cd -- "$1" && pwd)
shift
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
# Read only the generated manifest, without eval or shell interpolation.
kernel=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["kernel"])' "$profile_dir/manifest.json")
cross_compile=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cross_compile"])' "$profile_dir/manifest.json")
build="$profile_dir/build"
if [ -e "$profile_dir/kwinject.out" ] || [ -e "$profile_dir/build.log" ]; then
    printf 'Capture already exists; configure a fresh output directory.\n' >&2
    exit 2
fi
if find "$build" -path "$build/scripts" -prune -o -name '*.o' -print -quit | read -r unused; then
    printf 'Build contains objects; configure a fresh output directory.\n' >&2
    exit 2
fi
if [ "$#" -eq 0 ]; then
    set -- Image modules
fi
python3 - "$profile_dir" "$@" <<'PY'
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

directory = Path(sys.argv[1])
manifest = json.loads((directory / 'manifest.json').read_text())
actual = hashlib.sha256((directory / 'build/.config').read_bytes()).hexdigest()
if actual != manifest['config_sha256']:
    raise SystemExit('Configuration changed after generation; use a fresh profile.')
compiler = subprocess.check_output(
    [manifest['cross_compile'] + 'gcc', '--version'], text=True).splitlines()[0]
capture = {
    'started_utc': datetime.now(timezone.utc).isoformat(),
    'targets': sys.argv[2:], 'jobs': os.environ.get('JOBS', '8'),
    'kwinject': os.environ.get('KWINJECT', 'kwinject'),
    'compiler': compiler, 'config_sha256': actual,
    'meaning': 'Local compiler capture; analysis and upload are separate.',
    'source_worktrees': {
        name: subprocess.check_output(['git', '-C', str(path), 'status', '--porcelain'], text=True)
        for name, path in [('kernel', Path(manifest['kernel'])),
                           ('drivers', Path(manifest['kernel']) / 'drivers/synaptics')]
    },
}
(directory / 'capture.json').write_text(json.dumps(capture, indent=2) + '\n')
PY
status=0
"${KWINJECT:-kwinject}" --overwrite --output "$profile_dir/kwinject.out" \
    make -C "$kernel" O="$build" ARCH=arm64 CROSS_COMPILE="$cross_compile" DEBUG= \
    -j"${JOBS:-8}" "$@" >"$profile_dir/build.log" 2>&1 || status=$?
printf '%s\n' "$status" >"$profile_dir/build.exit"
python3 - "$profile_dir" "$status" <<'PY'
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

path = Path(sys.argv[1]) / 'capture.json'
capture = json.loads(path.read_text())
capture.update(finished_utc=datetime.now(timezone.utc).isoformat(),
               exit_status=int(sys.argv[2]))
path.write_text(json.dumps(capture, indent=2) + '\n')
PY
if [ -f "$profile_dir/kwinject.out" ]; then
    python3 "$script_dir/coverage.py" --kernel "$kernel" \
        --spec "$profile_dir/kwinject.out" --out "$profile_dir/coverage"
fi
printf 'Capture exit: %s; log: %s/build.log\n' "$status" "$profile_dir"
exit "$status"

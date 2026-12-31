#!/bin/zsh
# Build an Apple silicon preview from a clean source checkout.
set -euo pipefail
cd "${0:A:h}"
[[ $(uname -m) == arm64 ]]
stage=$(mktemp -d)
target="$stage/Deck Lantern.app"
out="${LANTERN_OUT:-$stage/dist}"
mkdir -p "$out"
if [[ -z "${LANTERN_RUNTIME:-}" ]]; then
    uv python install 3.14.11 --install-dir "$stage/python" --no-bin --no-config
    export LANTERN_RUNTIME="$stage/python/cpython-3.14.11-macos-aarch64-none"
fi
runtime="$target/Contents/Resources/runtime"
export LANTERN_TARGET="$target"
./build.command
/usr/bin/python3 - "$LANTERN_RUNTIME" "$runtime" <<'PY'
import hashlib,sys,shutil
from pathlib import Path
source,dest=map(Path,sys.argv[1:])
exe=source/'bin/python3.14'
if hashlib.sha256(exe.read_bytes()).hexdigest()!='40b03287d97a4b4d01f9ea97bb0030edd6b077f86896014cede93ddf20a88bb4':
    raise SystemExit('Expected CPython 3.14.11 Apple silicon standalone build 20261215')
(dest/'bin').mkdir(parents=True)
shutil.copyfile(exe,dest/'bin/python3.14')
(dest/'bin/python3.14').chmod(0o755)
src=source/'lib/python3.14'
lib=dest/'lib/python3.14'
(lib/'lib-dynload').mkdir(parents=True)
for name in ['LICENSE.txt','sqlite3','os.py', 'encodings','collections','json','pathlib','re','importlib']:
    if (src/name).is_dir():
        shutil.copytree(src/name,lib/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    else: shutil.copyfile(src/name,lib/name)
for f in src.glob('*.py'):
    if not f.stem.startswith('_sysconfigdata') and f.stem not in ('site','antigravity','this','webbrowser','turtle','pydoc','subprocess'):
        shutil.copyfile(f,lib/f.name)
for module in '_struct binascii _json grp fcntl math _bisect _random _sqlite3 unicodedata'.split():
    f,=(src/'lib-dynload').glob(module+'.*.so')
    shutil.copyfile(f,lib/'lib-dynload'/f.name)
PY
cp /opt/homebrew/opt/openssl@3/LICENSE.txt "$runtime/OpenSSL-LICENSE.txt"
echo "Includes CPython 3.14.11 from Astral python-build-standalone (20261215), with a reduced standard library. Includes OpenSSL 3.5.10 from the OpenSSL Project." > "$runtime/NOTICE.txt"
for code in "$runtime"/lib/python3.14/lib-dynload/*.so "$runtime/bin/python3.14"; do
    codesign --force --sign - "$code"
done
/usr/libexec/PlistBuddy -c 'Add :LSMinimumSystemVersion string 14.0' "$target/Contents/Info.plist"
codesign --force --options runtime --sign - "$target"
codesign --verify --strict --deep "$target"
cd "$out"
zip=Deck-Lantern-macOS-arm64.zip
ditto -c -k --keepParent --norsrc --noextattr "$target" "$zip"
/usr/bin/python3 - "$zip" <<'PY'
from pathlib import Path
import zipfile,sys
with zipfile.ZipFile(sys.argv[1]) as bundle:
    for name in bundle.namelist():
        if any(bad in name for bad in ('matches.json','.sqlite','.db','__pycache__','/art/','.log','.git','..','site-packages')):
            raise SystemExit('Unexpected archive entry: '+name)
        if str(Path.home()).encode() in bundle.read(name):
            raise SystemExit('Local path in '+name)
PY
shasum -a 256 "$zip" > SHA256SUMS.txt
echo "$out/$zip"

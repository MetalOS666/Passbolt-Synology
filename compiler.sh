#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ "$(uname -s)" = Darwin ] || { echo "Use macOS with bsdtar / Utiliser macOS avec bsdtar"; exit 1; }
# Restore executable bits after a browser upload or ZIP download.
chmod +x compiler.sh build.sh payload/run scripts/preinst scripts/postinst scripts/preupgrade scripts/postupgrade scripts/preuninst scripts/postuninst scripts/start-stop-status WIZARD_UIFILES/*.sh
mkdir -p build
python3 -m pip install --target build/tools --upgrade 'lief==1.0.0'
python3 fetch_arm.py
python3 unpack.py
python3 wizard.py
python3 arm.py
python3 tests/check_spk.py
(cd dist && shasum -a 256 -c PassboltNative-5.19.0-0028-rtd1619b.spk.sha256)

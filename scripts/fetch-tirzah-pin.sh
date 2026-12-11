#!/usr/bin/env sh
# Fetch the exact Tirzah revision Abigail is verified against into .deps/tirzah.
# The pin is defined in src/abigail/tirzah_pin.py; keep both in step.
set -eu
PIN=6181d45c0191514c1576d37d854461bcc21aa1d8
URL=${TIRZAH_URL:-https://github.com/gellsmore-svg/tirzah.git}
DEST=$(dirname "$0")/../.deps/tirzah
if [ ! -d "$DEST/.git" ] && [ ! -f "$DEST/.git" ]; then
  git clone --quiet --no-checkout "$URL" "$DEST"
fi
git -C "$DEST" fetch --quiet origin "$PIN" 2>/dev/null || git -C "$DEST" fetch --quiet origin
git -C "$DEST" -c advice.detachedHead=false checkout --quiet "$PIN"
echo "Tirzah pinned at $(git -C "$DEST" rev-parse HEAD) in $DEST"

#!/bin/sh
# Inject the Flashforge delta into a patched upstream OrcaSlicer tree.
# Usage: inject-flashforge-delta.sh <orca-flashforge-checkout> <orca-tree>
# Milestone 1 scope: profiles/resources only (self-contained under
# resources/profiles/Flashforge{,.json} in the fork, incl. AD5X bed
# model/texture/hotend STLs). GUI/device code + FlashforgeLan agent come
# later as overlay/patches. Never copies the closed FlashNetwork plugin.
set -eu
FF="$1"; ORCA="$2"
test -f "$FF/resources/profiles/Flashforge.json"
test -d "$FF/resources/profiles/Flashforge"
test -d "$ORCA/resources/profiles"
cp "$FF/resources/profiles/Flashforge.json" "$ORCA/resources/profiles/Flashforge.json"
rm -rf "$ORCA/resources/profiles/Flashforge"
cp -R "$FF/resources/profiles/Flashforge" "$ORCA/resources/profiles/Flashforge"
# AD5X device image used by the fork's device UI (harmless if unused yet).
cp "$FF/resources/images/ad5x.png" "$ORCA/resources/images/ad5x.png" 2>/dev/null || true
echo "Flashforge profiles injected:"
ls "$ORCA/resources/profiles/Flashforge/machine" | grep -i AD5X

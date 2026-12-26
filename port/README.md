# Orca-Flashforge → iPhone port scaffold

Status: **untested scaffold** (2026-12-25). Nothing here has run in CI,
on a simulator, on an iPhone, or against an AD5X.

## Why this shape (measured, not assumed)

The iOS patch stack (Toemeler/Orca-iOS-ipa @ `ddd9642…`) targets upstream
OrcaSlicer @ `395e070…`. Orca-Flashforge @ `c45cc82…` is based on
SoftFever **2.3.0** — much older (no `src/libvgcode`, no
`NetworkAgentFactory`, main is `src/Orca-Flashforge.cpp`).

Sequential `git apply --check` of the iOS patches against a copy of the
Flashforge tree: **step1 3/8 apply, step3 10/152 apply** (step2 targets the
wxWidgets fork, unchanged by Flashforge). Rebasing 147 conflicting patches
onto the old fork would redo the port and lose the proven IPA pipeline.

**Route instead: forward-port the Flashforge delta onto the pinned newer
upstream + intact iOS stack.**
1. Profiles/resources injection (this scaffold): AD5X machine/filament/
   process presets are self-contained in the fork.
2. Simulator proof: slice an STL with the AD5X profile → G-code artifact.
3. Device IPA via the adapted workflow; sideload (below).
4. `FlashforgeLan` native agent (HTTP 8898, serial+checkCode,
   /uploadGcode + /printGcode + IFS mapping) replacing the closed
   FlashNetwork plugin; device-page GUI subset as needed.
5. iPhone layout/touch pass (upstream port is iPad/keyboard-first).

## Layout expected in the CI repo
Repo root = Orca-iOS-ipa tree (`patches/`, `orca-overlay/`, `wx-overlay/`,
`ios/`, `tools/`) **plus** this `port/` directory and
`.github/workflows/ios-flashforge-ipa.yml` (adapted from step4: Flashforge
profile injection, bundle id `org.orca-flashforge.ios`, display name
Orca-Flashforge, local-network usage string). Needs a GitHub repo to host
CI — not created/pushed; that needs Richie's go-ahead.

## Install: unsigned IPA sideload (Richie's pick)
CI produces an **unsigned** `.ipa`. AltStore/SideStore re-signs it with
your Apple ID at install time — no Apple Developer account, no TestFlight.
Free Apple ID signing expires after **7 days**; the sideload tool refreshes
it (keep the phone reachable to the refresh host / SideStore VPN setup).
App Store distribution is not planned (AGPL-3.0 conflict).

## Pins
- Orca-Flashforge: `c45cc8216c184574c36873314ae7caea67c7a1ad` (1.7.0, SoftFever base 2.3.0)
- Orca-iOS-ipa: `ddd9642bc6a8ca0821a08fa5bf06c3ed92e7e41a`
- Upstream OrcaSlicer pin: `395e070a0e675fd4723f93967cefede730c482d9`
- wxWidgets pin: SoftFever/Orca-deps-wxWidgets `v3.3.2`

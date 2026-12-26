# Orca-Flashforge for iPhone (native IPA + AD5X)

Native iOS port of the Orca-Flashforge slicer, targeting a Flashforge
**AD5X**: slice on the phone, then send to the printer over LAN.
Install route is an **unsigned IPA sideloaded** via AltStore/SideStore
(no Apple Developer account, no TestFlight, no App Store).

Status: **first CI builds not yet proven.** Nothing here has run on a
real iPhone or against a real AD5X yet. AD5X LAN sending is designed
(`port/PORT_PLAN.md`) but **not implemented or hardware-validated**;
the closed FlashNetwork plugin is never fetched or shipped.

## Route (measured, not assumed)

Orca-Flashforge 1.7.0 (`c45cc82…`) is based on SoftFever Orca **2.3.0**.
The proven native iOS port, [Toemeler/Orca-iOS-ipa](https://github.com/Toemeler/Orca-iOS-ipa)
(`ddd9642…`), patches a much newer pinned upstream (`395e070…`).
Dry-running its patch stack against the Flashforge fork: **13/160
patches apply** — rebasing would redo the port. So this repo keeps the
iOS stack intact and **forward-ports the Flashforge delta** onto it:

1. **Profiles** — AD5X machine/filament/process presets injected from
   the pinned fork at CI time (`port/scripts/inject-flashforge-delta.sh`).
2. **Slice proof** — `ios-flashforge-slice-proof.yml`: libslic3r core
   CLI in the iOS simulator slices a cube with the flattened AD5X
   preset; G-code + unknown-key/substitution report are artifacts.
3. **Device IPA** — `ios-flashforge-ipa.yml`: full GUI build for
   iphoneos, unsigned `Orca-Flashforge-iOS.ipa`, bundle id
   `org.orca-flashforge.ios`, iOS 26 deployment target (inherited from
   the upstream port's Liquid Glass usage).
4. **FlashforgeLan agent** (next) — native HTTP-8898 client
   (serial + check code, `/detail`, `/uploadGcode`, `/printGcode`,
   IFS slot mapping) replacing the closed plugin, mirroring the
   upstream BambuLan registration. Python stays a desktop probe
   (`port/tools/ad5x_probe.py`); the fork has no Python plugin system.
5. **iPhone layout/touch pass** — upstream port is iPad/keyboard-first.

Full plan, evidence, and risks: [`port/PORT_PLAN.md`](port/PORT_PLAN.md).

## Run a build

Actions tab → **iOS Orca-Flashforge AD5X slice proof (simulator)** or
**iOS Orca-Flashforge (AD5X) device IPA** → *Run workflow*. Defaults
are the pins above; `flashforge_ref` / `orca_ref` / `wx_ref` /
`ios_min` / `runner` are dispatch inputs. Builds are long (deps +
wxWidgets + GUI on macos-15); caches warm across runs. The IPA
workflow also publishes a GitHub Release with an AltStore/SideStore
`source.json` when it succeeds; the workflow artifact is the fallback.

## Sideload the unsigned IPA

1. Install AltStore or SideStore on the iPhone and pair it with your
   Apple ID (their docs; SideStore needs its local VPN/WireGuard setup
   for on-device refresh).
2. Download `Orca-Flashforge-iOS.ipa` from the latest Release (or add
   the release `source.json` URL as an AltStore/SideStore source).
3. Install it — the sideload tool re-signs with your Apple ID.
   **Free Apple ID signing expires after 7 days**; keep the refresh
   path working (AltServer reachable / SideStore VPN) or re-install.
   A paid developer account stretches this to a year but is optional.
4. First launch: allow Local Network access when prompted (needed
   later for AD5X LAN; slicing itself is fully on-device/offline).

Requires iOS 26+ (deployment target inherited from upstream).

## Layout

Repo root is the Orca-iOS-ipa tree (`patches/`, `orca-overlay/`,
`wx-overlay/`, `ios/`, `tools/`, upstream workflows) plus `port/`
(Flashforge delta: scripts, slice-proof CLI variant, plan, AD5X probe)
and the two `ios-flashforge-*.yml` workflows. Upstream's `ci-logs/`
(166 MB of run screenshots) was not carried over; its README is kept
as `README-orca-ios-ipa.md`, its `PLAN.md`/`HANDOFF.md` as-is.

## License / attribution

AGPL-3.0 (see `LICENSE`), matching upstream. Based on
[Toemeler/Orca-iOS-ipa](https://github.com/Toemeler/Orca-iOS-ipa)
(native iOS port, wxWidgets iOS patches, BambuLan agent),
[SoftFever/OrcaSlicer](https://github.com/SoftFever/OrcaSlicer), and
[spaceWrench380/Orca-Flashforge](https://github.com/spaceWrench380/Orca-Flashforge)
(Flashforge profiles; itself based on Bambu Studio / PrusaSlicer /
Slic3r). wxWidgets portions under the wxWindows licence. The
Flashforge networking plugin is based on non-free FlashForge libraries
and is **not** included.

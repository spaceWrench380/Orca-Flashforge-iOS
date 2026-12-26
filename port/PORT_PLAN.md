# Orca-Flashforge → iPhone (native IPA + AD5X send) — Port Plan

Status 2026-12-25: **clone phase done, route revised on measured evidence.**
Both repos shallow-cloned fresh (hooks neutralized, no repo code executed,
pristine trees clean). Install route settled by Richie: **unsigned IPA
sideload** (AltStore/SideStore re-signs with his Apple ID; free account =
7-day refresh; no Apple Developer/TestFlight, no App Store — AGPL).

## Verified inventory
- **Orca-Flashforge** `c45cc8216c184574c36873314ae7caea67c7a1ad`
  (2026-01-19, merge of 1.7), 386M, 6,582 files. Version 1.7.0,
  app name "Flash Studio", **SoftFever base 2.3.0** (`version.inc`).
- **Orca-iOS-ipa** `ddd9642bc6a8ca0821a08fa5bf06c3ed92e7e41a`, 280M,
  1,614 files. Pins upstream OrcaSlicer `395e070a…` and wxWidgets
  SoftFever/Orca-deps-wxWidgets `v3.3.2`. Patches: step1 8 (Orca core),
  step2 46 (wxWidgets fork), step3 152 (Orca GUI/device, incl. 04xx
  native-UI set); orca-overlay 56 files (38 ES shaders, BambuLan agent),
  wx-overlay 10. Workflows: step1 core-cli (simulator slice), step2 wx,
  step3 GUI, step4 device IPA (macos-15, iphoneos SDK, unsigned IPA +
  release), plus sim-drive/probe/lan-test. HANDOFF.md is a 9,948-line
  run log; latest runs green through the native-UI patch set.
- The pinned upstream is far newer than the fork's 2.3.0 base: fork has
  no `src/libvgcode`, no `src/slic3r/Utils/NetworkAgentFactory.cpp`, no
  `src/OrcaSlicer.cpp` (main is `src/Orca-Flashforge.cpp`), no
  OrcaCloudServiceAgent/TroubleshootDialog/MultiChoiceDialog.

## Patch portability — measured
Sequential `git apply --check` (applying each success, skipping failures,
in a copy; pristine clone untouched; full detail in
`patch-check-results.json`):
- **step1: 3/8 apply** (0005, 0006, 0008). Conflicts: deps/CMakeLists.txt,
  deps/OpenSSL/OpenSSL.cmake, deps/OpenCV/OpenCV.cmake, CMakeLists.txt,
  src/CMakeLists.txt.
- **step2: n/a to Flashforge tree** — targets the wxWidgets fork, which
  the Flashforge fork doesn't change; proven by upstream CI.
- **step3: 10/152 apply.** 86 unique conflict files; top:
  GUI/MainFrame.cpp (36 patches), GUI/ios_webview_support.mm (24, missing
  because its creating patch failed — cascade), GUI/GLCanvas3D.cpp (20),
  GUI/GUI_App.cpp (16), slic3r/CMakeLists.txt (12), libvgcode/* (missing
  upstream feature), GUI/Plater.cpp (7).
Conclusion: rebasing the iOS stack onto the old fork = redoing the port.
**Route: forward-port the Flashforge delta onto pinned upstream + intact
iOS stack** (scaffold in `port/`).

## Flashforge delta inventory (what must move)
- **Profiles/resources (self-contained, milestone 1):**
  `resources/profiles/Flashforge.json` + `resources/profiles/Flashforge/`
  (951 flashforge/ad5x-named files repo-wide, mostly here): AD5X machine
  (0.25/0.4/0.6/0.8 nozzle + base), 74 AD5X filament, 12 AD5X process
  presets, bed model/texture + hotend STLs inside the profile dir,
  `resources/images/ad5x.png`. Injection script written and tested
  locally against a copy (`port/scripts/inject-flashforge-delta.sh`).
  Risk: 2.3-era preset keys vs newer upstream config schema — simulator
  slice with AD5X profile is the proof.
- **Device/GUI code:** `src/slic3r/GUI/FlashForge/` — 76 files, ~33k
  lines (MaterialStation, AmsMappingWidgets, DeviceListPanel,
  MultiComMgr, ComConnection/ComWanConn, camera, login…). Written
  against 2.3 APIs; port only the subset the AD5X flow needs, adapted.
- **Networking:** closed FlashNetwork SDK via
  `GUI/FlashForge/FlashNetwork.h` (C API: fnet_* structs incl.
  material_mapping, send_gcode, matl_station_ctrl) +
  `FlashNetworkIntfc.{h,cpp}`. Cannot ship on iOS. Replace with native
  `FlashforgeLan` agent mirroring BambuLan's registration (upstream
  patch 0335/0355 pattern; fork's Bambu agent is dlopen'd
  `NetworkAgent.cpp`, which iOS forbids for downloaded dylibs).
- **PrintHost:** `src/slic3r/Utils/Flashforge.{hpp,cpp}` — legacy TCP
  (~M601/~M640/~M119/~M29) upload host; superseded by HTTP LAN design.
- **No Python plugin system** in the fork (grep-verified): Python stays
  desktop-prototype-only, logic ported native. (Prior art: ben0551
  MIT plugin + flashforge-python-api, neither AD5X-hardware-validated;
  `tools/ad5x_probe.py` prototype written, never run on a printer.)
- Scattered config hooks: libslic3r Config/PrintConfig/GCode/PresetBundle
  and GUI files reference Flashforge — audit during delta port.

## AD5X LAN design (HTTP 8898) [web-documented, hardware-validate]
LAN-only mode; serialNumber+checkCode JSON auth, header auth on
/uploadGcode. POST /detail (status/temps/progress/IFS, pid 0x38=AD5X),
/gcodeList (+AD5X-only gcodeListDetail), /uploadGcode multipart with
string-boolean headers + Base64 materialMappings, /printGcode with
useMatlStation + 5-field mappings (toolId 0-based, slotId 1-based),
/control jobCtl pause/continue/cancel — always confirm via /detail
(/control returns Success even when ignoring). Upload extracted plain
.gcode, not .gcode.3mf bundle. Manual IP first; Keychain for
serial/checkCode; iOS Local Network permission + ATS exception for
http://<printer>:8898. Validate attended: detail → upload-only →
single-tool print → multi-tool IFS → pause/resume/cancel.

## Staged milestones
1. ✅ Clone/inventory/patch-check; scaffold `port/` (adapted step4
   workflow — YAML-valid, never run; injection script tested locally).
2. CI repo (needs Richie's GitHub + push go-ahead): Orca-iOS-ipa tree +
   `port/`; run step1-style simulator build with Flashforge profiles
   injected; **slice STL with AD5X profile → G-code artifact** = first proof.
3. Device IPA from adapted workflow; sideload unsigned IPA on Richie's
   iPhone (7-day free-signing refresh); GUI smoke on phone screen.
4. FlashforgeLan agent + minimal device page; AD5X validation sequence
   above (needs printer LAN details entered on-device, never in chat).
5. iPhone layout/touch pass; FlashForge GUI subset (material station /
   AMS mapping) as needed.

## Risks
- Preset-schema drift 2.3 → pinned upstream (milestone 2 proof point).
- FlashForge GUI code API drift; scope creep — keep subset minimal.
- AD5X send/mapping fields documented + mock-tested by others, not
  confirmed on real AD5X; firmware version matters.
- iPhone screen vs desktop UI density; slicing perf/memory unknown.
- CI build time/cache behavior inherited from upstream workflow.

## Open questions for Richie
- iPhone model + iOS version.
- GitHub repo to host CI (no push without go-ahead).
- AD5X firmware version; LAN-only mode on? (check code stays off chat.)

#!/usr/bin/env python3
"""AD5X LAN prototype — validate the documented Flashforge HTTP API (port 8898)
from a desktop on the same LAN before porting the logic into the iOS app.

Stdlib only. Credentials come from the environment, never from argv/logs:
    AD5X_HOST=192.168.1.50 AD5X_SERIAL=... AD5X_CHECK_CODE=... \
        python3 ad5x_probe.py detail

Commands:
    detail                       POST /detail   (status, temps, IFS slots)
    list                         POST /gcodeList
    upload FILE [--print] [--level] [--map TOOL:SLOT:MATERIAL:#TOOLCOLOR:#SLOTCOLOR ...]
                                 POST /uploadGcode (multipart, header auth)
    print FILENAME [--level] [--map ...]
                                 POST /printGcode (file already on printer)
    job pause|continue|cancel    POST /control jobCtl_cmd, then re-read /detail

Notes (community-documented protocol, Parallel-7/flashforge-api-docs):
- Printer must be in LAN-only mode; serial + check code are on the printer screen.
- /control answers Success even for ignored commands -> always confirm via /detail.
- materialMappings: toolId 0-based, slotId 1-based, five fields per entry.
  On /uploadGcode the mapping goes in a Base64-encoded JSON header.
- Orca .gcode.3mf bundles: extract Metadata/plate_1.gcode and upload plain
  .gcode (firmware fails to start bundles on some models). This script takes
  a plain .gcode file; extraction is left to the caller for now.
- Do NOT paste the check code into chat/logs. It is a LAN credential.
"""
import argparse
import base64
import json
import os
import sys
import urllib.request
import uuid

PORT = 8898


def env(name):
    v = os.environ.get(name)
    if not v:
        sys.exit(f"missing env var {name} (host/serial/check code stay out of argv)")
    return v


def post_json(host, path, body, timeout=10):
    req = urllib.request.Request(
        f"http://{host}:{PORT}{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def auth_body(serial, code, **extra):
    return {"serialNumber": serial, "checkCode": code, **extra}


def parse_maps(specs):
    maps = []
    for s in specs or []:
        tool, slot, material, tcolor, scolor = s.split(":")
        maps.append({
            "toolId": int(tool),          # 0-based
            "slotId": int(slot),          # 1-based
            "materialName": material,
            "toolMaterialColor": tcolor,
            "slotMaterialColor": scolor,
        })
    return maps


def show(resp):
    print(json.dumps(resp, indent=2))
    if resp.get("code") not in (0, None):
        sys.exit(f"printer returned code={resp.get('code')}: {resp.get('message')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detail")
    sub.add_parser("list")
    up = sub.add_parser("upload")
    up.add_argument("file")
    up.add_argument("--print", action="store_true", dest="print_now")
    up.add_argument("--level", action="store_true")
    up.add_argument("--map", action="append", dest="maps",
                    help="TOOL:SLOT:MATERIAL:#TOOLCOLOR:#SLOTCOLOR (repeatable)")
    pr = sub.add_parser("print")
    pr.add_argument("filename")
    pr.add_argument("--level", action="store_true")
    pr.add_argument("--map", action="append", dest="maps")
    jb = sub.add_parser("job")
    jb.add_argument("action", choices=["pause", "continue", "cancel"])
    a = ap.parse_args()

    host, serial, code = env("AD5X_HOST"), env("AD5X_SERIAL"), env("AD5X_CHECK_CODE")

    if a.cmd == "detail":
        show(post_json(host, "/detail", auth_body(serial, code)))
    elif a.cmd == "list":
        show(post_json(host, "/gcodeList", auth_body(serial, code)))
    elif a.cmd == "job":
        show(post_json(host, "/control", auth_body(serial, code, payload={
            "cmd": "jobCtl_cmd", "args": {"jobID": "", "action": a.action}})))
        print("confirming via /detail (control Success is not proof):")
        show(post_json(host, "/detail", auth_body(serial, code)))
    elif a.cmd == "print":
        maps = parse_maps(a.maps)
        body = auth_body(serial, code, fileName=a.filename,
                         levelingBeforePrint=bool(a.level))
        if maps:
            body.update(useMatlStation=True, gcodeToolCnt=len(maps),
                        materialMappings=maps, flowCalibration=False,
                        firstLayerInspection=False, timeLapseVideo=False)
        show(post_json(host, "/printGcode", body))
    elif a.cmd == "upload":
        data = open(a.file, "rb").read()
        name = os.path.basename(a.file)
        maps = parse_maps(a.maps)
        boundary = "----ad5x" + uuid.uuid4().hex
        payload = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="gcodeFile"; filename="{name}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "serialNumber": serial,
            "checkCode": code,
            "fileSize": str(len(data)),
            "printNow": "true" if a.print_now else "false",
            "levelingBeforePrint": "true" if a.level else "false",
            "flowCalibration": "false",
            "useMatlStation": "true" if maps else "false",
            "gcodeToolCnt": str(len(maps)),
            "materialMappings": base64.b64encode(
                json.dumps(maps).encode()).decode() if maps else "[]",
            "firstLayerInspection": "false",
            "timeLapseVideo": "false",
        }
        req = urllib.request.Request(
            f"http://{host}:{PORT}/uploadGcode", data=payload,
            headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=120) as r:
            show(json.loads(r.read().decode()))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Export the touchscreen slot's browser-safe LCD layout from Harmony NG."""

import argparse
import base64
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


def export_layout(config_dir, slot, hub_address=None):
    entries = json.loads((config_dir / ".storage/core.config_entries").read_text(encoding="utf-8"))
    matches = [
        entry["data"] for entry in entries["data"]["entries"]
        if entry["domain"] == "harmony_ng" and not entry.get("disabled_by")
        and (hub_address is None or entry["data"].get("host") == hub_address)
    ]
    if len(matches) != 1:
        raise SystemExit("Expected one enabled Harmony NG hub. Use --hub to choose its configured address.")
    hub = matches[0]
    host = hub["host"]
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    base = f"http://{host}:{hub.get('port', 8089)}"
    headers = {"Authorization": "Bearer " + hub["token"]} if hub.get("token") else {}

    def read(path, limit=None):
        with urlopen(Request(base + path, headers=headers), timeout=12) as response:
            return response.read(limit)

    activities = json.loads(read("/api/activities"))["activities"]
    devices = json.loads(read("/api/devices"))["devices"]
    mapping = json.loads(read(f"/api/rf-mapping?slot={slot}"))
    remote = json.loads(read(f"/api/rf/remote-config?slot={slot}"))
    fields = ("label", "deviceId", "command", "icon", "iconOnly", "width", "confirm",
              "action", "minutes", "activityId")

    def binding(value):
        return {key: value[key] for key in fields if key in value}

    def buttons(page, field):
        return [binding(value) for value in page.get(field, [])]

    pages = []
    for activity in sorted(activities, key=lambda item: item.get("order", 0)):
        page = mapping["activities"].get(str(activity["id"]), {})
        pages.append({
            "id": str(activity["id"]),
            "name": activity["name"],
            "icon": activity.get("icon", ""),
            "keys": {
                key: binding(value) for key, value in page.items()
                if isinstance(value, dict) and (value.get("command") or value.get("action"))
            },
            "buttons": buttons(page, "screen_buttons"),
            "favorites": buttons(page, "favorites") if page.get("favoritesEnabled", True) else [],
            "favoritesIconOnly": page.get("favoritesIconOnly", False),
            "channelsFirst": page.get("channelsFirst", False),
            "layout": page.get("screenButtonLayout", ""),
            "numpadDevice": page.get("numpadDevice"),
            "numpadDisabled": page.get("numpadDisabled", False),
        })

    inventory = []
    for device in devices:
        device_id = str(device["id"])
        page = mapping.get("devices", {}).get(device_id, {})
        inventory.append({
            "id": device_id,
            "name": device["name"],
            "icon": device.get("icon", ""),
            "commands": (
                buttons(page, "screen_buttons") if "screen_buttons" in page else
                [{"deviceId": device_id, "command": cmd["name"]} for cmd in device["commands"]]
            ),
        })

    icons = {}
    all_buttons = (
        [button for page in pages for button in page["buttons"] + page["favorites"]]
        + [command for device in inventory for command in device["commands"]]
    )
    icon_names = {item["icon"] for item in all_buttons + pages + inventory if item.get("icon")}
    for icon in sorted(icon_names):
        if not icon.lower().endswith(".png") or "/" in icon or "\\" in icon:
            continue
        try:
            image = read("/assets/icons/" + quote(icon, safe=""), 16385)
        except HTTPError as error:
            if error.code != 404:
                raise
            continue
        if len(image) <= 16384 and image.startswith(b"\x89PNG\r\n\x1a\n"):
            icons[icon] = "data:image/png;base64," + base64.b64encode(image).decode("ascii")

    return {
        "slot": slot,
        "numpadEnabled": bool(remote.get("numpadEnabled", True)),
        "confirmActivity": bool(remote.get("confirmActivity", False)),
        "activities": pages,
        "devices": inventory,
        "icons": icons,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, required=True)
    parser.add_argument("--slot", type=int, default=1, choices=range(1, 7))
    parser.add_argument("--hub", help="Hub address as configured in Home Assistant")
    parser.add_argument("--output", type=Path, help="Write the layout to this file instead of stdout")
    args = parser.parse_args()
    layout = json.dumps(export_layout(args.config_dir, args.slot, args.hub),
                        ensure_ascii=True, separators=(",", ":"))
    if args.output:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent,
                                delete=False) as output:
            output.write(layout + "\n")
        filename = Path(output.name)
        try:
            filename.chmod(0o644)
            filename.replace(args.output)
        finally:
            filename.unlink(missing_ok=True)
    else:
        print(layout)

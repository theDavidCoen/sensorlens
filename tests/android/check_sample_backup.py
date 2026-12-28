#!/usr/bin/env python3
"""Validate the emulator job sample-backup.json proving artifact.

The file must be the JSON backup written by the Android app, not an adb
run-as error captured after Gradle uninstalled the package.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

KIT_KEYS = (
    "v",
    "bodyId",
    "owned",
    "wish",
    "manual",
    "lastCalc",
    "guideRead",
    "exif",
    "example",
    "showWish",
    "kits",
    "activeKitId",
    "theme",
)
BODY_ID = re.compile(r"^[a-z0-9-]{1,60}$")
LENS_U = re.compile(r"^/scheda-prodotto/.{1,160}$")
MANUAL_ID = re.compile(r"^m-[a-z0-9-]{1,40}$")
KIT_ID = re.compile(r"^k-[a-z0-9-]{1,40}$")


def fail(message: str) -> int:
    print("sample-backup.json is invalid: %s" % message)
    return 1


def clean_body_id(value) -> bool:
    return isinstance(value, str) and BODY_ID.fullmatch(value) is not None and value not in {
        "constructor",
        "prototype",
        "tostring",
        "__proto__",
    }


def valid_ref(item) -> bool:
    if not isinstance(item, dict):
        return False
    if "u" in item:
        return isinstance(item.get("u"), str) and LENS_U.match(item["u"]) is not None
    if "id" in item:
        return isinstance(item.get("id"), str) and MANUAL_ID.fullmatch(item["id"]) is not None
    return False


def valid_bodies(bodies) -> str | None:
    if not isinstance(bodies, dict):
        return "bodies must be an object"
    if set(bodies) != {"v", "owned", "wish"}:
        return "bodies keys must be v, owned and wish"
    if bodies.get("v") != 1:
        return "bodies.v must be 1"
    for name in ("owned", "wish"):
        rows = bodies.get(name)
        if not isinstance(rows, list):
            return "bodies.%s must be a list" % name
        for item in rows:
            if not clean_body_id(item):
                return "bodies.%s contains an invalid id" % name
    return None


def validate_text(text: str) -> str | None:
    if text is None:
        return "file is missing"
    stripped = text.strip()
    if not stripped:
        return "file is empty"
    if stripped.startswith("run-as:") or "unknown package" in stripped:
        return "file is an adb run-as error, not a backup"
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as err:
        return "file is not valid JSON: %s" % err
    if not isinstance(doc, dict) or not doc:
        return "JSON root must be a non-empty object"
    missing = [key for key in KIT_KEYS if key not in doc]
    if missing:
        return "missing keys: %s" % ", ".join(missing)
    if doc.get("v") not in (1, 2):
        return "v must be 1 or 2"
    body_id = doc.get("bodyId")
    if body_id is not None and not clean_body_id(body_id):
        return "bodyId is invalid"
    if not isinstance(doc.get("owned"), list) or not doc["owned"]:
        return "owned must be a non-empty list of kit lenses"
    if not all(valid_ref(item) for item in doc["owned"]):
        return "owned contains an invalid lens reference"
    if not isinstance(doc.get("wish"), list) or not all(valid_ref(item) for item in doc["wish"]):
        return "wish must be a list of lens references"
    if not isinstance(doc.get("manual"), list):
        return "manual must be a list"
    if not isinstance(doc.get("guideRead"), list):
        return "guideRead must be a list"
    if not isinstance(doc.get("example"), bool) or not isinstance(doc.get("showWish"), bool):
        return "example and showWish must be booleans"
    if doc.get("theme") not in ("light", "dark"):
        return "theme must be light or dark"
    if doc.get("v") == 2:
        kits = doc.get("kits")
        if not isinstance(kits, list) or not kits:
            return "v2 kits must be a non-empty list"
        for kit in kits:
            if not isinstance(kit, dict) or not KIT_ID.fullmatch(str(kit.get("id") or "")):
                return "kits contains an invalid kit id"
        if not KIT_ID.fullmatch(str(doc.get("activeKitId") or "")):
            return "activeKitId is invalid"
    if "targets" not in doc or not isinstance(doc.get("targets"), dict):
        return "targets object is required"
    if "bodies" in doc:
        problem = valid_bodies(doc.get("bodies"))
        if problem:
            return problem
    return None


def validate_path(path: Path) -> int:
    if not path.is_file():
        return fail("%s is missing" % path)
    text = path.read_text(encoding="utf-8", errors="replace")
    problem = validate_text(text)
    if problem:
        return fail(problem)
    print("sample-backup.json is a valid SensorLens backup (%s bytes)" % path.stat().st_size)
    return 0


def self_test() -> int:
    good = {
        "v": 2,
        "bodyId": "sony-a6700",
        "owned": [{"u": "/scheda-prodotto/sony-fe-85mm-f1-4-gm-ii/", "kitId": "k-sony"}],
        "wish": [],
        "manual": [],
        "lastCalc": None,
        "guideRead": [],
        "exif": None,
        "example": False,
        "showWish": True,
        "kits": [{"id": "k-sony", "bodyId": "sony-a6700", "sys": "sony"}],
        "activeKitId": "k-sony",
        "theme": "light",
        "targets": {},
        "bodies": {"v": 1, "owned": ["sony-a6700"], "wish": []},
    }
    cases = [
        ("valid backup", json.dumps(good), None),
        ("empty file", "", "file is empty"),
        ("run-as error", "run-as: unknown package: it.sensorlens.app\n", "adb run-as error"),
        ("not json", "not-json", "not valid JSON"),
        ("missing owned", json.dumps({**good, "owned": []}), "owned must be a non-empty list"),
        ("bad bodies", json.dumps({**good, "bodies": {"v": 1, "owned": ["Bad"], "wish": []}}), "invalid id"),
    ]
    failed = 0
    for name, text, expect in cases:
        problem = validate_text(text)
        if expect is None:
            ok = problem is None
        else:
            ok = problem is not None and expect in problem
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else " -> %s" % problem))
        if not ok:
            failed += 1
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-test":
        return self_test()
    if len(argv) != 2:
        print("usage: check_sample_backup.py [--self-test|PATH]")
        return 2
    return validate_path(Path(argv[1]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

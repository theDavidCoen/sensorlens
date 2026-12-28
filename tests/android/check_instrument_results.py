#!/usr/bin/env python3
"""Fail the emulator job when a package filter selects nothing or the wrong tests.

The smoke report must contain at least as many cases as @Test methods under smoke/
and no case outside it.sensorlens.app.smoke. The debug report must contain no smoke
case and at least as many cases as @Test methods under full/.
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main():
    kind = sys.argv[1]
    source = Path(sys.argv[2])
    reports = Path(sys.argv[3])
    methods = 0
    for path in source.rglob("*.kt"):
        methods += len(re.findall(r"@Test\b", path.read_text(encoding="utf-8")))
    cases = []
    if reports.is_dir():
        for path in reports.rglob("*.xml"):
            try:
                root = ET.parse(path).getroot()
            except ET.ParseError:
                continue
            for case in root.iter("testcase"):
                cases.append(case.get("classname") or "")
    print("%s methods %s cases %s" % (kind, methods, len(cases)))
    if methods < 1 or len(cases) < methods:
        print("the instrumentation filter selected fewer tests than the sources")
        return 1
    if kind == "smoke":
        bad = [name for name in cases if not name.startswith("it.sensorlens.app.smoke")]
    else:
        bad = [name for name in cases if (not name.startswith("it.sensorlens.app.full")) or ".smoke" in name]
    if bad:
        print("unexpected test classes: %s" % bad[:12])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

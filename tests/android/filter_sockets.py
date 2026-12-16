#!/usr/bin/env python3
"""Filter /proc/net/tcp and tcp6 the way SocketFilter.kt does.

The emulator job samples those files and keeps only the app uid. The only
allowed remote endpoints are the IPv4 loopback forms of 127.0.0.1 port 8443.
An empty kept set is a failure. --self-test runs the same fixtures as the JVM test.
"""
import argparse
import sys

IPV4 = "0100007F:20FB"
IPV6_MAPPED = "0000000000000000FFFF00000100007F:20FB"
IPV6_LOOPBACK = "00000000000000000000000001000000:20FB"


def judge(lines, uid):
    if not uid:
        return False, "missing uid", 0
    kept = 0
    for line in lines:
        parts = line.strip().split()
        if len(parts) < 8:
            continue
        if parts[0] == "sl" or parts[1] == "local_address":
            continue
        row_uid = parts[7]
        if row_uid != uid:
            continue
        remote = parts[2]
        if remote.endswith(":0000") and set(remote.split(":", 1)[0]) <= {"0"}:
            continue
        if remote.lower() == IPV4.lower() or remote.lower() == IPV6_MAPPED.lower():
            kept += 1
            continue
        return False, "forbidden remote %s" % remote, kept
    if kept == 0:
        return False, "empty sample", 0
    return True, "ok", kept


def _row(local, remote, uid):
    return "0: %s %s 01 00000000:00000000 00:00000000 00000000 %s 0 0 1 0000000000000000 100 0 0 10 0" % (
        local, remote, uid,
    )


def self_test():
    uid = "10234"
    lines = [
        "sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode",
        _row("0100007F:1F90", "00000000:0000", uid),
        _row("0100007F:1F90", IPV4, uid),
        _row("00000000000000000000000000000000:20FB", IPV6_MAPPED, uid),
        _row("0100007F:0050", "0200A8C0:01BB", "99999"),
    ]
    ok, reason, kept = judge(lines, uid)
    assert ok and kept == 2, (ok, reason, kept)
    bad, why, _ = judge([_row("0100007F:20FB", "0200A8C0:01BB", uid)], uid)
    assert not bad and why.startswith("forbidden"), why
    loop, why6, _ = judge([_row("00000000000000000000000000000000:20FB", IPV6_LOOPBACK, uid)], uid)
    assert not loop, why6
    empty_ok, empty_why, _ = judge([], uid)
    assert not empty_ok and empty_why == "empty sample", empty_why
    other_ok, other_why, _ = judge([_row("0100007F:20FB", IPV4, "1")], uid)
    assert not other_ok and other_why == "empty sample", other_why
    missing_ok, missing_why, _ = judge(lines, "")
    assert not missing_ok and missing_why == "missing uid", missing_why
    print("socket filter self-test passed")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    parser = argparse.ArgumentParser()
    parser.add_argument("--uid", required=True)
    parser.add_argument("--sample", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    with open(args.sample, encoding="utf-8", errors="replace") as fh:
        lines = fh.readlines()
    ok, reason, kept = judge(lines, args.uid)
    kept_rows = []
    for line in lines:
        parts = line.strip().split()
        if len(parts) < 8 or parts[7] != args.uid:
            continue
        remote = parts[2]
        if remote.lower() in (IPV4.lower(), IPV6_MAPPED.lower()):
            kept_rows.append(line if line.endswith("\n") else line + "\n")
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("uid %s\nverdict %s\nreason %s\nkept %s\n" % (args.uid, "ok" if ok else "fail", reason, kept))
        fh.writelines(kept_rows)
    print("socket filter: %s (%s, kept %s)" % ("ok" if ok else "not-ok", reason, kept))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

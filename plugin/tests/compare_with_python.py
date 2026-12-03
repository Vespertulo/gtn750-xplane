"""Check that the native plugin answers like the Python bridge.

Writes the demo navigation database (demo.write_navdata) into a temporary X-Plane-like folder, starts
server.py on it (port 8750) and the plugin's desktop test server (port 8751, stub XPLM), asks both the
same navigation and map questions, then drives flight plan edits through the plugin and checks each
result against navigation.make_edit.

    python plugin/tests/compare_with_python.py <path to gtn750_test_server>
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
import demo  # noqa: E402
import navigation  # noqa: E402

PY, CPP = "http://127.0.0.1:8750", "http://127.0.0.1:8751"


def fetch(base, path, body=None):
    req = urllib.request.Request(base + path, data=body, method="POST" if body else "GET", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(), r.reason
    except urllib.error.HTTPError as e:
        return e.code, "", b"", e.reason


def same(a, b, where, out):
    if isinstance(a, float) or isinstance(b, float):
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))) or abs(a - b) > 1e-6 * max(1, abs(a)):
            out.append(f"{where}: {a!r} != {b!r}")
        return
    if type(a) is not type(b):
        out.append(f"{where}: {type(a).__name__} != {type(b).__name__}")
    elif isinstance(a, dict):
        if set(a) != set(b):
            out.append(f"{where}: keys differ {sorted(set(a) ^ set(b))}")
        for k in a.keys() & b.keys():
            same(a[k], b[k], f"{where}.{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{where}: length {len(a)} != {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            same(x, y, f"{where}[{i}]", out)
    elif a != b:
        out.append(f"{where}: {a!r} != {b!r}")


def wait(base):
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/airports?q=M", timeout=1)
            return
        except OSError:
            time.sleep(0.2)
    raise SystemExit(f"{base} did not start")


def main(binary):
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        install, plugin = Path(tmp) / "X-Plane 12", Path(tmp) / "plugins" / "GTN750"
        demo.write_navdata(install)
        (plugin / "lin_x64").mkdir(parents=True)
        (plugin / "web").symlink_to(REPO, target_is_directory=True)
        (plugin / "settings.txt").write_text("port=8751\n")
        env = dict(os.environ, GTN_XPLANE=str(install) + "/", GTN_PLUGIN_PATH=str(plugin / "lin_x64" / "GTN750.xpl"))
        servers = [subprocess.Popen([sys.executable, "server.py", str(install)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
                   subprocess.Popen([binary], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
        try:
            wait(PY)
            wait(CPP)
            paths = ["/", "/g5", "/avionics", "/g5.js", "/cockpit.js", "/pairing.js", "/gtn.css", "/coast.json", "/mpda-rnp04.pdf", "/nope",
                     "/airports?q=", "/airports?q=M", "/airports?q=david", "/procedure", "/procedure?airport=NOPE", "/procedure?airport=MPDA&approach=NOPE",
                     "/terminal?airport=MPDA&family=SID", "/terminal?airport=MPDA&family=STAR", "/terminal?airport=MPDA&family=X",
                     "/map/layout/MPDA", "/map/layout/NOPE", "/map/airports/8/-83", "/map/fixes/8/-83", "/map/fixes/9/-83", "/map/context/8/-83",
                     "/map/context/0/0", "/map/water/8/-83", "/map/terrain/0/-90", "/elevation?lat=8&lon=-83",
                     "/points?q=D&lat=8.4&lon=-82.4", "/points?q=DAV&lat=8.4&lon=-82.4&kind=3", "/points?q=E&lat=8.4&lon=-82.4&kind=11",
                     "/points?lat=8.4&lon=-82.4&nearest=1&info=1", "/points?lat=8.4&lon=-82.4&nearest=1&kind=1&info=1", "/points?q=x&lat=99&lon=0"]
            for code in demo.AIRPORTS:
                paths += [f"/procedure?airport={code}", f"/map/layout/{code}", f"/points?q={code}&lat=8&lon=-82&kind=1&info=1"]
                status, _, body, _ = fetch(PY, f"/procedure?airport={code}")
                if status == 200:
                    paths += [f"/procedure?airport={code}&approach={urllib.parse.quote(a)}" for a in json.loads(body)["approaches"]]
            for path in paths:
                s1, t1, b1, _ = fetch(PY, path)
                s2, t2, b2, _ = fetch(CPP, path)
                diffs = []
                if s1 != s2:
                    diffs.append(f"status {s1} != {s2}")
                elif s1 == 200 and "json" in t1:
                    same(json.loads(b1), json.loads(b2), "", diffs)
                elif s1 == 200 and b1 != b2:
                    diffs.append("bytes differ")
                if diffs:
                    failures.append(f"{path}: " + "; ".join(diffs[:5]))
            print(f"{len(paths)} requests compared")

            # Flight plan edits: the stub GPS keeps the plan the plugin loads, so /route shows the result.
            def get(path):
                return json.loads(fetch(CPP, path)[2])

            raw = "I\n1100 Version\nCYCLE 2406\nNUMENR 0\n"

            def point(ident, kind):
                row = next(r for r in get(f"/points?q={ident}&lat=8.4&lon=-82.4&kind={kind}") if r["id"] == ident)
                return {k: row[k] for k in ("id", "kind", "lat", "lon")}

            edits = [({"op": "origin", "point": point("MPDA", 1)}, 204), ({"op": "destination", "point": point("MPBO", 1)}, 204),
                     ({"op": "insert", "index": 1, "point": point("DAV", 3)}, 204), ({"op": "insert", "index": 0, "point": point("DAV", 3)}, 400),
                     ({"op": "along", "index": 1, "nm": 5}, 204), ({"op": "move", "index": 1, "step": 1}, 204),
                     ({"op": "hold", "point": point("DAV", 3), "course": 40, "turn": "L", "minutes": 1.5, "kt": 90, "magVar": -4}, 204),
                     ({"op": "remove-hold"}, 204), ({"op": "remove", "index": 2}, 204), ({"op": "bogus"}, 400)]
            for msg, expect in edits:
                revision = get("/route")["revision"]
                status, _, _, reason = fetch(CPP, "/control", json.dumps(dict(msg, action="route", revision=revision)).encode())
                if status != expect:
                    failures.append(f"route {msg['op']}: status {status} ({reason}), expected {expect}")
                    continue
                if status == 204:
                    raw = navigation.make_edit(install, raw, msg)
                    _, want = navigation.route_state(raw + "\n--GPS--\n")
                    got = get("/route")
                    diffs = []
                    same(want["enroute"], got["enroute"], "enroute", diffs)
                    same(want["fields"], got["fields"], "fields", diffs)
                    if diffs:
                        failures.append(f"route {msg['op']}: " + "; ".join(diffs[:5]))
            status, _, _, reason = fetch(CPP, "/control", json.dumps({"action": "route", "revision": "old", "op": "remove", "index": 1}).encode())
            if (status, reason) != (409, "Flight plan changed. Reopen Flight Plan"):
                failures.append(f"stale revision: {status} {reason}")
            print(f"{len(edits) + 1} flight plan edits checked")
        finally:
            for s in servers:
                s.terminate()
                s.wait(timeout=10)
    for f in failures:
        print("FAIL", f)
    print("OK" if not failures else f"{len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

"""Operate the installed GTN trainer through a loopback Appium server."""
import argparse
import base64
import json
from pathlib import Path
from time import time_ns
from urllib.request import Request, urlopen

BUNDLE = "com.digitalcyclone.GTN"
RUN = Path(__file__).parent / "captures"
SESSION = RUN / ".session"


def api(method, path, body=None):
    request = Request("http://127.0.0.1:4723" + path, method=method,
                      data=json.dumps(body).encode() if body is not None else None,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=240) as reply:
        return json.load(reply)["value"]


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    start.add_argument("udid")
    start.add_argument("team")
    commands.add_parser("observe")
    tap = commands.add_parser("tap")
    tap.add_argument("x", type=float)
    tap.add_argument("y", type=float)
    tap.add_argument("--hold", type=float, help="hold duration in seconds")
    commands.add_parser("stop")
    args = parser.parse_args()
    RUN.mkdir(exist_ok=True)
    if args.command == "start":
        caps = {"platformName": "iOS", "appium:automationName": "XCUITest",
                "appium:udid": args.udid, "appium:xcodeOrgId": args.team,
                "appium:xcodeSigningId": "Apple Development", "appium:noReset": True,
                "appium:allowProvisioningDeviceRegistration": True, "appium:showXcodeLog": True,
                "appium:updatedWDABundleId": f"dev.gtntrainer.t{args.team.lower()}.wda",
                "appium:bundleId": BUNDLE, "appium:newCommandTimeout": 900}
        result = api("POST", "/session", {"capabilities": {"alwaysMatch": caps}})
        SESSION.write_text(result["sessionId"])
    path = "/session/" + SESSION.read_text().strip()
    if args.command == "stop":
        api("DELETE", path)
        SESSION.unlink()
        return
    def mobile(command, params):
        return api("POST", path + "/execute/sync", {"script": "mobile: " + command, "args": [params]})
    def require_trainer():
        if mobile("activeAppInfo", {})["bundleId"] != BUNDLE:
            raise SystemExit("GTN Trainer must be in the foreground.")
    require_trainer()
    if args.command == "tap":
        if not (0 <= args.x < 1 and 0 <= args.y < 1):
            parser.error("x and y are fractions of screen width and height in [0,1)")
        size = api("GET", path + "/window/rect")
        point = {"x": int(args.x * size["width"]), "y": int(args.y * size["height"])}
        if args.hold is None:
            mobile("tap", point)
        elif 0 < args.hold <= 10:
            mobile("touchAndHold", {**point, "duration": args.hold})
        else:
            parser.error("hold duration must be in (0, 10] seconds")
        require_trainer()
    prefix = RUN / str(time_ns())
    prefix.with_suffix(".png").write_bytes(base64.b64decode(api("GET", path + "/screenshot"), validate=True))
    prefix.with_suffix(".xml").write_text(api("GET", path + "/source"))
    print(prefix.with_suffix(".png"))


if __name__ == "__main__":
    main()

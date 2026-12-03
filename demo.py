"""Demo mode: run the panel without X-Plane, for trying the tablet UI.

`python server.py --demo` writes a small sample navigation database (David, Panama and a few airports
around it) in X-Plane's own file formats into a temporary folder, and replaces the simulator with a
simulated Cessna 172 that flies the RNAV 04 approach into MPDA, the missed approach and the hold at
ESLEK, then starts over. The rest of the bridge runs unchanged: the panel reads the same endpoints,
and keys, knobs, radios and flight plan edits act on the simulated aircraft.

The sample data is approximate and partly made up. It is for trying the panel, not for navigation.
"""
import atexit
import base64
import math
import shutil
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs

import cockpit

MAG_VAR = 4.0  # magnetic = true + MAG_VAR (4° W at David)
CYCLE = "DEMO"
ACF = "Aircraft/Laminar Research/Cessna 172 SP/Cessna_172SP_G1000.acf"


# ---------------------------------------------------------------- geometry (flat earth is plenty here)

def offset(lat, lon, bearing, nm):
    r = math.radians(bearing)
    return lat + nm*math.cos(r)/60, lon + nm*math.sin(r)/(60*math.cos(math.radians(lat)))


def vector(a, b):
    """East and north NM from a to b."""
    k = math.cos(math.radians((a[0]+b[0])/2))
    return (b[1]-a[1])*60*k, (b[0]-a[0])*60


def distance(a, b):
    return math.hypot(*vector(a, b))


def bearing(a, b):
    x, y = vector(a, b)
    return math.degrees(math.atan2(x, y)) % 360


def wrap180(angle):
    return (angle+180) % 360-180


# ---------------------------------------------------------------- sample navigation data

# ident: (lat, lon, elevation ft, name, city, country, runway ids, runway true heading, length m, width m, [(kind, kHz, label)])
AIRPORTS = {
    "MPDA": (8.3910, -82.4350, 89, "Enrique Malek Intl", "David", "PAN Panama", ("04", "22"), 38, 2590, 45,
             [(1050, 132500, "ATIS"), (1053, 121700, "GND"), (1054, 118700, "TWR"), (1055, 133000, "PANAMA CTR")]),
    "MPBO": (9.3409, -82.2508, 10, "Bocas del Toro Intl", "Bocas del Toro", "PAN Panama", ("08", "26"), 80, 1500, 30,
             [(1051, 122800, "CTAF")]),
    "MPCH": (9.4590, -82.5168, 19, "Capitan Manuel Nino Intl", "Changuinola", "PAN Panama", ("03", "21"), 30, 1100, 23,
             [(1051, 122800, "CTAF")]),
    "MRGF": (8.6540, -83.1822, 49, "Golfito", "Golfito", "CRI Costa Rica", ("09", "27"), 92, 1400, 23,
             [(1051, 123300, "CTAF")]),
    "MRPM": (8.9510, -83.4686, 49, "Palmar Sur", "Palmar Sur", "CRI Costa Rica", ("05", "23"), 50, 1400, 23,
             [(1051, 123300, "CTAF")]),
}


def runway_ends(code):
    lat, lon, _, _, _, _, _, heading, length, _, _ = AIRPORTS[code]
    half = length/1852/2
    return offset(lat, lon, heading+180, half), offset(lat, lon, heading, half)


RW04, RW22 = runway_ends("MPDA")
# RNP RWY 04 at MPDA, laid out from the chart: final 042° M, FAF DILUT 5 NM, IF CRUSH 10 NM,
# T-bar IAFs ENLIX and ESLEK 6 NM either side of CRUSH, missed approach hold at ESLEK.
DILUT = offset(*RW04, 218, 5)
CRUSH = offset(*RW04, 218, 10)
ENLIX = offset(*CRUSH, 308, 6)
ESLEK = offset(*CRUSH, 128, 6)
TERMINAL_FIXES = {"ENLIX": ENLIX, "ESLEK": ESLEK, "CRUSH": CRUSH, "DILUT": DILUT}
DAV = (8.3866, -82.4371)  # DAVID VOR/DME, 114.30


def arinc(lat, lon):
    def part(value, hemi, width):
        value = abs(value)
        d = int(value)
        m = int((value-d)*60)
        hs = round(((value-d)*60-m)*6000)
        if hs >= 6000:
            m, hs = m+1, hs-6000
        return f"{hemi}{d:0{width}d}{m:02d}{hs:04d}"
    return part(lat, "N" if lat >= 0 else "S", 2), part(lon, "E" if lon >= 0 else "W", 3)


def cifp_leg(seq, route, trans, fix, section, desc, path, alt_desc="", alt="", turn="", course="", length=""):
    f = [""]*32
    f[0] = f"APPCH:{seq:03d}"
    f[1], f[2], f[3], f[4], f[5] = route, "R04", trans, fix, "MP"
    f[6], f[7], f[8], f[9], f[11] = section, "C" if section == "P" else "", desc, turn, path
    f[20], f[21], f[22], f[23] = course, length, alt_desc, f"{alt:05d}" if alt != "" else ""
    return ",".join(f)+";"


def write_navdata(root):
    """Write the sample database where the bridge expects X-Plane's files."""
    apt = root/"Global Scenery/Global Airports/Earth nav data"
    data = root/"Resources/default data"
    (data/"CIFP").mkdir(parents=True)
    apt.mkdir(parents=True)
    (root/"Output/GTNTraining").mkdir(parents=True)

    lines = ["I", "1200 Version - GTN panel demo data. Approximate, not for navigation.", ""]
    for code, (lat, lon, elev, name, city, country, ids, _, _, width, freqs) in AIRPORTS.items():
        (a, b) = runway_ends(code)
        lines += [f"1 {elev} 0 0 {code} {name}", f"1302 city {city}", f"1302 country {country}",
                  f"1302 datum_lat {lat:.6f}", f"1302 datum_lon {lon:.6f}", f"1302 icao_code {code}",
                  f"100 {width:.2f} 1 0 0.25 0 2 1 {ids[0]} {a[0]:.8f} {a[1]:.8f} 0 0 3 0 0 1 "
                  f"{ids[1]} {b[0]:.8f} {b[1]:.8f} 0 0 3 0 0 1"]
        lines += [f"{kind} {khz} {label}" for kind, khz, label in freqs]
        lines.append("")
    lines.append("99")
    (apt/"apt.dat").write_text("\n".join(lines)+"\n")

    header = f"1101 Version - data cycle {CYCLE}, build 00000000, metadata FixXP1101. GTN panel demo data."
    fixes = [f"{lat:.9f} {lon:.9f} {ident} MPDA MP 2228243 {ident}" for ident, (lat, lon) in TERMINAL_FIXES.items()]
    (data/"earth_fix.dat").write_text("\n".join(["I", header, "", *fixes, "99"])+"\n")
    nav = [f"3 {DAV[0]:.8f} {DAV[1]:.8f} 89 11430 130 -4.000 DAV ENRT MP DAVID VOR/DME",
           f"12 {DAV[0]:.8f} {DAV[1]:.8f} 89 11430 130 0.000 DAV ENRT MP DAVID VOR/DME DME"]
    (data/"earth_nav.dat").write_text("\n".join(["I", header.replace("FixXP1101", "NavXP1150"), "", *nav, "99"])+"\n")
    (data/"earth_awy.dat").write_text("\n".join(["I", header.replace("FixXP1101", "AwyXP1100"), "", "99"])+"\n")

    rw04, rw22 = arinc(*RW04), arinc(*RW22)
    procedure = [
        f"RWY:RW04,     ,      ,00018,      ,    ,   ;{rw04[0]},{rw04[1]},0000;",
        f"RWY:RW22,     ,      ,00029,      ,    ,   ;{rw22[0]},{rw22[1]},0000;",
        cifp_leg(10, "A", "ENLIX", "ENLIX", "P", "E  A", "IF", "+", 3000),
        cifp_leg(20, "A", "ENLIX", "CRUSH", "P", "E  B", "TF", "+", 1900),
        cifp_leg(10, "A", "ESLEK", "ESLEK", "P", "E  A", "IF", "+", 3000),
        cifp_leg(20, "A", "ESLEK", "CRUSH", "P", "E  B", "TF", "+", 1900),
        cifp_leg(10, "R", "", "CRUSH", "P", "E  B", "IF", "+", 1900),
        cifp_leg(20, "R", "", "DILUT", "P", "E  F", "TF", "+", 1700),
        cifp_leg(30, "R", "", "RW04", "P", "GY M", "TF"),
        cifp_leg(40, "R", "", "ESLEK", "P", "E   ", "DF", "+", 3000, turn="R"),
        cifp_leg(50, "R", "", "ESLEK", "P", "E  H", "HM", "", 3000, turn="R", course="0220", length="T010"),
    ]
    (data/"CIFP/MPDA.dat").write_text("\n".join(procedure)+"\n")

    # Just enough of a Laminar C172 .acf for the engine monitor limits and the G5 speed marks.
    acf = root/ACF
    acf.parent.mkdir(parents=True)
    acf.write_text("\n".join(["I", "1100 Version", "ACF", "P acf/_num_cylinders 4", "P acf/_CHT_is_C 0",
                              "P acf/_EGT_is_C 0", "P acf/_oilT_is_C 0", "P acf/_FF_is_lbsph 0",
                              "P _engn/0/_RSC_redline_ENGN 2700", "P acf/_red_hi_CHT 500", "P acf/_green_hi_CHT 435",
                              "P acf/_yel_hi_CHT 1", "P acf/_red_hi_oilT 245", "P acf/_red_lo_oilP 20",
                              "P acf/_red_hi_oilP 115", "P acf/_green_lo_oilP 50", "P acf/_yel_lo_oilP 1", ""]))


# ---------------------------------------------------------------- the simulated aircraft and its GPS

R = cockpit.REFS
RADIO = cockpit.RADIO
RADIO_OBS = RADIO+"nav1_obs_deg_mag_pilot"
NAV2_ID = "sim/cockpit2/radios/indicators/nav2_nav_id"
INDICATORS = "sim/cockpit2/radios/indicators/"
GAUGES = "sim/cockpit2/gauges/indicators/"
HSI = "sim/cockpit2/radios/indicators/hsi_"
ENGINE = "sim/cockpit2/engine/indicators/"
START = offset(*ENLIX, bearing(ENLIX, AIRPORTS["MRGF"][:2]), 10)
INITIAL_PLAN = "\n".join([
    "I", "1100 Version", f"CYCLE {CYCLE}", "ADEP MRGF", "ADES MPDA", "DESRWY RW04", "APP R04", "APPTRANS ENLIX",
    "NUMENR 2",
    f"1 MRGF ADEP 0 {AIRPORTS['MRGF'][0]:.7f} {AIRPORTS['MRGF'][1]:.7f}",
    f"1 MPDA ADES 0 {AIRPORTS['MPDA'][0]:.7f} {AIRPORTS['MPDA'][1]:.7f}"])+"\n"


class Sim:
    def __init__(self, install):
        self.install = install
        self.folder = install/"Output/GTNTraining"
        self.lock = threading.RLock()
        self.ids = {}
        self.names = {}
        self.ident_until = self.clock = 0
        self.reset()

    # ---- datarefs and commands, as X-Plane's web API would serve them

    def reset(self):
        with self.lock:
            self.refs = {}
            self.set_defaults()
            self.lat, self.lon = START
            self.alt, self.track, self.vs = 3000.0, bearing(START, ENLIX), 0.0
            self.ias, self.roll, self.fuel = 105.0, 0.0, 120.0
            self.vertical, self.hold_alt = "ALT", 3000.0
            self.suspended_at = None
            self.hold = None
            self.laps = 0
            self.plan = INITIAL_PLAN
            self.rebuild()
            self.active, self.origin = (2, 0), (self.lat, self.lon)
            self.sync(direct=("ENLIX", *ENLIX))

    def set_defaults(self):
        d = self.refs
        for key, name in R.items():
            d[name] = 0
        for name in cockpit.g5_names().values():
            d.setdefault(name, 0)
        for name in cockpit.radio_names().values():
            d.setdefault(name, 0)
        d.update({R["AP"]: 1, R["NAV"]: 2, R["ALT"]: 2, R["FD"]: 1, R["YD"]: 0, R["CDI"]: 2,
                  R["altitude"]: 3000, R["bug"]: 120, R["vs"]: 0, R["ias"]: 100, R["verticalMode"]: 6,
                  R["lateralMode"]: 2, R["MIC"]: 6, R["listen_com1"]: 1, R["listen_nav1"]: 0,
                  R["com1_active_khz"]: 118700, R["com1_standby_khz"]: 121700,
                  R["nav1_active_khz"]: 11430, R["nav1_standby_khz"]: 11010,
                  R["xpdrCode"]: 1200, R["xpdrMode"]: 3, R["magVar"]: MAG_VAR,
                  R["gpsFix"]: "", R["nav1Id"]: "", R["nav1DmeId"]: "",
                  "sim/cockpit2/gauges/actuators/barometer_setting_in_hg_pilot": 29.92,
                  RADIO_OBS: 42, "sim/cockpit/radios/gps_obs_degm": 0,
                  "sim/aircraft/view/acf_relative_path": ACF})
        # The rest of the radio stack: COM2 on Panama Center, NAV2 also on DAVID, ADF on 190 kHz.
        d.update({RADIO+"com2_frequency_hz_833": 133000, RADIO+"com2_standby_frequency_hz_833": 132500,
                  RADIO+"nav2_frequency_hz": 11430, RADIO+"nav2_standby_frequency_hz": 11535,
                  RADIO+"adf1_frequency_hz": 190, RADIO+"adf1_standby_frequency_hz": 375, RADIO+"adf1_power": 2,
                  R["listen_com2"]: 0, R["listen_nav2"]: 0, NAV2_ID: ""})
        d.update({ENGINE+"engine_speed_rpm": [2400.0], ENGINE+"MPR_in_hg": [22.0], ENGINE+"power_watts": [90000.0],
                  "sim/aircraft/engine/acf_pmax_per_engine": [134226.0], ENGINE+"fuel_flow_kg_sec": [0.0068],
                  ENGINE+"oil_pressure_psi": [62.0], ENGINE+"oil_temperature_deg_C": [185.0],
                  "sim/aircraft/engine/acf_oilT_is_C": 0,
                  "sim/flightmodel2/engines/EGT_CYL_cel": [700.0, 712.0, 694.0, 706.0],
                  "sim/flightmodel2/engines/CHT_CYL_cel": [176.0, 182.0, 171.0, 179.0],
                  "sim/cockpit2/electrical/bus_volts": [28.1], "sim/cockpit2/electrical/battery_amps": [4.2],
                  "sim/cockpit2/fuel/fuel_totalizer_sum_kg": 0.0, "sim/flightmodel/weight/m_fuel_total": 120.0,
                  "sim/aircraft/engine/acf_num_engines": 1, ENGINE+"ITT_deg_C": [0.0],
                  "sim/aircraft/engine/acf_critalt": 0.0, "sim/aircraft/prop/acf_en_type": [0]})

    def ident(self, kind, name):
        if (kind, name) not in self.ids:
            self.ids[kind, name] = len(self.ids)+1
            self.names[len(self.ids)] = name
        return self.ids[kind, name]

    def api(self, path, method="GET", body=None):
        base, _, query = path.partition("?")
        with self.lock:
            if base in ("datarefs", "commands"):
                names = parse_qs(query).get("filter[name]", [])
                return [{"name": n, "id": self.ident(base, n)} for n in names if base == "commands" or n in self.refs]
            kind, number, verb = base.split("/")
            name = self.names[int(number)]
            if kind == "command" and verb == "activate":
                return self.command(name)
            if method == "GET":
                value = self.refs[name]
                return base64.b64encode(value.encode()+b"\0").decode() if isinstance(value, str) else value
            self.write(name, body["data"])

    def write(self, name, value):
        self.refs[name] = value

    def command(self, name):
        d = self.refs
        short = name.rsplit("/", 1)[-1]
        if name == "gtn_training/request":
            return self.request()
        if short == "servos_toggle":
            d[R["AP"]] = 1-d[R["AP"]]
        elif short == "fdir_command_bars_toggle":
            d[R["FD"]] = 1-d[R["FD"]]
        elif short == "yaw_damper_toggle":
            d[R["YD"]] = 1-d[R["YD"]]
        elif short == "trkfpa":
            d[R["TRK"]] = 1-d[R["TRK"]]
        elif short == "heading":
            self.lateral("HDG" if d[R["HDG"]] != 2 else "ROL")
        elif short == "NAV":
            self.lateral("NAV" if d[R["NAV"]] == 0 else "ROL")
        elif short == "approach":
            if d[R["APR"]]:
                d[R["APR"]] = d[R["verticalPath"]] = 0
            else:
                self.lateral("NAV")
                d[R["APR"]], d[R["verticalPath"]] = 2, 1
        elif short == "altitude_hold":
            self.set_vertical("PIT" if self.vertical == "ALT" else "ALT", self.alt)
        elif short == "vertical_speed":
            d[R["vs"]] = round(self.vs/100)*100
            self.set_vertical("PIT" if self.vertical == "VS" else "VS")
        elif short == "level_change":
            d[R["ias"]] = round(self.ias)
            self.set_vertical("PIT" if self.vertical == "IAS" else "IAS")
        elif short == "return_to_level":
            self.lateral("ROL")
            d[R["vs"]] = 0
            self.set_vertical("VS")
        elif short == "take_off_go_around":
            d[R["AP"]] = 0
            self.lateral("ROL")
            self.set_vertical("GA")
        elif short in ("heading_up", "heading_down"):
            d[R["bug"]] = (d[R["bug"]]+(1 if short.endswith("up") else -1)) % 360
        elif short in ("altitude_up", "altitude_down"):
            d[R["altitude"]] = max(0, d[R["altitude"]]+(100 if short.endswith("up") else -100))
        elif short in ("vertical_speed_up", "vertical_speed_down"):
            d[R["vs"]] += 100 if short.endswith("up") else -100
        elif short.endswith("_standy_flip"):
            radio = short[:4]
            names = cockpit.radio_names()
            a, s = names[radio.replace("adf1", "adf")+"Active"], names[radio.replace("adf1", "adf")+"Standby"]
            d[a], d[s] = d[s], d[a]
        elif short == "g1000n1_softkey5":  # OBS, or SUSP at the missed approach point
            if d[R["seq"]] == 2:
                self.unsuspend()
            else:
                d[R["seq"]] = 1-d[R["seq"]]
                d["sim/cockpit/radios/gps_obs_degm"] = round(d[R["desiredTrack"]]) % 360
        elif short == "g1000n3_vnv":
            d[R["VNAV"]] = 0 if d[R["VNAV"]] else 1
        elif short == "transponder_ident":
            d[R["xpdrIdent"]], self.ident_until = 1, self.clock+18
        elif short in ("transmit_audio_com1", "transmit_audio_com2"):
            d[R["MIC"]] = 6 if short.endswith("1") else 7

    def lateral(self, mode):
        d = self.refs
        d[R["HDG"]] = 2 if mode == "HDG" else 0
        d[R["NAV"]] = 2 if mode == "NAV" else 0
        if mode != "NAV":
            d[R["APR"]] = d[R["verticalPath"]] = 0
        d[R["lateralMode"]] = {"HDG": 1, "NAV": 2}.get(mode, 0)

    def set_vertical(self, mode, hold=None):
        self.vertical = mode
        if hold is not None:
            self.hold_alt = round(hold/10)*10
        d = self.refs
        d[R["ALT"]] = 2 if mode == "ALT" else 1 if mode in ("VS", "IAS", "GA") else 0
        d[R["VS"]] = 2 if mode == "VS" else 0
        d[R["verticalMode"]] = {"PIT": 3, "VS": 4, "IAS": 5, "ALT": 6, "GP": 8, "GA": 10}[mode]

    # ---- the GPS flight plan, as GTNTraining.lua keeps it in X-Plane's G1000

    def fields(self):
        head = self.plan.partition("\nNUMENR ")[0].splitlines()[2:]
        return dict(line.split(" ", 1) for line in head if " " in line)

    def rebuild(self):
        from navigation import unpack
        from navdata import procedure
        _, rows = unpack(self.plan)
        self.seg0 = [dict(id=r[1], alt=int(float(r[3])), lat=float(r[4]), lon=float(r[5]), kind=r[0]) for r in rows]
        self.seg2 = []
        f = self.fields()
        if f.get("APP") and f.get("ADES"):
            p = procedure(self.install, f["ADES"], f["APP"])
            entry = p["transitions"].get(f.get("APPTRANS", ""), [])
            common = p["common"]
            if entry and common and entry[-1]["fix"] == common[0]["fix"] and common[0]["type"] == "IF":
                common = common[1:]
            for leg in entry+common:
                lat, lon = p["coords"][leg["fix"]]
                alt = int("".join(c for c in leg["constraint"].split("–")[-1] if c.isdigit()) or 0)
                self.seg2.append(dict(leg, id=leg["fix"], alt=alt or leg.get("altitude", 0), lat=lat, lon=lon))

    def sequence(self):
        rows = [(0, i) for i in range(len(self.seg0))]
        if self.seg2 and self.seg0 and self.seg0[-1]["kind"] == "1" and self.fields().get("ADES") == self.seg0[-1]["id"]:
            rows.pop()
        return rows+[(2, i) for i in range(len(self.seg2))]

    def row(self, key):
        seg, i = key
        rows = self.seg0 if seg == 0 else self.seg2
        return rows[i] if 0 <= i < len(rows) else None

    def target(self):
        return self.row(self.active) if self.active else None

    def leg_origin(self):
        if self.origin:
            return self.origin
        seq = self.sequence()
        if self.active in seq and seq.index(self.active) > 0:
            prev = self.row(seq[seq.index(self.active)-1])
            return prev["lat"], prev["lon"]
        return None

    def activate(self, key, direct):
        self.active, self.hold = key, None
        self.origin = (self.lat, self.lon) if direct or (key[0] == 2 and self.seg2[key[1]]["type"] == "DF") else None
        if self.origin is None and self.leg_origin() is None:
            self.origin = (self.lat, self.lon)
        self.refs[R["seq"]] = 0

    def advance(self):
        seq = self.sequence()
        here = seq.index(self.active) if self.active in seq else -1
        if here+1 >= len(seq):
            return self.reset()
        self.activate(seq[here+1], False)
        self.sync()

    def sync(self, direct=None):
        """Write route.txt, transition.txt and direct.txt the way the FlyWithLua script does."""
        native = [f"0\t{i}\t{r['id']}\t{r['alt']}\t{r['lat']:.7f}\t{r['lon']:.7f}" for i, r in enumerate(self.seg0)]
        native += [f"2\t{i}\t{r['id']}\t{r['alt']}\t{r['lat']:.7f}\t{r['lon']:.7f}" for i, r in enumerate(self.seg2)]
        self.save("route.txt", self.plan+"\n--GPS--\n"+"\n".join(native))
        f = self.fields()
        seg2_index = self.active[1] if self.active and self.active[0] == 2 else -1
        value = [f.get("APPTRANS", "Vectors") if f.get("APP") else "", str(seg2_index), str(len(self.seg0)),
                 f.get("ADES", ""), f.get("APP", "")]
        if not f.get("APP") and not f.get("SID") and not f.get("STAR"):
            value.append(str(self.active[1] if self.active and self.active[0] == 0 else -1))
            value += [f"{r['id']} {r['lat']:.7f} {r['lon']:.7f}" for r in self.seg0]
        self.save("transition.txt", "\n".join(value))
        if direct is not None:
            self.save("direct.txt", "\t".join([direct[0], f"{direct[1]:.7f}", f"{direct[2]:.7f}"]) if direct else "")
        target = self.target()
        self.refs[R["gpsFix"]] = target["id"] if target else ""

    def save(self, name, content):
        tmp = self.folder/(name+".tmp")
        tmp.write_text(content)
        tmp.replace(self.folder/name)

    def request(self):
        lines = (self.folder/"request.txt").read_text().splitlines()
        token, args = lines[0], lines[1:]
        try:
            self.apply(*args)
            self.save("result.txt", token+"\nOK")
        except Exception as e:  # reported to the panel like a refusal from X-Plane's GPS
            self.save("result.txt", token+"\n"+(str(e).strip("'\"") or "Aircraft GPS rejected the change"))

    def apply(self, action, *args):
        if action == "route":
            op, seg, index, ident, a, b = args[:6]
            if op in ("leg", "to-leg"):
                key = (int(seg), int(index))
                if not self.row(key) or self.row(key)["id"] != ident:
                    raise ValueError("GPS leg changed")
                self.activate(key, op == "to-leg")
                row = self.row(key)
                return self.sync(direct=(ident, row["lat"], row["lon"]) if op == "to-leg" else "")
            before = self.target()
            self.plan = (self.folder/"route-next.fms").read_text()
            self.rebuild()
            if op == "direct":
                i = next((i for i, r in enumerate(self.seg0) if r["id"] == ident and
                          abs(r["lat"]-float(a))+abs(r["lon"]-float(b)) < .002), None)
                if i is None:
                    raise ValueError("Direct-To target missing in aircraft")
                self.activate((0, i), True)
                return self.sync(direct=(ident, float(a), float(b)))
            keep = None
            if before:
                for key in self.sequence():
                    if self.row(key)["id"] == before["id"]:
                        keep = key
                        break
            seq = self.sequence()
            if keep:
                self.active = keep
            elif seq:
                self.activate(seq[1] if len(seq) > 1 else seq[0], False)
            else:
                self.active = None
            return self.sync(direct=None if keep else "")
        airport, proc, runway, transition, faf, first, value, lat, lon = args[:9]
        f = self.fields()
        matches = f.get("ADES") == airport and f.get("APP") == proc and f.get("APPTRANS", "Vectors") == transition
        if action == "direct-to":
            if not matches:
                raise ValueError("Select the loaded aircraft approach")
            i = next((i for i, r in enumerate(self.seg2) if r["id"] == value), None)
            if i is None:
                raise ValueError("Fix unavailable on aircraft GPS")
            self.activate((2, i), True)
            row = self.seg2[i]
            return self.sync(direct=(row["id"], row["lat"], row["lon"]))
        if not matches:
            if self.seg0 and f.get("ADES") != airport and f.get("DEP") != "PPOS":
                raise ValueError("Existing route has another destination")
            if action == "load-approach" and self.active and self.active[0] == 2:
                raise ValueError("Activate the replacement for the approach currently being flown")
            if not self.seg0 or f.get("ADES") != airport:
                self.plan = "\n".join(["I", "1100 Version", f"CYCLE {CYCLE}", "DEP PPOS", f"ADES {airport}",
                                       "NUMENR 2", f"28 PPOS DRCT 0 {self.lat:.7f} {self.lon:.7f}",
                                       f"1 {airport} ADES 0 {float(lat):.7f} {float(lon):.7f}"])+"\n"
            head, _, tail = self.plan.partition("\nNUMENR ")
            head = "\n".join(l for l in head.splitlines() if l.split(" ")[0] not in ("DESRWY", "APP", "APPTRANS"))
            head = head.replace(f"\nADES {airport}", f"\nADES {airport}\nDESRWY {runway}\nAPP {proc}" +
                                ("" if transition == "Vectors" else f"\nAPPTRANS {transition}"))
            self.plan = head+"\nNUMENR "+tail
            self.rebuild()
            if not self.active or self.active[0] == 2 or not self.target():
                self.activate((2, 0), True)
        direct = None
        if action == "activate-approach":
            if transition == "Vectors":
                i = next((i for i, r in enumerate(self.seg2) if r["id"] == faf), None)
                if i is None:
                    raise ValueError("Fix unavailable on aircraft GPS")
                self.activate((2, i), False)
                direct = ""
            else:
                self.activate((2, 0), True)
                direct = (self.seg2[0]["id"], self.seg2[0]["lat"], self.seg2[0]["lon"])
        self.sync(direct=direct)

    def unsuspend(self):
        self.refs[R["seq"]] = 0
        self.suspended_at = None
        self.advance()

    # ---- flying

    def step(self, dt):
        self.clock += dt
        d = self.refs
        target = self.target()
        if d[R["xpdrIdent"]] and self.clock > self.ident_until:
            d[R["xpdrIdent"]] = 0
        here = (self.lat, self.lon)
        desired_track, xtk, dist = self.track, 0.0, 0.0
        if target:
            fix = (target["lat"], target["lon"])
            dist = distance(here, fix)
            leg = target if self.active[0] == 2 else {}
            if self.hold:
                desired_track, xtk = self.fly_hold(here, dt)
            elif d[R["seq"]] == 2:  # suspended past the missed approach point: runway track
                desired_track = bearing(DILUT, RW04) if target["id"] == "RW04" else self.track
                if self.clock-self.suspended_at > 20:
                    self.unsuspend()
            elif d[R["seq"]] == 1:  # OBS: course through the fix
                desired_track = (d["sim/cockpit/radios/gps_obs_degm"]-MAG_VAR) % 360
                xtk = self.cross_track(offset(*fix, desired_track+180, 10), fix, here)
            else:
                origin = self.leg_origin() or here
                desired_track = bearing(origin, fix) if distance(origin, fix) > .05 else bearing(here, fix)
                xtk = self.cross_track(origin, fix, here)
                along = distance(here, fix)*math.cos(math.radians(bearing(here, fix)-desired_track))
                nxt = self.next_track()
                lead = .1 if nxt is None else max(.1, self.ias/3600/math.radians(3)*math.tan(math.radians(abs(wrap180(nxt-desired_track))/2)))
                if leg.get("type") == "HM" and dist < .3:
                    self.enter_hold(target)
                elif along < lead or (dist < 1 and along < 0):
                    if leg.get("role") == "M":
                        d[R["seq"]], self.suspended_at = 2, self.clock
                        self.set_vertical("GA")
                        d[R["altitude"]] = 3000
                        d[R["APR"]] = d[R["verticalPath"]] = 0
                        self.lateral("NAV")
                    else:
                        self.advance()
                        target = self.target()
        target = self.target()
        self.automate(target)
        # Lateral: heading mode follows the bug, everything else follows the GPS (the demo pilot hand-flies it).
        if d[R["HDG"]] == 2:
            wanted = (d[R["bug"]]-MAG_VAR) % 360
        elif target:
            wanted = (desired_track-max(-35, min(35, xtk*70))) % 360
        else:
            wanted = self.track
        turn = max(-3*dt, min(3*dt, wrap180(wanted-self.track)))
        self.track = (self.track+turn) % 360
        self.roll += (max(-20, min(20, turn/dt*6.5 if dt else 0))-self.roll)*min(1, dt*2)
        # Vertical
        self.ias += (self.target_speed(target)-self.ias)*min(1, dt*.3)
        wanted_vs = self.vertical_speed(target)
        self.vs += max(-300*dt, min(300*dt, wanted_vs-self.vs))
        self.alt += self.vs*dt/60
        tas = self.ias*(1+.02*self.alt/1000)
        self.lat, self.lon = offset(self.lat, self.lon, self.track, tas*dt/3600)
        self.fuel = max(0, self.fuel-.0068*dt)
        self.publish(desired_track, xtk, target, tas)

    def cross_track(self, origin, fix, here):
        course = bearing(origin, fix)
        return distance(origin, here)*math.sin(math.radians(bearing(origin, here)-course)) if distance(origin, here) > .01 else 0.0

    def next_track(self):
        seq = self.sequence()
        if self.active not in seq or seq.index(self.active)+1 >= len(seq):
            return None
        a, b = self.target(), self.row(seq[seq.index(self.active)+1])
        if b.get("type") == "HM" or distance((a["lat"], a["lon"]), (b["lat"], b["lon"])) < .05:
            return None
        return bearing((a["lat"], a["lon"]), (b["lat"], b["lon"]))

    def enter_hold(self, target):
        from navigation import hold_lap
        lap = hold_lap(target["lat"], target["lon"], target.get("course", 0)-MAG_VAR, target.get("turn", "R"),
                       target.get("minutes", 1), 90)
        self.hold, self.hold_index, self.laps = lap, 0, 0
        self.origin = (self.lat, self.lon)

    def fly_hold(self, here, dt):
        point = self.hold[self.hold_index]
        course = bearing(self.origin, point)
        if distance(here, point)*math.cos(math.radians(bearing(here, point)-course)) < .2:
            self.origin = point
            self.hold_index = (self.hold_index+1) % len(self.hold)
            if self.hold_index == 0:
                self.laps += 1
                if self.laps >= 2:
                    self.reset()
                    return self.track, 0.0
            point = self.hold[self.hold_index]
        return bearing(self.origin, point), self.cross_track(self.origin, point, here)

    def automate(self, target):
        """The demo pilot: descend to each approach constraint, arm and capture the glide path."""
        d = self.refs
        if not target or self.active[0] != 2 or d[R["seq"]] == 2 or target["type"] in ("DF", "HM"):
            return
        if target["role"] in ("F", "M"):
            if not d[R["APR"]] and d[R["NAV"]] == 2:
                d[R["APR"]], d[R["verticalPath"]] = 2, 1
            if d[R["APR"]] and self.vertical != "GP" and self.glide_alt() <= self.alt+30:
                self.set_vertical("GP")
                d[R["verticalPath"]] = 2
        if target["alt"] and self.vertical in ("ALT", "VS") and d[R["altitude"]] != target["alt"]:
            d[R["altitude"]] = target["alt"]
            if abs(self.alt-target["alt"]) > 50:
                d[R["vs"]] = -600 if target["alt"] < self.alt else 700
                self.set_vertical("VS")

    def glide_alt(self):
        return 18+50+318.4*distance((self.lat, self.lon), RW04)

    def target_speed(self, target):
        if self.vertical == "GA":
            return 74
        if self.vertical == "IAS":
            return self.refs[R["ias"]]
        if self.hold or target and self.active[0] == 2 and target["id"] in ("DILUT", "RW04"):
            return 90
        return 105

    def vertical_speed(self, target):
        d = self.refs
        sel = d[R["altitude"]]
        if self.vertical == "GP":
            return max(-900, min(0, (self.glide_alt()-self.alt)*4-self.ias*101.27*.0524))
        if self.vertical in ("VS", "IAS", "GA"):
            rate = {"VS": d[R["vs"]], "GA": 700, "IAS": 700 if sel > self.alt else -500}[self.vertical]
            if (rate > 0 and self.alt >= sel-20) or (rate < 0 and self.alt <= sel+20):
                self.set_vertical("ALT", sel)
                return 0
            return rate
        if self.vertical == "ALT":
            return max(-700, min(700, (self.hold_alt-self.alt)*3))
        return self.vs

    def publish(self, desired_track, xtk, target, tas):
        d = self.refs
        here = (self.lat, self.lon)
        mag = (self.track+MAG_VAR) % 360
        gs = tas/1.943844
        fix = (target["lat"], target["lon"]) if target else None
        gps_course = (desired_track+MAG_VAR) % 360 if target else 0
        approach = bool(target) and self.active[0] == 2
        near_faf = approach and target["id"] in ("DILUT", "RW04")
        dots = max(-2.5, min(2.5, xtk/(.06 if near_faf else .2 if approach else .4)))
        d.update({R["lat"]: self.lat, R["lon"]: self.lon, R["elevation"]: self.alt*.3048, R["truePsi"]: self.track,
                  R["trueTrack"]: self.track, R["senseAlt"]: self.alt+(d["sim/cockpit2/gauges/actuators/barometer_setting_in_hg_pilot"]-29.92)*1000, R["senseHdg"]: mag, R["senseTrk"]: mag,
                  R["senseGs"]: gs, R["distance"]: distance(here, fix) if fix else 0.0,
                  R["bearing"]: (bearing(here, fix)+MAG_VAR) % 360 if fix else 0.0, R["desiredTrack"]: gps_course,
                  R["gpsDots"]: dots, R["cdiScale"]: 8 if near_faf else 2 if approach else 1,
                  R["nmPerDot"]: .06 if near_faf else .2 if approach else .4,
                  R["utc"]: (datetime.now(timezone.utc)-datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds()})
        # NAV1: DAVID VOR/DME on 114.30.
        tuned = d[R["nav1_active_khz"]] == 11430
        radial = (bearing(DAV, here)+MAG_VAR) % 360
        obs = d[RADIO_OBS]
        to = abs(wrap180(radial-obs)) > 90
        error = wrap180(radial+180-obs) if to else wrap180(obs-radial)
        vor_dots = max(-2.5, min(2.5, error/2))
        d.update({R["nav1Id"]: "DAV" if tuned else "", R["nav1DmeId"]: "DAV" if tuned else "",
                  R["nav1HasDme"]: int(tuned), R["nav1DmeNm"]: distance(here, DAV) if tuned else 0,
                  "sim/cockpit2/radios/indicators/nav1_bearing_deg_mag": (bearing(here, DAV)+MAG_VAR) % 360})
        # NAV2 and the DME readouts (distance, closure speed, minutes to the station) for both receivers.
        closing = tas*math.cos(math.radians(bearing(here, DAV)-self.track))
        for radio in ("nav1", "nav2"):
            on = d[RADIO+radio+"_frequency_hz"] == 11430
            nm = distance(here, DAV)
            d.update({INDICATORS+radio+"_has_dme": int(on), INDICATORS+radio+"_dme_distance_nm": nm if on else 0,
                      INDICATORS+radio+"_dme_speed_kts": abs(closing) if on else 0,
                      INDICATORS+radio+"_dme_time_min": min(99, 60*nm/closing) if on and closing > 30 else 0})
        d[NAV2_ID] = "DAV" if d[RADIO+"nav2_frequency_hz"] == 11430 else ""
        d["sim/flightmodel2/position/pressure_altitude"] = self.alt
        gps = d[R["CDI"]] == 2
        glide_dots = max(-2.5, min(2.5, (self.alt-self.glide_alt())/max(60, 150*distance(here, RW04)/5)))
        # A little light chop on the attitude display only, so the G5s look alive on straight legs.
        t = time.time()
        chop_pitch, chop_roll = .3*math.sin(t*1.3)+.15*math.sin(t*3.1), .8*math.sin(t*.9)+.3*math.sin(t*2.3)
        d.update({"sim/cockpit/gyros/the_ind_ahars_pilot_deg": math.degrees(math.atan2(self.vs, tas*101.27))+2.5+chop_pitch,
                  "sim/cockpit/gyros/phi_ind_ahars_pilot_deg": self.roll+chop_roll, GAUGES+"airspeed_kts_pilot": self.ias,
                  GAUGES+"vvi_fpm_pilot": self.vs, GAUGES+"slip_deg": 0.0, GAUGES+"true_airspeed_kts_pilot": tas,
                  GAUGES+"wind_speed_kts": 0.0, GAUGES+"wind_heading_deg_mag": 0.0,
                  "sim/weather/aircraft/temperature_ambient_deg_c": 27-2*self.alt/1000,
                  "sim/cockpit/radios/gps_course_degtm": gps_course, RADIO+"hsi_obs_deg_mag_pilot": gps_course if gps else obs,
                  HSI+"hdef_dots_pilot": dots if gps else vor_dots if tuned else 0.0,
                  HSI+"display_horizontal_pilot": 1 if (gps and target) or (not gps and tuned) else 0,
                  HSI+"flag_from_to_pilot": 1 if gps or to else 2, HSI+"vdef_dots_pilot": glide_dots,
                  HSI+"display_vertical_pilot": 1 if gps and d[R["verticalPath"]] else 0,
                  "sim/cockpit/autopilot/flight_director_pitch": 0.0, "sim/cockpit/autopilot/flight_director_roll": self.roll})
        climbing = self.vs > 300
        rpm = 2550 if climbing else 2150 if self.vs < -300 else 2400
        d.update({ENGINE+"engine_speed_rpm": [rpm+math.sin(time.time()/3)*8], ENGINE+"MPR_in_hg": [29.9-self.alt/1000-(2 if rpm < 2400 else 0)],
                  ENGINE+"power_watts": [134226*(.82 if climbing else .55 if rpm < 2400 else .68)],
                  ENGINE+"fuel_flow_kg_sec": [.0085 if climbing else .0068],
                  "sim/flightmodel/weight/m_fuel_total": self.fuel, "sim/cockpit2/fuel/fuel_totalizer_sum_kg": 120-self.fuel,
                  "sim/flightmodel2/engines/EGT_CYL_cel": [t+(-30 if climbing else 0) for t in (700.0, 712.0, 694.0, 706.0)],
                  "sim/flightmodel2/engines/CHT_CYL_cel": [t+(12 if climbing else 0) for t in (176.0, 182.0, 171.0, 179.0)]})

    def run(self):
        last = time.monotonic()
        while True:
            time.sleep(.1)
            now = time.monotonic()
            with self.lock:
                try:
                    self.step(min(.5, now-last))
                except Exception as error:  # keep the demo alive; start over on anything unexpected
                    print("Demo flight restarted:", error)
                    self.reset()
            last = now



def start():
    """Create the sample X-Plane folder, start the simulated flight and point cockpit.py at it."""
    root = Path(tempfile.mkdtemp(prefix="gtn750-demo-"))
    atexit.register(shutil.rmtree, root, True)
    write_navdata(root)
    sim = Sim(root)
    cockpit.api = sim.api

    def feed(names, extra):
        def read():
            with sim.lock:
                values = {k: sim.refs.get(n, 0) for k, n in names().items()}
                values = {k: (v[0] if isinstance(v, list) else v) for k, v in values.items() if not isinstance(v, str)}
            values.update(extra())
            values["sampleTime"] = time.monotonic()
            return values
        return read
    cockpit._cockpit_feed.read = feed(lambda: {k: v for k, v in cockpit.REFS.items() if k not in cockpit.STRINGS},
                                      lambda: {k: cockpit.text(k) for k in cockpit.STRINGS})
    cockpit._g5_feed.read = feed(cockpit.g5_names, cockpit._g5_extra)
    cockpit._radio_feed.read = feed(cockpit.radio_names, cockpit._radio_extra)
    threading.Thread(target=sim.run, daemon=True).start()
    return root

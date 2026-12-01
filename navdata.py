"""Read airport and approach selections from the installed simulator databases."""
import math
import re
from functools import lru_cache


def directory(install):
    custom = install / "Custom Data"
    if (custom / "earth_424.dat").exists():
        raise ValueError("Single-file ARINC override is unsupported")
    return custom if (custom / "earth_fix.dat").exists() else install / "Resources/default data"


def feet(a, b, c, d):
    """Great-circle distance in feet between two latitude/longitude pairs in degrees."""
    a, c = math.radians(a), math.radians(c)
    h = math.sin((c-a)/2)**2 + math.cos(a)*math.cos(c)*math.sin(math.radians(d-b)/2)**2
    return 6880.13*6076.115*math.asin(math.sqrt(min(1, h)))


@lru_cache(maxsize=2)
def airports(install):
    index = {}
    apt = install / "Global Scenery/Global Airports/Earth nav data/apt.dat"
    with apt.open("rb") as f:
        airport = None
        offset = 0
        for raw in f:
            start = offset
            offset += len(raw)
            if not raw.startswith((b"1 ", b"16 ", b"17 ", b"100 ", b"1302 ", b"105")):
                continue
            line = raw.decode(errors="replace")
            if line.startswith(("1 ", "16 ", "17 ")):
                kind, elevation, _, _, ident, *name = line.split()
                airport = {"name":" ".join(name), "frequencies":[], "aptOffset":start, "aptType":kind}
                if elevation.lstrip("-").isdigit():
                    airport["elevation"] = int(elevation)
                index[ident] = airport
            elif airport is not None and line.startswith(("1302 datum_lat ", "1302 datum_lon ")):
                _, key, value = line.split()[:3]
                airport[key] = float(value)
            elif airport is not None and line.startswith("100 "):
                fields = line.split()
                if len(fields) >= 20:
                    ends = [float(fields[i]) for i in (9, 10, 18, 19)]
                    airport.setdefault("runwayEnds", []).append(ends)
                    airport.setdefault("runways", []).append({"ids":[fields[8], fields[17]], "width":round(float(fields[1])/.3048), "surface":int(fields[2]),
                        "length":round(feet(*ends))})
            elif airport is not None and line.startswith(("1302 city ", "1302 state ", "1302 country ")):
                _, key, value = line.rstrip("\n").split(" ", 2)
                # The country row is "PAN Panama": drop the code.
                airport[key] = value.split(" ", 1)[-1] if key == "country" and " " in value else value
            elif airport is not None and line.startswith("1302 icao_code "):
                index[line.split()[2]] = airport
            elif airport is not None and line.startswith(("1050 ", "1051 ", "1052 ", "1053 ", "1054 ", "1055 ", "1056 ")):
                _, khz, *label = line.split()
                airport["frequencies"].append({"khz":int(khz),"label":" ".join(label)})
    for file in (directory(install) / "CIFP").glob("*.dat"):
        index.setdefault(file.stem, {"name":file.stem,"frequencies":[]})
    return index


def degrees(value):
    split = 3 if value[0] in "NS" else 4
    result = int(value[1:split])+int(value[split:split+2])/60+int(value[split+2:])/360000
    return -result if value[0] in "SW" else result


def parse_leg(f):
    """One CIFP procedure line (already split on commas) as a drawable leg."""
    desc,low,high=(f[j].strip() for j in (22,23,24))
    constraint=""
    if low.isdigit() and desc in ("","+","-","B"):
        constraint=(str(int(high))+"–"+str(int(low)) if desc=="B" and high.isdigit() else desc+str(int(low)))+" ft"
    leg={"constraint":constraint,"fix":f[4].strip(),"type":f[11].strip(),"role":f[8][3:4].strip(),"region":f[5].strip()}
    # Magnetic course in tenths; holds carry turn direction and leg time (T010 = 1.0 min) or NM.
    course,length=f[20].strip(),f[21].strip()
    if course[:4].isdigit() and not course.endswith("T"):
        leg["course"]=int(course[:4])/10
    if f[9].strip() in ("L","R"):
        leg["turn"]=f[9].strip()
    if leg["type"] in ("HM","HF","HA"):
        leg["turn"]="L" if f[9].strip()=="L" else "R"
        if length[1:].isdigit():
            leg["minutes" if length[0]=="T" else "nm"]=int(length[1:] if length[0]=="T" else length)/10
    elif length.isdigit() and leg["type"] in ("CF","FC","FD","PI","CD","VD","CR","VR"):
        leg["dist"]=int(length)/10
    if low.isdigit() and leg["type"] in ("CA","VA","FA","HA","CI","VI","VM"):
        leg["altitude"]=int(low)
    if leg["type"]=="RF" and f[17].strip().isdigit():
        leg["radius"]=int(f[17])/1000
        if len(f)>31:leg["center"]={"id":f[30].strip(),"region":f[31].strip()}
    if leg["type"]=="AF" and f[18].strip().isdigit() and f[19].strip().isdigit():
        leg["navaid"]={"id":f[13].strip(),"region":f[14].strip()}
        leg["theta"]=int(f[18])/10
        leg["radius"]=int(f[19])/10
    if f[13].strip() and leg["type"] in ("CF","FC","FD","PI") and not leg.get("navaid"):
        leg["navaid"]={"id":f[13].strip(),"region":f[14].strip()}
    return leg


@lru_cache(maxsize=1)
def fix_index(install):
    base = directory(install)
    fixes, navaids = {}, {}
    with (base/"earth_fix.dat").open() as f:
        next(f)
        for line in f:
            a = line.split()
            if len(a)>=5 and a[0][0] in "-0123456789" and a[1]!="Version":
                fixes.setdefault((a[2],a[4]),[]).append((a[3],float(a[0]),float(a[1])))
    with (base/"earth_nav.dat").open() as f:
        for line in f:
            a=line.split()
            if len(a)>=10 and a[0] in ("2","3","12","13"):
                navaids.setdefault((a[7],a[9]),[]).append((float(a[1]),float(a[2])))
    return fixes, navaids


def resolve(install, airport, legs, runways):
    """Coordinates for every fix a list of legs names: {ident:[lat,lon]}; arc centres and navaids are filled into the legs."""
    refs = [(l["fix"],l["region"]) for l in legs]
    for l in legs:
        for key in ("center","navaid"):
            if l.get(key):refs.append((l[key]["id"],l[key]["region"]))
    coords = dict(runways)
    exact = {}
    fixes, navaids = fix_index(install)
    for ref in set(refs):
        for area,lat,lon in fixes.get(ref,()):
            if area in (airport,"ENRT"):
                if area==airport or ref[0] not in coords:
                    coords[ref[0]] = [lat,lon]
                if area==airport or ref not in exact:
                    exact[ref] = [lat,lon]
        for lat,lon in navaids.get(ref,()):
            coords.setdefault(ref[0],[lat,lon])
            exact.setdefault(ref,[lat,lon])
    for l in legs:
        for key in ("center","navaid"):
            ref=l.get(key)
            if ref:
                spot=exact.get((ref["id"],ref["region"])) or coords.get(ref["id"])
                if spot:ref["lat"],ref["lon"]=spot
                else:del l[key]
    return coords


def read_runways(lines):
    runways = {}
    for line in lines:
        if line.startswith("RWY:"):
            coord = line.split(";")[1].split(",")
            runways[line.split(",")[0][4:].strip()] = list(map(degrees,coord[:2]))
    return runways


@lru_cache(maxsize=128)
def procedure(install, airport="MPDA", approach=None):
    info = airports(install).get(airport)
    if not info or not re.fullmatch(r"[A-Z0-9]{2,7}", airport):
        raise KeyError("Unknown airport")
    base = directory(install)
    file = base / "CIFP" / (airport+".dat")
    rows = {}
    text = file.read_text().splitlines() if file.exists() else ()
    runways = read_runways(text)
    for line in text:
        if line.startswith("APPCH:"):
            f = line.split(",")
            key = f[2].strip()
            common, transitions = rows.setdefault(key, ([], {}))
            group = transitions.setdefault(f[3].strip(), []) if f[1]=="A" else common
            group.append(parse_leg(f))
    if approach is not None and approach not in rows:
        raise KeyError("Unknown approach")
    selected = approach or next(iter(rows), "")
    common, transitions = rows.get(selected, ([], {}))
    match = re.match(r"^[A-Z](\d\d[LRC]?)(?:-?[A-Z0-9]+)?$",selected)
    runway = "RW"+match[1] if match and "RW"+match[1] in runways else ""
    legs = common + [leg for group in transitions.values() for leg in group]
    coords = resolve(install, airport, legs, runways)
    with (base/"earth_fix.dat").open() as f:
        next(f)
        cycle = next(f).partition("data cycle ")[2].split(",")[0]
    return {**{k:v for k,v in info.items() if k!="aptOffset"}, "airport":airport,"approaches":list(rows),"procedure":selected,"runway":runway,
            "common":common,"transitions":transitions,"coords":coords,"cycle":cycle,
            "faf":next((l["fix"] for l in common if l["role"]=="F"),""),
            "mapFix":next((l["fix"] for l in common if l["role"]=="M"),"")}

"""Local map imagery and along-route GPS estimates for the tablet."""
from functools import lru_cache
import math
import subprocess
import struct
import zipfile
from pathlib import Path
from navdata import airports, procedure


@lru_cache(maxsize=16)
def map_context(lat, lon):
    with zipfile.ZipFile(Path(__file__).with_name("map-context.zip")) as archive:
        try:
            return archive.read(f"{lat}_{lon}")
        except KeyError:
            return b'{"roads":[],"places":[]}'

@lru_cache(maxsize=12)
def imagery(install, lat, lon):
    if not (-90 <= lat < 90 and -180 <= lon < 180 and lat%10 == lon%10 == 0):
        raise ValueError("Invalid tile")
    path = install / "Resources/bitmaps/Earth Orbit Textures" / f"{lat:+03d}{lon:+04d}.dds"
    if not path.is_file():
        raise FileNotFoundError(path)
    return subprocess.run(["magick", str(path)+"[0]", "-alpha", "off", "-gamma", "1.55",
                           "-fuzz","1%", "-fill","#214962","-opaque","black",
                           "-quality","85","jpeg:-"], check=True, capture_output=True, timeout=15).stdout


@lru_cache(maxsize=2)
def airport_tiles(install):
    tiles = {}
    seen = set()
    for code, airport in airports(install).items():
        if id(airport) in seen or "datum_lat" not in airport or "datum_lon" not in airport:
            continue
        seen.add(id(airport))
        lat,lon=airport["datum_lat"],airport["datum_lon"]
        tiles.setdefault((math.floor(lat),math.floor(lon)),[]).append([code,lat,lon,airport.get("runwayEnds",[])])
    return tiles


@lru_cache(maxsize=1)
def navigation_tiles(install):
    from navigation import points
    tiles = {}
    for ident, kind, lat, lon, _ in points(install):
        if kind != 1:
            tiles.setdefault((math.floor(lat), math.floor(lon)), []).append((ident, lat, lon, kind))
    return tiles


@lru_cache(maxsize=24)
def airport_layout(install, code):
    airport = airports(install).get(code, {})
    if "aptOffset" not in airport:
        raise KeyError(code)
    path = install / "Global Scenery/Global Airports/Earth nav data/apt.dat"
    pavements, runways, taxiways, nodes = [], [], [], {}
    polygon = None
    with path.open("rb") as f:
        f.seek(airport["aptOffset"])
        f.readline()
        for raw in f:
            fields = raw.decode(errors="replace").split()
            if not fields:
                continue
            kind = fields[0]
            if kind in ("1", "16", "17", "99"):
                break
            if kind == "110":
                polygon = []
                ring = []
                pavements.append(polygon)
            elif polygon is not None and kind in ("111","112","113","114"):
                ring.append(list(map(float,fields[1:5 if kind in ("112","114") else 3])))
                if kind in ("113","114"):
                    polygon.append(ring)
                    ring = []
            else:
                polygon = None
                if kind == "100":
                    runways.append([float(fields[1]),fields[8],float(fields[9]),float(fields[10]),
                                    fields[17],float(fields[18]),float(fields[19])])
                elif kind == "1201":
                    nodes[fields[4]] = list(map(float,fields[1:3]))
                elif kind == "1202" and fields[4].startswith("taxiway"):
                    taxiways.append((fields[1], fields[2], " ".join(fields[5:])))
    return dict(pavements=pavements,runways=runways,
                taxiways=[[nodes[a],nodes[b],name] for a,b,name in taxiways if a in nodes and b in nodes])


@lru_cache(maxsize=48)
def water(install, lat, lon):
    if not (-90<=lat<90 and -180<=lon<180):
        raise ValueError("Invalid tile")
    bucket=f"{lat//10*10:+03d}{lon//10*10:+04d}"
    file=install/"Resources/map data/water"/bucket/f"{lat:+03d}{lon:+04d}.shp"
    if not file.is_file():
        return []
    polygons=[]
    data=file.read_bytes()
    pos=100
    while pos<len(data):
        size=struct.unpack_from(">I",data,pos+4)[0]*2
        start=pos+8
        pos=start+size
        if struct.unpack_from("<I",data,start)[0]!=5:
            continue
        count,n=struct.unpack_from("<II",data,start+36)
        offsets=(*struct.unpack_from(f"<{count}I",data,start+44),n)
        points=list(struct.iter_unpack("<dd",data[start+44+4*count:pos]))
        polygons.append([[[round(x,5),round(y,5)] for x,y in points[a:b]] for a,b in zip(offsets,offsets[1:])])
    return polygons


def nautical_miles(a,b):
    lat,lon=map(math.radians,a)
    lat2,lon2=map(math.radians,b)
    h=math.sin((lat2-lat)/2)**2+math.cos(lat)*math.cos(lat2)*math.sin((lon2-lon)/2)**2
    return 6880.13*math.asin(math.sqrt(min(1,h)))


def remaining_distance(live, points, index, destination):
    if not (0<=index<len(points) and points[index][0]==live["gpsFix"] and destination):
        return None
    distance=live["distance"]
    if not math.isfinite(distance) or distance<0:
        return None
    for i in range(index,len(points)):
        ident,coord,leg=points[i]
        if not ident or leg not in ("IF","TF","DF","CF"):
            return None
        if i>index:
            prev=points[i-1][1]
            if not prev or not coord:
                return None
            distance+=nautical_miles(prev,coord)
        if i==len(points)-1 and ident==destination:
            return distance
    return None


def destination_distance(install,live,info):
    if not live.get("gpsFix") or not live.get("airport"):
        return None
    if live["procedure"]:
        p=procedure(install,live["airport"],live["procedure"])
        pre=p["transitions"].get(live["transition"],[])
        common=p["common"]
        if pre and common and pre[-1]["fix"]==common[0]["fix"] and common[0]["type"]=="IF":
            common=common[1:]
        points=[]
        for leg in pre+common:
            points.append((leg["fix"],p["coords"].get(leg["fix"]),leg["type"]))
            if leg["role"]=="M":
                return remaining_distance(live,points,live["legIndex"],leg["fix"])
    elif len(info)>6:
        rows=[line.rsplit(" ",2) for line in info[6:]]
        points=[(ident,(float(lat),float(lon)),"TF") for ident,lat,lon in rows]
        if points[-1][0]==live["airport"]:
            return remaining_distance(live,points,int(info[5]),live["airport"])
    return None


@lru_cache(maxsize=2)
def elevation_raster(install, lat, lon):
    if not -90<=lat<90 or not -180<=lon<180:
        raise ValueError('Invalid elevation tile')
    key=Path(f'{lat//10*10:+03d}{lon//10*10:+04d}')/f'{lat:+03d}{lon:+04d}.dsf'
    for package in ('X-Plane 12 Demo Areas','X-Plane 12 Global Scenery'):
        file=install/'Global Scenery'/package/'Earth nav data'/key
        if file.is_file():break
    else:return None
    blob=file.read_bytes()
    if blob.startswith(b'7z'):
        blob=subprocess.run(['tar','-xOf',str(file)],check=True,capture_output=True,timeout=20).stdout
    if blob[:8]!=b'XPLNEDSF':raise ValueError('Invalid DSF')
    def atoms(start,end):
        while start+8<=end:
            tag,size=struct.unpack_from('<4sI',blob,start)
            if size<8 or start+size>end:raise ValueError('Invalid DSF atom')
            yield tag,start+8,start+size
            start+=size
    sections={t:(a,b) for t,a,b in atoms(12,len(blob)-16)}
    if b'SMED' not in sections:return None
    names=next((blob[a:b].split(b'\0') for t,a,b in atoms(*sections[b'NFED']) if t==b'NMED'),[])
    if b'elevation' not in names:return None
    layer=-1
    for tag,a,b in atoms(*sections[b'SMED']):
        if tag==b'IMED':
            layer+=1
            version,size,flags,w,h,scale,offset=struct.unpack_from('<BBHIIff',blob,a)
        elif tag==b'DMED' and layer==names.index(b'elevation'):
            if (version,size,flags&3)!=(1,2,1) or b-a!=w*h*2:raise ValueError('Unsupported elevation raster')
            import array
            import sys
            heights=array.array('h');heights.frombytes(blob[a:b])
            if sys.byteorder!='little':heights.byteswap()
            return heights, w, h, flags, scale, offset
    return None


@lru_cache(maxsize=48)
def elevation_tile(install, lat, lon):
    """Peak terrain in metres for each south-to-north 1/64 degree cell."""
    raster = elevation_raster(install, lat, lon)
    if raster is None:
        return None
    heights, w, h, flags, scale, offset = raster
    # Include shared edge samples of post-centred rasters in both cells.
    wx,hy=(w-1,h-1) if flags&4 else (w,h)
    grid=[]
    for y in range(64):
        row=[]
        for x in range(64):
            left=x*wx//64;right=min(w,math.ceil((x+1)*wx/64)+int(bool(flags&4)))
            peak=max(max(heights[j*w+left:j*w+right]) for j in range(y*hy//64,min(h,math.ceil((y+1)*hy/64)+int(bool(flags&4)))))
            row.append(round(peak*scale+offset) if peak!=-32768 else None)
        grid.append(row)
    return grid

@lru_cache(maxsize=16)
def shaded_relief(install, lat, lon):
    raster = elevation_raster(install, lat, lon)
    if raster is None:
        raise FileNotFoundError("Scenery unavailable")
    heights, w, h, flags, scale, offset = raster
    import sys
    # Normalize metres against horizontal sample spacing for consistent hill shading.
    spacing = 111120 / h
    weight = 65535 * scale * 0.24 / spacing
    return subprocess.run(["magick", "-size", f"{w}x{h}", "-depth", "16",
        "-endian", "LSB" if sys.byteorder=="little" else "MSB", "-define", "quantum:format=signed",
        "gray:-", "-flip", "-bias", "50%", "-define", "convolve:scale=1",
        "-morphology", "Convolve", f"3x3:{weight},0,0,0,0,0,0,0,{-weight}",
        "+level-colors", "#223a30,#9bad7f",
        "-quality", "90", "jpeg:-"], input=heights.tobytes(), capture_output=True,
        check=True, timeout=15).stdout

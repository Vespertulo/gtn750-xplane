"""Build offline 5-degree tiles from Natural Earth's 1:10m roads and populated_places_simple zips.
Usage: uv run --with 'pyshp<3' python automation/build_map_context.py roads.zip towns.zip
"""
import json
import math
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import shapefile

tiles = defaultdict(lambda: {"roads": [], "places": []})
def tile(n):
    return math.floor(n / 5) * 5

for shape in shapefile.Reader(sys.argv[1]).iterShapes():
    ends = [*shape.parts,len(shape.points)]
    for start,end in zip(ends,ends[1:]):
        pts = [[round(x,3),round(y,3)] for x,y in shape.points[start:end]]
        if len(pts)<2:
            continue
        xs,ys = zip(*pts)
        for lat in range(tile(min(ys)),tile(max(ys))+1,5):
            for lon in range(tile(min(xs)),tile(max(xs))+1,5):
                tiles[lat,lon]["roads"].append(pts)
for entry in shapefile.Reader(sys.argv[2]).iterShapeRecords():
    x,y=entry.shape.points[0]
    tiles[tile(y),tile(x)]["places"].append([entry.record.name,round(y,3),round(x,3)])
with zipfile.ZipFile(Path(__file__).resolve().parents[1]/"map-context.zip","w",zipfile.ZIP_DEFLATED,compresslevel=7) as out:
    for (lat,lon),data in tiles.items():
        out.writestr(f"{lat}_{lon}",json.dumps(data,separators=(",",":")))

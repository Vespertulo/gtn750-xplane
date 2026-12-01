"""Navigation search, terminal procedures and edits to X-Plane's 1100 flight plans."""
import hashlib
import heapq
import math
from collections import deque
import re
from functools import lru_cache
from navdata import airports, degrees, directory, parse_leg, read_runways, resolve


def distance(a, b, c, d):
    lat, dest = math.radians(a), math.radians(c)
    h = math.sin((dest-lat)/2)**2 + math.cos(lat)*math.cos(dest)*math.sin(math.radians(d-b)/2)**2
    return 6880.13*math.asin(math.sqrt(min(1, h)))


@lru_cache(maxsize=1)
def points(install):
    result = []
    for ident, a in airports(install).items():
        if 'datum_lat' in a and 'datum_lon' in a:
            result.append((ident, 1, a['datum_lat'], a['datum_lon'], a['name']))
    base = directory(install)
    with (base/'earth_fix.dat').open() as f:
        for line in f:
            v = line.split()
            if len(v)>=6 and v[1]!='Version' and v[0][0] in '-0123456789':
                result.append((v[2], 11, float(v[0]), float(v[1]), v[4]+' '+v[3]))
    with (base/'earth_nav.dat').open() as f:
        for line in f:
            v = line.split()
            if len(v)>=10 and v[0] in ('2','3'):
                result.append((v[7], int(v[0]), float(v[1]), float(v[2]), ' '.join(v[10:])+' '+v[9]))
    return result


@lru_cache(maxsize=1)
def frequencies(install):
    """kHz of NDBs (kind 2) and VORs (kind 3), keyed like the rows of points()."""
    result={}
    with (directory(install)/'earth_nav.dat').open() as f:
        for line in f:
            v=line.split()
            if len(v)>=10 and v[0] in ('2','3'):
                result[v[7],int(v[0]),float(v[1]),float(v[2])]=int(v[4])*(10 if v[0]=='3' else 1)
    return result


# CIFP approach id initial letters grouped the way the unit's APPR / RWY column names them, best first.
APPROACH_KINDS = {**dict.fromkeys("IG", "ILS"), **dict.fromkeys("LBUX", "LOC"), **dict.fromkeys("RPJH", "RNAV"),
                  **dict.fromkeys("DSVT", "VOR"), **dict.fromkeys("NQ", "NDB")}


@lru_cache(maxsize=4096)
def airport_summary(install, ident):
    """Longest runway in feet and the best published approach type ("VFR" without one)."""
    info = airports(install).get(ident, {})
    kinds = set()
    file = directory(install)/'CIFP'/(ident+'.dat')
    if re.fullmatch(r'[A-Z0-9]{2,7}', ident) and file.exists():
        for line in file.read_text().splitlines():
            if line.startswith('APPCH:'):
                kinds.add(APPROACH_KINDS.get(line.split(',', 3)[2].strip()[:1]))
    return dict(rwy=max((r['length'] for r in info.get('runways', ())), default=0),
                appr=next((k for k in ('ILS', 'LOC', 'RNAV', 'VOR', 'NDB') if k in kinds), 'VFR'))


def lookup(install, query, kind, lat, lon, nearest=False, info=False):
    if not (-90<=lat<=90 and -180<=lon<=180) or kind not in (0,1,2,3,11):
        raise ValueError('Invalid search')
    query=query.strip().upper()
    if not nearest and not query:
        return []
    hits=[]
    for ident,k,a,b,name in points(install):
        if kind and k!=kind and (kind,k)!=(11,28):
            continue
        if nearest:
            if abs(a-lat)>3.4:
                continue
        elif not ident.startswith(query) and not (k in (1,2,3) and query in name.upper()):
            continue
        nm=distance(lat,lon,a,b)
        if nearest and nm>200:
            continue
        hits.append((0 if nearest or ident==query else 1,nm,ident,k,a,b,name))
    freq=frequencies(install)
    return [dict(id=i,kind=k,lat=a,lon=b,name=n,nm=round(d,1),**({'freq':freq[i,k,a,b]} if (i,k,a,b) in freq else {}),**(airport_summary(install,i) if info and k==1 else {})) for _,d,i,k,a,b,n in heapq.nsmallest(40,hits)]


@lru_cache(maxsize=64)
def terminal(install, airport, family):
    if airport not in airports(install) or not re.fullmatch(r'[A-Z0-9]{2,7}',airport) or family not in ('SID','STAR'):
        raise ValueError('Invalid procedure selection')
    file=directory(install)/'CIFP'/(airport+'.dat')
    text=file.read_text().splitlines() if file.exists() else ()
    coordinates=read_runways(text)
    runways=set(coordinates)
    groups={}
    for line in text:
        if line.startswith(family+':'):
            v=[s.strip() for s in line.split(',')]
            # id/type keep the original list shape; the rest is what the map needs to draw the leg.
            groups.setdefault(v[2],{}).setdefault(v[3],[]).append(dict(parse_leg(line.split(',')),id=v[4],type=v[11]))
    result={}
    for name,parts in groups.items():
        choices={}
        common=parts.get('',[])+parts.get('ALL',[])
        for rw in sorted(runways):
            rwlegs=parts.get(rw) or (parts.get(rw[:-1]+'B') if rw[-1] in 'LR' else None)
            if not rwlegs and any(k.startswith('RW') for k in parts) and not parts.get('ALL'):
                continue
            choices[rw]=rwlegs or []
        transitions={k:v for k,v in parts.items() if k and k!='ALL' and not k.startswith('RW')}
        used=common+[l for v in choices.values() for l in v]+[l for v in transitions.values() for l in v]
        result[name]=dict(runways=choices,common=common,transitions=transitions,coords=resolve(install,airport,used,coordinates))
    return result


def unpack(raw):
    head, _, tail=raw.partition('\nNUMENR ')
    if not tail:
        raise ValueError('Unknown GPS flight plan format')
    count,*rows=tail.strip().splitlines()
    rows=[r.split() for r in rows]
    if int(count)!=len(rows) or any(len(r)!=6 for r in rows):
        raise ValueError('Incomplete GPS flight plan')
    # The G1000 promotes the first intermediate airport to ADEP after a PPOS start.
    # Its position in the enroute list still identifies it as an editable waypoint.
    if rows and rows[0][1]=='PPOS' and '\nSID ' not in head and any(r[2]=='ADEP' for r in rows[1:]):
        head=re.sub(r'(?m)^ADEP [^\n]+','DEP PPOS',head)
        for r in rows[1:]:
            if r[2]=='ADEP':r[2]='DRCT'
    return head.splitlines(),rows


def route_state(snapshot):
    raw,native=snapshot.split('\n--GPS--\n',1)
    head,rows=unpack(raw)
    fields=dict(l.strip().split(' ',1) for l in head[2:] if ' ' in l.strip())
    legs=[]
    for line in native.splitlines():
        segment,index,ident,alt,lat,lon=line.split('\t')
        legs.append(dict(segment=int(segment),index=int(index),id=ident,alt=int(alt),lat=float(lat),lon=float(lon)))
    return raw,dict(revision=hashlib.sha256((raw+'\n'+native).encode()).hexdigest()[:24],fields=fields,
                    enroute=[dict(id=r[1],kind=int(r[0]),via=r[2],lat=float(r[4]),lon=float(r[5])) for r in rows],legs=legs)


@lru_cache(maxsize=1)
def airway_network(install):
    routes={}
    with (directory(install)/'earth_awy.dat').open() as file:
        for line in file:
            v=line.split()
            if len(v)!=11 or v[6] not in ('N','F','B'):continue
            start,end=tuple(v[:3]),tuple(v[3:6])
            for name in v[10].split('-'):
                graph=routes.setdefault(name,{})
                if v[6]!='B':graph.setdefault(start,set()).add(end)
                if v[6]!='F':graph.setdefault(end,set()).add(start)
    return routes


@lru_cache(maxsize=1)
def airway_points(install):
    index={}
    for ident,kind,lat,lon,name in points(install):
        if kind in (2,3,11):
            region=name.split()[0] if kind==11 else name.split()[-1]
            index.setdefault((ident,region,str(kind)),[]).append((lat,lon))
    return index


def airway_choices(install,row,name=None):
    index=airway_points(install)
    start=next((k for k,coords in ((k,index[k]) for k in index if k[0]==row['id'] and k[2]==str(row['kind']))
                if any(abs(a-row['lat'])+abs(b-row['lon'])<.008 for a,b in coords)),None)
    network=airway_network(install)
    if not name:return sorted(n for n,graph in network.items() if start in graph)
    graph=network.get(name,{})
    if start not in graph:raise ValueError('Airway unavailable at this waypoint')
    paths={start:[]};queue=deque([start])
    while queue:
        cur=queue.popleft()
        for target in sorted(graph.get(cur,())):
            if target in paths or target not in index:continue
            paths[target]=paths[cur]+[target];queue.append(target)
    return {':'.join(k):v for k,v in paths.items() if v}


def along_track(rows,i,nm):
    if not math.isfinite(nm) or nm==0:raise ValueError('Enter a signed distance')
    j=i+(1 if nm>0 else -1)
    if not 0<=j<len(rows):raise ValueError('No adjacent leg in that direction')
    a,b=(tuple(map(float,rows[k][4:])) for k in (i,j))
    d=distance(*a,*b)
    if abs(nm)>=d or d<.01:raise ValueError('Distance must lie inside the adjacent leg')
    angle=d/3440.065
    t=abs(nm)/d
    weights=(math.sin((1-t)*angle)/math.sin(angle),math.sin(t*angle)/math.sin(angle))
    x=y=z=0
    for (lat,lon),w in zip((a,b),weights):
        lat,lon=map(math.radians,(lat,lon))
        x+=w*math.cos(lat)*math.cos(lon);y+=w*math.cos(lat)*math.sin(lon);z+=w*math.sin(lat)
    return math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x))


HOLD=re.compile(r'H\d\d[A-Z]')


def hold_lap(lat,lon,inbound,turn,minutes,kt):
    """One racetrack lap of 8 points ending at the fix; inbound is the true course. Radius kt/165 NM matches how X-Plane flies the turn."""
    r,length,s=kt/165,minutes*kt/60,1 if turn=='R' else -1
    right=lambda h:(math.cos(math.radians(h)),-math.sin(math.radians(h)))
    ahead=lambda h:(math.sin(math.radians(h)),math.cos(math.radians(h)))
    pts=[];pos=(0.,0.);h=inbound
    def arc():
        nonlocal pos,h
        cx,cy=pos[0]+r*s*right(h)[0],pos[1]+r*s*right(h)[1]
        for deg in (60,120,180):
            q=right(h+s*deg);pts.append((cx-r*s*q[0],cy-r*s*q[1]))
        pos=pts[-1];h=h+s*180
    arc()
    pos=(pos[0]+length*ahead(h)[0],pos[1]+length*ahead(h)[1]);pts.append(pos)
    arc()
    pts.append((0.,0.))
    k=math.cos(math.radians(lat))
    return [(lat+y/60,lon+x/(60*k)) for x,y in pts]


def make_edit(install,raw,msg):
    if msg['op'] in ('SID','STAR') and msg.get('airportPoint'):
        raw=make_edit(install,raw,dict(op='origin' if msg['op']=='SID' else 'destination',point=msg['airportPoint']))
    head,rows=unpack(raw)
    fields=dict(l.strip().split(' ',1) for l in head[2:] if ' ' in l.strip())
    op=msg['op']
    i=msg.get('index')
    if op in ('move','remove','insert') and (type(i)!=int or not 0<=i<len(rows)+(op=='insert')):
        raise ValueError('Waypoint changed')
    point=msg.get('point',{})
    if op in ('origin','destination','insert','direct','hold'):
        k,ident,a,b=point['kind'],point['id'],float(point['lat']),float(point['lon'])
        if k not in (1,2,3,11,28) or not re.fullmatch(r'[A-Z0-9]{1,10}',ident) or not (-90<=a<=90 and -180<=b<=180):
            raise ValueError('Invalid waypoint')
        if k!=28 and not any(p[:2]==(ident,k) and abs(p[2]-a)<.00001 and abs(p[3]-b)<.00001 for p in points(install)):
            raise ValueError('Waypoint absent from database')
        row=[str(k),ident,'DRCT','0',f'{a:.7f}',f'{b:.7f}']
    if op in ('origin','destination'):
        if k!=1:
            raise ValueError('Select an airport')
        origin=op=='origin'
        key,other,dependent=('ADEP','DEP',['DEPRWY','SID','SIDTRANS']) if origin else ('ADES','DES',['DESRWY','STAR','STARTRANS','APP','APPTRANS'])
        if fields.get(key)!=ident:
            for name in dependent:
                fields.pop(name,None)
        if rows and rows[0 if origin else -1][2] != ('ADES' if origin else 'ADEP') and (key in fields or other in fields) and rows[0 if origin else -1][1] in (fields.get(key),fields.get(other)):
            rows.pop(0 if origin else -1)
        # Promote the adjacent Direct-To airport instead of adding it a second time.
        if rows and rows[0 if origin else -1][1]==ident and rows[0 if origin else -1][2]=='DRCT':
            rows.pop(0 if origin else -1)
        fields.pop(other,None)
        fields[key]=ident
        row[2]=key
        rows.insert(0 if origin else len(rows),row)
    elif op in ('direct','insert'):
        if op=='direct':
            i=next((j for j,r in enumerate(rows) if r[1]==ident and abs(float(r[4])-a)<.001 and abs(float(r[5])-b)<.001),None)
            if i is None:
                i=len(rows)-int(bool(rows and rows[-1][2]=='ADES'))
                rows.insert(i,row)
        else:
            if i==0 and rows and rows[0][2]=='ADEP' or i==len(rows) and rows and rows[-1][2]=='ADES':
                raise ValueError('Insert between origin and destination')
            rows.insert(i,row)
    elif op=='hold':
        course,turn,minutes,kt,var=msg['course'],msg.get('turn'),msg.get('minutes',1),msg.get('kt',100),msg.get('magVar',0)
        num=lambda v:type(v) in (int,float) and math.isfinite(v)
        if type(course)!=int or not 0<=course<=359:raise ValueError('Course must be 0 to 359')
        if turn not in ('R','L'):raise ValueError('Turn must be R or L')
        if not num(minutes) or not .5<=minutes<=10:raise ValueError('Leg time must be 0.5 to 10 minutes')
        if not num(kt) or not 60<=kt<=300:raise ValueError('Speed must be 60 to 300 knots')
        if not num(var) or abs(var)>40:raise ValueError('Magnetic variation must be within 40 degrees')
        if HOLD.fullmatch(ident):raise ValueError('Invalid waypoint')
        rows[:]=[r for r in rows if not (HOLD.fullmatch(r[1]))]
        i=next((j for j,r in enumerate(rows) if r[1]==ident and abs(float(r[4])-a)<.001 and abs(float(r[5])-b)<.001),None)
        if i is None:
            i=len(rows)-int(bool(rows and rows[-1][2]=='ADES'))
            rows.insert(i,row)
        if rows[i][2]=='ADES':raise ValueError('Select an enroute waypoint')
        laps=6
        while laps>1 and len(rows)+8*laps>100:laps-=1
        lap=hold_lap(a,b,course-var,turn,minutes,kt)
        rows[i+1:i+1]=[['28',f'H{n:02d}'+'ABCDEFGH'[j],'DRCT','0',f'{la:.7f}',f'{lo:.7f}'] for n in range(1,laps+1) for j,(la,lo) in enumerate(lap)]
    elif op=='remove-hold':
        rows[:]=[r for r in rows if not (HOLD.fullmatch(r[1]))]
    elif op in ('airway','along'):
        if type(i)!=int or not 0<=i<len(rows):raise ValueError('Unknown route waypoint')
        if op=='along':
            nm=float(msg['nm'])
            a,b=along_track(rows,i,nm)
            insert=i+int(nm>0)
            label=next(('AT'+str(n).zfill(3) for n in range(1,1000) if all(r[1]!='AT'+str(n).zfill(3) for r in rows)),None)
            if label is None:raise ValueError('Along-track waypoint limit reached')
            rows.insert(insert,['28',label,'DRCT','0',f'{a:.7f}',f'{b:.7f}'])
        else:
            if rows[i][2]=='ADES':raise ValueError('Select an enroute entry point')
            entry=dict(id=rows[i][1],kind=int(rows[i][0]),lat=float(rows[i][4]),lon=float(rows[i][5]))
            path=airway_choices(install,entry,msg['airway']).get(msg['exit'])
            if not path:raise ValueError('Invalid airway exit')
            added=[]
            for k in path:
                coords=airway_points(install)[k]
                if len(set(coords))!=1:raise ValueError('Ambiguous airway waypoint')
                a,b=coords[0]
                added.append([k[2],k[0],msg['airway'],'0',f'{a:.7f}',f'{b:.7f}'])
            rows[i+1:i+1]=added
    elif op in ('move','remove'):
        if rows[i][2] in ('ADEP','ADES') or (i==0 and fields.get('DEP')==rows[i][1]):
            raise ValueError('Use the airport selector to change this endpoint')
        if op=='move':
            step=msg.get('step')
            if step not in (-1,1) or not 0<=i+step<len(rows) or rows[i+step][2] in ('ADEP','ADES') or (i+step==0 and fields.get('DEP')==rows[0][1]):
                raise ValueError('Waypoint cannot move past the endpoint')
            rows[i],rows[i+step]=rows[i+step],rows[i]
            for n in (i,i+step):rows[n][2]='DRCT'
        else:rows.pop(i)
    elif op in ('SID','STAR'):
        dep=op=='SID'
        airport=fields.get('ADEP' if dep else 'ADES','')
        name,rw,tr=msg['procedure'],msg['runway'],msg['transition']
        proc=terminal(install,airport,op).get(name)
        if not proc or rw not in proc['runways'] or tr and tr not in proc['transitions']:
            raise ValueError('Invalid terminal procedure')
        if not dep and fields.get('APP') and fields.get('DESRWY')!=rw:
            raise ValueError('Arrival runway differs from loaded approach')
        fields['DEPRWY' if dep else 'DESRWY']=rw
        fields[op]=name
        fields.pop(op+'TRANS',None)
        if tr:fields[op+'TRANS']=tr
    elif op in ('remove-SID','remove-STAR'):
        key=op[7:]
        fields.pop(key,None);fields.pop(key+'TRANS',None)
        if key=='SID' or not fields.get('APP'):fields.pop('DEPRWY' if key=='SID' else 'DESRWY',None)
    else:raise ValueError('Unknown route edit')
    # A non-airport endpoint also needs a DEP or DES record in an FMS file.
    for idx,apt,key in ((0,'ADEP','DEP'),(-1,'ADES','DES')):
        if rows and apt not in fields:fields[key]=rows[idx][1]
        elif not rows:fields.pop(key,None)
    if len(rows)>100:raise ValueError('GPS route capacity exceeded')
    keys=['CYCLE','ADEP','DEP','DEPRWY','SID','SIDTRANS','ADES','DES','DESRWY','STAR','STARTRANS','APP','APPTRANS']
    out=head[:2]+[k+' '+fields[k] for k in dict.fromkeys(keys+list(fields)) if k in fields]
    return '\n'.join(out+[f'NUMENR {len(rows)}']+[' '.join(r) for r in rows])+'\n'

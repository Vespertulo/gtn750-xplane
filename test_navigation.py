"""Exercise route edits against the installed cycle without changing the pilot's GPS."""
import re
from pathlib import Path
from navigation import airway_choices, along_track, distance, lookup, make_edit, route_state, terminal, unpack
from navdata import airports
from mapdata import elevation_tile, navigation_tiles, airport_tiles

install=Path.home()/'X-Plane 12'
raw='I\n1100 Version\nCYCLE 2406\nNUMENR 0\n'
def point(ident,k,lat=19,lon=-99):
    return next(p for p in lookup(install,ident,k,lat,lon) if p['id']==ident)
def edit(op,**args):
    global raw
    raw=make_edit(install,raw,dict(op=op,**args))
    return [r[1] for r in unpack(raw)[1]]

assert lookup(install,'',1,8.389,-82.436,True)[0]['id']=='MPDA'
for ident in ('SELKI','MALEK'):
    fix=point(ident,11,8.39,-82.44)
    assert (ident,fix['lat'],fix['lon'],fix['kind']) in navigation_tiles(install)[8,-83]
    plan=make_edit(install,raw,dict(op='direct',point=fix))
    assert unpack(plan)[1][0][:2]==[str(fix['kind']),ident]
assert any(row[0]=='MPDA' and row[3] for row in airport_tiles(install)[8,-83])
assert point('JFK',3,40,-73)['kind']==3
assert point('DAV',3,8.4,-82.4).get('freq')==114300
assert edit('destination',point=point('KJFK',1))==['KJFK']
assert edit('origin',point=point('MMTO',1))==['MMTO','KJFK']
assert edit('insert',point=point('TLC',3),index=1)==['MMTO','TLC','KJFK']
assert edit('insert',point=point('MEX',3),index=2)==['MMTO','TLC','MEX','KJFK']
assert edit('move',index=2,step=-1)==['MMTO','MEX','TLC','KJFK']
assert edit('remove',index=1)==['MMTO','TLC','KJFK']
assert edit('along',index=1,nm=2)==['MMTO','TLC','AT001','KJFK']
r=unpack(raw)[1];assert abs(distance(*map(float,r[1][4:]),*map(float,r[2][4:]))-2)<.0001
entry=point('TLC',3);assert 'V18' in airway_choices(install,entry)
assert edit('airway',index=1,airway='V18',exit='MEX:MM:3')[2]=='MEX'
assert '3 MEX V18 ' in raw
sid=terminal(install,'MMTO','SID')['KEBS3A'];assert 'RW33' in sid['runways']
edit('SID',procedure='KEBS3A',runway='RW33',transition='')
star=terminal(install,'KJFK','STAR')
name=next(n for n,p in star.items() if p['transitions'] and p['runways'])
rw=next(iter(star[name]['runways']));tr=next(iter(star[name]['transitions']))
edit('STAR',procedure=name,runway=rw,transition=tr)
assert 'SID KEBS3A\n' in raw and 'STAR '+name+'\n' in raw and 'STARTRANS '+tr+'\n' in raw
before=raw
coord=dict(id='USER01',lat=20.3,lon=-99.1,kind=28)
assert 'USER01' in edit('direct',point=coord)
assert 'SID KEBS3A' in raw and 'STARTRANS '+tr in raw
assert edit('direct',point=coord).count('USER01')==1
for args in [dict(op='remove',index=0),dict(op='SID',procedure='KEBS3A',runway='RW15',transition=''),dict(op='along',index=0,nm=-50)]:
    try:make_edit(install,raw,args)
    except ValueError:pass
    else:raise AssertionError(args)
# Pilot-defined holds: racetrack waypoints after the fix, replaced on a second hold, removed by remove-hold.
hold=lambda r:[x for x in unpack(r)[1] if re.fullmatch(r'H\d\d[A-Z]',x[1])]
base=raw
fix=point('TLC',3)
held=make_edit(install,base,dict(op='hold',point=fix,course=90,turn='R',minutes=1,kt=100,magVar=0))
rows=unpack(held)[1];hs=hold(held);k=[r[1] for r in rows].index('TLC')
assert len(hs)==48 and hs[0][1]=='H01A' and hs[-1][1]=='H06H' and [r[1] for r in rows[k+1:k+9]]==['H01'+c for c in 'ABCDEFGH']
assert all(r[0]=='28' for r in hs) and len(rows)==len(unpack(base)[1])+49-int('TLC' in [r[1] for r in unpack(base)[1]])
pos=lambda r:(float(r[4]),float(r[5]))
assert distance(*pos(rows[k]),*pos(hs[7]))<.001 and distance(*pos(rows[k]),*pos(hs[-1]))<.001
lap=hs[:8];width=distance(*pos(lap[2]),*pos(lap[7]))
assert abs(width-100/165*2)<.15*100/165*2
assert abs(distance(*pos(lap[2]),*pos(lap[3]))-100/60)<.15*100/60
assert pos(lap[3])[0]<pos(rows[k])[0]  # right turn from an eastbound inbound course goes south of the fix
left=make_edit(install,base,dict(op='hold',point=fix,course=90,turn='L',minutes=1,kt=100))
assert hold(left)[3][4]>=rows[k][4]
again=make_edit(install,held,dict(op='hold',point=fix,course=270,turn='L',minutes=2,kt=120,magVar=-5))
assert len(hold(again))==48 and again.count('TLC')==held.count('TLC')
assert 'H0' not in make_edit(install,again,dict(op='remove-hold')) and make_edit(install,held,dict(op='remove-hold'))==base
for args in [dict(course=360),dict(course=90.5),dict(turn='X'),dict(minutes=.4),dict(minutes=11),dict(kt=59),dict(kt=301),dict(magVar=41)]:
    try:make_edit(install,base,dict(op='hold',point=fix,**{**dict(course=90,turn='R'),**args}))
    except ValueError:pass
    else:raise AssertionError(args)
# Nearest airports carry the longest runway (from the apt.dat runway ends) and the best published approach type.
mpda=next(r for r in lookup(install,'',1,8.389,-82.436,True,True) if r['id']=='MPDA')
assert 8400<mpda['rwy']<8700 and mpda['appr']=='RNAV'
assert 'rwy' not in lookup(install,'',1,8.389,-82.436,True)[0] and lookup(install,'MPTO',1,9.07,-79.38,False,True)[0]['appr']=='ILS'
assert next(r for r in lookup(install,'',1,8.389,-82.436,True,True) if r['id']=='MP03')['appr']=='VFR'
info=airports(install)['MPDA']
assert info['city']=='David' and info['country']=='Panama' and info['elevation']==88 and info['runways'][0]['ids']==['04','22'] and info['runways'][0]['width']==148
e=elevation_tile(install,8,-83)
assert len(e)==64 and len(e[0])==64 and max(max(row) for row in e)>3300 and e[24][36]<100
print('Passed global search, nearest, endpoint preservation, ordering, along-track, airway, SID/STAR transitions, Direct-To and terrain.')

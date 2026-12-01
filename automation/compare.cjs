// Side-by-side sheets of our 600 × 708 screen and the trainer capture of the same page.
// usage: NODE_PATH=... node automation/compare.cjs <out-dir> [Page ...]   (server running, sim optional)
const {chromium}=require('playwright-core');const fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
const root=path.join(__dirname,'..'),key=fs.readFileSync(path.join(root,'.panel-key'),'utf8').trim();
// Setup that puts a waypoint of each type on view (real database rows; MPDA and its neighbours as the trainer shows them).
const WPT={1:"{id:'MPDA',kind:1,lat:8.389166667,lon:-82.436388889,name:'Enrique Malek Intl'}",11:"{id:'DILUT',kind:11,lat:8.313944444,lon:-82.495444444,name:'MP MPDA'}",
  3:"{id:'DAV',kind:3,lat:8.385894444,lon:-82.437605556,name:'DAVID VOR/DME MP',freq:114300}",2:"{id:'CHE',kind:2,lat:7.98233,lon:-80.410125,name:'CHITRE NDB MP',freq:440}"};
const wpt=(kind,tab='Info',id)=>`wptState.point[${kind}]=${id?`{id:'${id}',kind:1,lat:9.0714,lon:-79.3835,name:'Tocumen Intl'}`:WPT[kind]};wptState.kind=${kind};wptState.tab='${tab}';wptState.rwy=0`;
const pages={Home:['Home','Home'],Map:['Map','Map'],'Flight-Plan':['Active Flight Plan','Procedures.Activated-ENLIX'],
  Procedures:['Procedures','Procedures'],'Procedures.Approach':['Procedures – Approach','Procedures.ENLIX-Preview'],
  'Direct-To':['Direct-To','Direct-To'],Nearest:['Nearest','Nearest'],Utilities:['Utilities','Utilities'],
  System:['System','System'],'Waypoint-Info':['Waypoint Info','Waypoint-Info'],Transponder:['Transponder','Transponder'],
  // Nearest lists and Waypoint Info pages (C1)
  'Nearest.Airport':['Nearest Airport','Nearest.Airport'],'Nearest.Intersection':['Nearest Intersection','Nearest.Intersection'],
  'Nearest.VOR':['Nearest VOR','Nearest.VOR'],'Nearest.NDB':['Nearest NDB','Nearest.NDB'],
  'Waypoint-Info.Airport':['Waypoint Info – Airport','Waypoint-Info.Airport',wpt(1,'Info')],
  'Waypoint-Info.Airport-Frequencies':['Waypoint Info – Airport','Waypoint-Info.Airport-Frequencies',wpt(1,'Frequencies')],
  'Waypoint-Info.Airport-Runways':['Waypoint Info – Airport','Waypoint-Info.Airport-Runways',wpt(1,'Runways')],
  'Waypoint-Info.Airport-Procedures':['Waypoint Info – Airport','Waypoint-Info.Airport-Procedures',wpt(1,'Procedures')],
  'Waypoint-Info.Airport-Preview':['Waypoint Info – Airport','Waypoint-Info.Airport-Preview',wpt(1,'Preview')],
  'Waypoint-Info.Intersection':['Waypoint Info – Intersection','Waypoint-Info.Intersection',wpt(11)],
  'Waypoint-Info.VOR':['Waypoint Info – VOR','Waypoint-Info.VOR',wpt(3)],'Waypoint-Info.NDB':['Waypoint Info – NDB','Waypoint-Info.NDB',wpt(2)],
  // the same pages at Tocumen (MPTO), an airport with procedures
  'Nearest.Airport-MPTO':['Nearest Airport','Nearest.Airport'],
  'Waypoint-Info.Airport-MPTO-Procedures':['Waypoint Info – Airport','Waypoint-Info.Airport-Procedures',wpt(1,'Procedures','MPTO')],
  // [page, trainer capture, setup run before render, script run after render] for states that need more than the page name
  'Direct-To.FPL':['Direct-To','Direct-To.FPL',"directTo={tab:'FPL'}"],'Direct-To.Nearest':['Direct-To','Direct-To.Nearest',"directTo={tab:'NRST APT'}"],
  'Direct-To.Identifier':['Find Waypoint','Direct-To.Identifier',"pointIntent={op:'dto'}","for(const c of 'ENLIX')[...document.querySelectorAll('.keys button')].find(b=>b.textContent===c).click()"],
  Departure:['Departure','Procedures.Departure',"terminalForm={family:'SID',airport:'MPDA',name:'',rw:'',transition:'',options:null};loadTerminal()"],
  'Departure-MMHO':['Departure','Procedures.Departure',"terminalForm={family:'SID',airport:'MMHO',name:'',rw:'',transition:'',options:null};loadTerminal()"],
  COM:['COM Standby','COM',"radioState.value='122.90'"],
  Hold:['Hold At Waypoint','Direct-To.Hold',"holdForm={point:{id:'ENLIX',kind:11,lat:8.31,lon:-82.63},course:250,dir:'Inbound',turn:'R',minutes:1}"],
  'Hold-Course':['Number Entry','Direct-To.Hold-Course',"numberEntry={title:'Course Angle',format:v=>v+'°',max:3,ok:()=>true,apply(){}}","for(const c of '250')[...document.querySelectorAll('.keys button')].find(b=>b.textContent===c).click()"],
  'Select-Approach':['Select Approach','Procedures.Select-Approach',"approach='RNAV 04';selection='Vectors';historyStack=['Home','Procedures – Approach']"],
  'Select-Transition':['Pick','Procedures.Select-Transition',"historyStack=['Home','Procedures – Approach'];approach='RNAV 04';selection='Vectors';picker={title:'Select Transition – MPDA RNAV 04',items:[['V','Vectors'],['E','ENLIX'],['S','ESLEK']],current:'V',apply(){}}"],
  // B4: Find pages, Audio and Intercom
  'COM.Find':['Radio Find','COM.Find',"selectedRadio='com1';findTab='Recent';saveFreqList('com1','recent',[135670,122900,136970,121500,123500])"],
  'COM.Nearest':['Radio Find','COM.Nearest',"selectedRadio='com1';findTab='Nearest'"],
  'COM.Flight-Plan':['Radio Find','COM.Flight-Plan',"selectedRadio='com1';findTab='Flight Plan';flightRoute={fields:{ADEP:'MPDA'},legs:[]}"],
  'COM.MPDA':['Radio Airport','COM.MPDA',"selectedRadio='com1';findTab='Nearest';freqAirport={id:'MPDA',name:'Enrique Malek Intl'}"],
  'NAV.Find':['Radio Find','NAV.Find',"selectedRadio='nav1';findTab='Recent';saveFreqList('nav1','recent',[114300,117400,108000,114350,117950])"],
  'NAV.Nearest':['Radio Find','NAV.Nearest',"selectedRadio='nav1';findTab='Nearest'"],
  Audio:['Audio Panel','Audio'],'Audio.Playback':['Audio Panel','Audio.Playback'],
  Intercom:['Intercom Setup','Intercom',"seat=0",'seatOpen=false;showSeat()'],'Intercom.Pilot':['Intercom Setup','Intercom.Pilot',"seat=0",'seatOpen=true;showSeat()'],
  'Intercom.Copilot':['Intercom Setup','Intercom.Copilot',"seat=1",'seatOpen=true;showSeat()'],'Intercom.Passengers':['Intercom Setup','Intercom.Passengers',"seat=2",'seatOpen=true;showSeat()'],
  'Wind-Track':['DALT / TAS / Winds','Utilities.Wind-Track',"windValues.alt=5500;windValues.baro=29.92;windValues.cas=120;windValues.tat=12;windValues.trk=5;windValues.hdg=9;windValues.gs=130"],
  'Along-Track':['Along Track','Flight-Plan.Along-Track',"selectedLeg={id:'ENLIX',enroute:0}","for(const c of '0')[...document.querySelectorAll('.keys button')].find(b=>b.textContent===c).click()"]};
(async()=>{
  const out=process.argv[2],wanted=process.argv.slice(3);fs.mkdirSync(out,{recursive:true});
  const b=await chromium.launch({channel:'chrome',headless:true});
  const p=await b.newPage({viewport:{width:1180,height:820},hasTouch:true});
  await p.route('**/control',r=>r.abort());
  let at=[8.3911,-82.4349];   // near MPDA; the -MPTO sheets move it to Tocumen
  await p.route('**/position',r=>r.fulfill({json:{lat:at[0],lon:at[1],heading:0,feet:20}}));
  await p.goto('http://localhost:8750/#key='+key);await p.waitForTimeout(2500);
  await p.evaluate(()=>{document.querySelector('.unit').style.zoom=1;});
  for(const [name,[title,ref,setup,after]] of Object.entries(pages)){
    if(wanted.length&&!wanted.includes(name))continue;
    const want=/MPTO/.test(name)?[9.0713,-79.3835]:[8.3911,-82.4349];
    if(want[0]!==at[0]){at=want;await p.waitForTimeout(800);}
    await p.evaluate(([t,setup,after])=>{historyStack=['Home'];if(setup)(0,eval)(setup);page=t;render();if(after)(0,eval)(after);document.querySelector('.unit').style.zoom=1;drawMap();},[title,setup,after]);
    await p.waitForTimeout(name==='Map'?5000:/Hold|Departure|Arrival|Approach/.test(name)?3500:1200);
    const ours=path.join(out,name+'.ours.png');
    await p.locator('.display').screenshot({path:ours});
    execFileSync('magick',[ours,'-shave','4x4',path.join(root,'references/trainer600',ref+'.png'),'+append',path.join(out,name+'.png')]);
    fs.unlinkSync(ours);
  }
  await b.close();
})();

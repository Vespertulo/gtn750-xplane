# Garmin GTN 750, GFC 500 and G5 style panel for X-Plane 12, for Windows and Android tablets

A web panel for instrument practice at home: a GTN 750-style navigator on a tablet with a GFC 500-style autopilot controller and an engine monitor beside it, and two G5-style flight instruments on a phone. X-Plane 12 flies the airplane; the panel reads and controls it live through a small Python bridge.

> **This fork runs on Windows and is used with an Android tablet.** It is based on [arturodz/gtn750-xplane](https://github.com/arturodz/gtn750-xplane) by Arturo Díaz, which was written for a **Mac** with an **iPad** and an iPhone. All the panel itself is his work; this fork adds what it takes to run the bridge and X-Plane on a Windows PC and to use the panel from Chrome on an Android tablet or phone. The original still works on a Mac; see [On a Mac](#on-a-mac).

Overview with screenshots of the original: https://arturodiaz.com/gtn750/

**Unofficial.** A personal training aid for home simulator use, built for my own IFR training. It is not affiliated with, endorsed by or derived from the software of Garmin Ltd. or J.P. Instruments. GTN, GFC and G5 are Garmin trademarks and EDM is a J.P. Instruments trademark. Not for real-world navigation.

## Quick start (demo, no X-Plane)

Try the panel on your tablet in a minute, without X-Plane:

1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"** in the installer.
2. Download or clone this repository, open its folder and double-click **`run-demo.bat`**. If Windows Firewall asks, allow Python on **private networks**.
3. The window prints the addresses to open, such as `http://192.168.1.20:8750/`. Open that address in Chrome on the Android tablet, on the same Wi-Fi as the PC.
4. Tap the **panel key** (right bezel of the GTN, between HOME and D➜) to switch between the GTN 750, the G5s and the Radios.

To fly with X-Plane instead, follow Install and Run below.

## What you need

- A **Windows** PC running **X-Plane 12** (12.1 or later, for its built-in web API) with the Laminar **Cessna 172 SP G1000**. The bridge drives that aircraft's GPS and autopilot and refuses others. A Mac works too (see [On a Mac](#on-a-mac)).
- The **FlyWithLua** plugin for X-Plane 12.
- **Python 3.10+** from python.org, with "Add python.exe to PATH" ticked. No packages to install.
- An **Android tablet** for the GTN, autopilot and engine monitor, and optionally a phone for the two G5s, on the same Wi-Fi as the PC. Chrome on Android works; so does any modern browser, including one on the PC itself, or an iPad and iPhone as in the original.
- Optional: current navigation data in X-Plane (for example a Navigraph subscription installed with their FMS Data Manager). Without it you get the older cycle that ships with X-Plane.
- Optional: [ImageMagick](https://imagemagick.org/script/download.php#windows) for the satellite map background. In its installer, tick "Add application directory to your system path".

## New: native X-Plane plugin (no Python, no FlyWithLua)

The panel can now also run as a regular X-Plane 12.1+ plugin, `GTN750.xpl`, which replaces `server.py` and the FlyWithLua script. Copy the `GTN750` folder from the **X-Plane plugin** workflow's download into `X-Plane 12\Resources\plugins\` and use **Plugins > GTN 750 Panel > Show tablet addresses**. See [plugin/README.md](plugin/README.md). The Python bridge below still works and is still what demo mode uses.

## Install

The commands below are for **PowerShell**. Replace `C:\X-Plane 12` with your X-Plane folder if it is elsewhere.

1. Get the code, with [Git for Windows](https://git-scm.com/download/win):
   ```powershell
   git clone https://github.com/Vespertulo/gtn750-xplane-windows.git
   cd gtn750-xplane-windows
   ```
   Or download the ZIP from GitHub (Code → Download ZIP) and extract it.
2. Install the X-Plane side. From the repository folder:
   ```powershell
   copy GTNTraining.lua "C:\X-Plane 12\Resources\plugins\FlyWithLua\Scripts\"
   mkdir "C:\X-Plane 12\Output\GTNTraining"
   ```
3. Nothing else to set up in X-Plane: its built-in web API is on by default and listens on port 8086 on the PC only. If you turned it off, turn it back on in X-Plane's Network settings.

## Run

1. Start X-Plane and load a flight in the **Cessna 172 SP G1000**. If X-Plane was already running when you copied the script, reload FlyWithLua's scripts from its menu.
2. Start the bridge from the repository folder, passing your X-Plane folder:
   ```powershell
   python -X utf8 server.py "C:\X-Plane 12"
   ```
   `-X utf8` makes Python read X-Plane's data files as UTF-8. The first time, allow Python through Windows Firewall on **private networks** when asked.
3. The window prints the addresses to open. On the Android tablet open `http://<PC IP address>:8750/` in Chrome, and on the phone `http://<PC IP address>:8750/g5`. To find the PC's IP address, run `ipconfig` and look for "IPv4 Address" under your Wi-Fi or Ethernet adapter.
4. For a full screen, tap the full-screen key at the bottom of the GTN bezel (bottom right on the G5 page); tap it again to leave. Or in Chrome open the ⋮ menu → **Add to Home screen** and open the panel from that icon, which starts it full screen every time.

Any device on your local network can control the simulator. To require a key instead, start with `python -X utf8 server.py "C:\X-Plane 12" --require-key`, open `http://127.0.0.1:8750/pair` in a browser on the PC, and open the address it shows on each device, with the PC's IP address in place of the `.local` name.

The bezel and screen keep the unit's native 600 × 708 pixels and scale as a whole. Landscape puts the autopilot and engine monitor in a column beside the GTN; portrait puts them underneath.

### On a Mac

The original Mac setup still works. Use `cp GTNTraining.lua ~/"X-Plane 12/Resources/plugins/FlyWithLua/Scripts/"` and `mkdir -p ~/"X-Plane 12/Output/GTNTraining"`, then `python3 server.py` (it looks in `~/X-Plane 12` unless you pass a folder) or `python3 server.py --demo`. Devices can use the Mac's `.local` name, from System Settings → General → Sharing → Local hostname.

## Demo mode (no X-Plane)

To try the panel without X-Plane, double-click `run-demo.bat` in the repository folder, or run:

```powershell
python server.py --demo
```

In a Git clone, `run-demo.bat` first pulls the latest changes of the current branch. Nothing else is needed: no X-Plane, no FlyWithLua, no navigation data.

The bridge then uses a small bundled sample database (David, Panama, a few nearby airports and the RNAV 04 approach into MPDA) and a simulated C172 instead of the simulator. The airplane starts 10 NM before ENLIX on autopilot, flies the approach, the missed approach and two laps of the hold at ESLEK, and then starts over (about 30 minutes a round). The window prints the addresses to open on the tablet (`http://<PC IP address>:8750/`) and phone (`/g5`); allow Python through the firewall on private networks if asked.

**Two G5s on your phone, in demo mode.** The G5 page runs from the same demo: start it as above, then on the phone open `http://<computer IP>:8750/g5` (the "G5s" address the terminal prints). Both instruments show the simulated airplane live: attitude, airspeed and altitude tapes, the HSI with the GPS course and glide path, and a bit of light chop so they move on straight legs. The status line at the bottom says "Demo". The knobs work too: heading bug, baro (the altitude tape follows it) and altitude, plus course when the GTN is on VLOC or GPS OBS. During the approach the demo pilot sets the selected altitude to each step-down altitude, so a change to the altitude knob there is overridden. The tablet (GTN) and the phone (G5s) can be open at the same time and show the same flight.

**The radio stack, in demo mode.** Open `http://<computer IP>:8750/avionics` (the "Radios" address the terminal prints) on the tablet. It shows an audio panel, COM 1 / NAV 1, COM 2 / NAV 2, a transponder, a DME and an ADF, and fills the screen without scrolling in either orientation (two columns in landscape). In the demo, NAV 1 and NAV 2 are on the DAVID VOR/DME (114.30), so the DME counts down the distance, ground speed and minutes to the station; tune a NAV to anything else and the DME shows dashes.

**Switching panels.** Each page has a small panel key: on the GTN it is on the right bezel between HOME and D➜, on the G5 and radio pages it is in the bottom-left corner. Tap it and pick GTN 750, G5 or Radios. If the page was in full screen, the next page shows "Tap to return to full screen", because browsers leave full screen when the page changes; one tap turns it back on. From a Home Screen icon the panel stays full screen with no extra tap.

The panel works as with X-Plane: autopilot keys and knobs, radios, transponder, Direct-To, flight plan edits and loading or activating the approach all act on the simulated airplane. With HDG selected it follows the heading bug; otherwise it keeps flying the GPS flight plan, even with the autopilot off. The sample data is approximate and partly made up, so use it for trying the panel, not for navigation. The map has no satellite or terrain background in demo mode.

## Using it

### GTN 750

- **Home** opens the pages: Map, Terrain, Flight Plan, PROC, Nearest, Waypoint Info, Utilities, System. The bezel **HOME** key returns here (hold it for the map) and **Direct-To** opens Direct-To from anywhere.
- **Map**: tap the north arrow for Track Up / North Up, **In/Out** to change range, the four corner fields to choose their data, and the leg strip to open the flight plan. **CDI** switches GPS / VLOC and **OBS** toggles OBS (or unsuspends).
- **Flight Plan**: tap a row for Waypoint Options (activate leg, insert before/after, move, along-track offset, load airway, hold at waypoint, Direct-To, remove). Origin, Destination and Add Waypoint are under the list.
- **PROC**: Departure, Arrival and Approach. Choose the airport, procedure, runway and transition from the list pages, check the sequence and the preview map, then **Load** (or **Load Approach & Activate**). Activate Vectors To Final and Activate Missed Approach are on the PROC page.
- **Direct-To**: pick the waypoint with the keypad, from the flight plan (FPL) or from the nearest airports (NRST APT), optionally set a **Course To**, then **Activate**. **Hold** opens Hold at Waypoint: course, inbound/outbound, turn direction and leg time, then **Load Hold**. A pilot-defined hold is flown as a racetrack of waypoints in the flight plan and shows as one "Hold at …" row; remove it from that row's options.
- **Nearest** lists airports, intersections, VORs and NDBs. Tapping one opens its **Waypoint Info** page (info, preview, procedures, runways, frequencies). Press Direct-To there to go to it.
- **COM / NAV**: tap the active frequency to swap it with standby. Tap the standby frequency to tune: type digits only (2-1-5 gives 121.500), **Enter** sets standby, **XFER** sets it and makes it active, **Find** lists recent, nearest, flight plan and saved frequencies.
- **XPDR**: tap the code to enter a squawk or change mode. **Audio Panel** and **Intercom** open their pages from the top strip.

### GFC 500

Tap a mode key to engage it; armed and active modes are lit. Drag the **HDG** and **ALT SEL** knobs to turn them (the airplane follows while you drag), tap a knob for a keypad, hold it to sync to the current heading or altitude. Drag the wheel toward UP or DN to change the VS or IAS reference.

### Engine monitor

RPM and manifold pressure dials, EGT and CHT bars per cylinder with the CHT limit, oil and fuel flow gauges, and fuel used, remaining and endurance. Tap a cylinder to select it. Limits come from the aircraft loaded in X-Plane. A TIT column appears on turbocharged engines.

### G5s (phone)

Attitude on one, HSI on the other. Turn a knob by dragging on it; tap it for the menu (heading, course, altitude, baro). On the HSI, **CTR** centres the needle, and holding the knob syncs the heading bug.

### Radio stack (`/avionics`)

An original, generic radio stack for X-Plane's standard radios, whichever aircraft is loaded:

- **Audio panel**: COM 1 MIC / COM 2 MIC choose the transmitter; COM 1, COM 2, NAV 1, NAV 2, ADF, DME and MKR toggle what you hear. The O, M and I lamps light over marker beacons.
- **COM / NAV**: the knobs tune the standby frequency. Tap or hold the outer ring for MHz and the center for kHz; the left half goes down, the right half up (a mouse wheel turns kHz, Shift+wheel MHz). Tap a standby frequency to type it. **⇄** swaps active and standby. Under NAV active is the station identifier when one is received.
- **Transponder**: OFF / SBY / ON / ALT, four digit keys for the code (CLR deletes a digit), VFR for 1200 and IDENT. In ALT the window shows the pressure altitude being reported.
- **DME**: N1 / N2 picks the receiver, FREQ / GS/T picks what the window shows next to the distance (the NAV frequency, or ground speed and minutes to the station).
- **ADF**: ON/OFF, ADF (antenna or ADF mode), BFO, FRQ ⇄ to swap, FLT/ET for the flight and elapsed timers and SET/RST to restart the elapsed timer. The knob tunes the standby in 10 kHz (ring) and 1 kHz (center) steps; tap the standby to type it.

Tap the status line at the bottom for these hints on the tablet.

## Navigation data

The panel reads the same data X-Plane uses: `Custom Data` in the X-Plane folder if you have installed a cycle there, otherwise X-Plane's default data. After installing a new cycle, restart X-Plane; the bridge picks it up on its own.

## Troubleshooting

- **The tablet cannot open the page**: check that the tablet and the PC are on the same Wi-Fi, and that you typed the PC's current IP address (run `ipconfig` again; it can change after a restart). Type `http://` in front, since Chrome may otherwise search for it.
- **The page works on the PC but not on the tablet**: Windows Firewall is blocking Python. Open Windows Security → Firewall & network protection → Allow an app through firewall, and tick **Private** for Python. Also check that Windows treats your Wi-Fi as a **Private** network (Settings → Network & internet → Wi-Fi → your network).
- **"python is not recognized"**: Python is not on the PATH. Run the python.org installer again, choose Modify, and tick "Add Python to environment variables", or use `py` instead of `python`.
- **Chrome's address bar stays on screen**: tap the full-screen key on the panel, or add the panel to the home screen (⋮ → Add to Home screen) and open it from that icon. If the bars come back after switching panels, tap "Tap to return to full screen".
- **"X-Plane offline" or dashes everywhere**: no flight is loaded, or X-Plane's web API is off. Load a flight, and check X-Plane's Network settings.
- **Loading a procedure or flight plan change fails**: the aircraft is not the Laminar C172 G1000, or `GTNTraining.lua` is not loaded (check FlyWithLua's menu, and that `Output\GTNTraining` exists in the X-Plane folder).
- **A UnicodeDecodeError when the bridge reads X-Plane's data**: start it with `python -X utf8`, as in Run.
- **Keys do nothing and a "read only" banner shows**: the bridge was started with `--require-key`; pair the device as described in Run.

## Development

`server.py` serves the pages and talks to X-Plane's web API (port 8086) and UDP data output (port 49000). `demo.py` stands in for both in demo mode: it writes the sample data in X-Plane's file formats and answers the same web API calls from a simulated airplane. `GTNTraining.lua` edits the GPS flight plan from inside the simulator. Front-end code is plain JavaScript and CSS with no build step.

Tests run against the local bridge and never write to the simulator. The commands below are for Git Bash; in PowerShell, set `$env:NODE_PATH = "<folder with playwright-core>"` first and drop the `NODE_PATH=` prefix:

```sh
python test_navigation.py
NODE_PATH=<folder with playwright-core> node test_panel.cjs
NODE_PATH=<folder with playwright-core> node automation/test_navigation_touch.cjs
NODE_PATH=<folder with playwright-core> node automation/test_g5.cjs
```

`automation/test_avionics.cjs` changes the radios, so it refuses to run unless the bridge was started with `--demo`.

`automation/test_switcher.cjs` checks the panel key on all three pages; it only reads, so it runs against the demo or X-Plane.

`automation/test_approach_touch.cjs` is different: it loads an approach into the running simulator on purpose.

Working notes from the build are in [docs/NOTES.md](docs/NOTES.md).

## Limits

Only the Laminar C172 G1000 is supported for now. Traffic, weather, charts, obstacles and terrain alerting are not simulated. Pilot-defined holds are approximated with waypoints, and curved (RF) legs are drawn but were not flight-tested.

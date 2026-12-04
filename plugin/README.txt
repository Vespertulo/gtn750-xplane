GTN 750 Panel - X-Plane 12 plugin (Windows)
===========================================

Needs X-Plane 12.1 or later and an aircraft whose GPS X-Plane runs itself
(G1000, GNS 430/530 or FMS). The Laminar Cessna 172 SP G1000 is the most tested.
No Python and no FlyWithLua needed.

Install
1. Close X-Plane.
2. Copy this whole GTN750 folder into  X-Plane 12\Resources\plugins\
   You should end up with  X-Plane 12\Resources\plugins\GTN750\win_x64\GTN750.xpl
3. If you used the old Python version, delete GTNTraining.lua from
   X-Plane 12\Resources\plugins\FlyWithLua\Scripts\  (it is no longer needed).
4. Start X-Plane and load a flight in any aircraft with a GPS.
5. Menu Plugins > GTN 750 Panel > Show tablet addresses. Open the addresses it
   shows on the tablet (GTN) and on the phone (/g5).
   The panel key on each page switches to the G5s, Radios (/avionics) and
   Engines (/engines).
   If Windows asks whether X-Plane may use the network, allow private networks.

Settings: copy settings-example.txt to settings.txt and edit it.
Log: X-Plane 12\Log.txt (lines starting with "GTN750").

# GTN 750 · GFC 500 · G5 · engine monitor panel for X-Plane 12

A web panel for simulator practice: a GTN 750-style navigator on an iPad, a GFC 500-style autopilot controller, a JPI-style engine monitor and two G5-style flight instruments on an iPhone, all driven live by X-Plane 12 through a small Python bridge.

Overview with screenshots: https://arturodiaz.com/gtn750/

**Unofficial.** This is a personal training aid for home simulator use. It is not affiliated with, endorsed by or derived from the software of Garmin Ltd. or J.P. Instruments; GTN, GFC and G5 are trademarks of Garmin, and EDM is a trademark of J.P. Instruments. It is not for real-world navigation. Navigation data comes from your own X-Plane installation.

Quick start: with X-Plane 12 running the Laminar Cessna 172 SP G1000, run `python3 server.py` and open `http://<your-Mac>.local:8750/` on the iPad and `http://<your-Mac>.local:8750/g5` on the iPhone (same Wi-Fi). Copy `GTNTraining.lua` into FlyWithLua's Scripts folder first. Details below (notes are in Spanish and English as they were written).

The side-by-side comparison tooling (`automation/compare.cjs`) expects your own trainer captures in `references/trainer600/`, which are not part of this repository.

---

# iPad GTN 750 practice panel

## Práctica en la C172 G1000

En este Mac el puente está instalado en X-Plane 12.4.4. Selecciona la Cessna 172SP G1000 de Laminar. Ejecuta `python3 server.py` en este directorio y abre [el enlace de emparejamiento en el Mac](http://127.0.0.1:8750/pair). Abre la dirección que indica en Safari del iPad, en la misma red de confianza. El enlace privado habilita los controles. La página sin clave permite observación. Safari recuerda el emparejamiento para las pestañas que usan la misma dirección de la Mac.

En **PROC → Approach**, toca **Airport**, busca por código o nombre y selecciona la aproximación y la transición. Por ejemplo, en MMHO puedes elegir RNAV 05 e ILUDA. La lista procede de los archivos CIFP del ciclo instalado en X-Plane. **Load Approach & Activate** envía el procedimiento al GPS de la C172. En la franja superior comprueba el CDI y el fijo activo. Direct-To permite buscar aeropuertos, VOR, NDB e intersecciones del ciclo instalado o introducir latitud y longitud en grados decimales. También permite elegir una fila del plan activo o un punto de Nearest. La línea magenta conecta el avión con el destino del Direct-To. La tecla NAV del piloto automático controla el seguimiento. En el panel inferior, HDG, NAV, APR, ALT, VS, IAS, VNAV y AP actúan sobre el piloto automático de X-Plane. Sus indicadores leen el estado del avión. Toca HDG en la perilla izquierda, ALT SEL en la derecha, o la rueda central para elegir VS o IAS para editar el objetivo. Set envía el valor y comprueba la lectura del avión. Back descarta el cambio. Las teclas de modo actúan por separado. Para un descenso con perfil vertical, selecciona el límite de descenso con ALT SEL y pulsa VNAV. El panel lee del avión si VNAV está armado o si capturó la trayectoria. APR tiene su propia indicación para la senda de aproximación. Si VNAV no arma, revisa CURRENT VNV PROFILE en la página FPL del MFD. En el C172, una restricción publicada en blanco puede quedar como referencia. Para designarla, activa el cursor FMS, selecciona el campo ALT del fijo y confirma su altitud y referencia MSL con ENT. Verifica que la altitud esté azul y que ACT VNV WPT muestre el objetivo antes de armar VNAV desde el iPad. En **PROC**, la acción de frustrada usa la tecla SUSP del PFD cuando el GPS llega suspendido al punto de aproximación frustrada identificado en los datos. Utiliza la página normal del PFD para esa operación.

COM1 y NAV1 permiten entrada, espera y transferencia. El panel de audio conmuta los receptores monitorizados y el micrófono transmisor del simulador. Intercom simula los controles individuales de cada asiento y produce una señal de prueba en el iPad. El mapa sigue al avión y combina las texturas terrestres y el agua de X-Plane con aeropuertos, fijos, carreteras y poblaciones. El Mac convierte las texturas DDS con ImageMagick (`magick`). Las capas de carreteras y poblaciones proceden de Natural Earth 1:10m y están incluidas para uso sin conexión.

En Map toca una esquina, o usa Menu → Change User Fields, para elegir los cuatro campos que conserva Safari. GS usa nudos. DIS, ETE y ETA se refieren al fijo activo. Los campos “to Dest” y “at Dest” estiman el recorrido restante al punto de aproximación frustrada o al aeropuerto final de una ruta en tránsito. Los tiempos utilizan velocidad sobre el suelo actual y hora UTC del simulador. Aparece un guion cuando falta una solución o el tramo restante contiene una espera, vector u otra geometría sin resolver. Charts abre la carta local RNP 04 para comparar con el ejercicio. Utilities incluye la calculadora DALT/TAS/Winds.

En una instalación nueva de FlyWithLua para macOS, crea `Output/GTNTraining` bajo X-Plane y copia `GTNTraining.lua` a `Resources/plugins/FlyWithLua/Scripts/`. Carga el avión o recarga los scripts. El parámetro opcional de `server.py` selecciona otra instalación de X-Plane. El puente usa la API local del simulador en el puerto 8086 y recibe la telemetría rápida de los G5 por UDP local en el puerto 49000 y publica el panel en el 8750 de la red local. Reinicia el puente tras cambiar el ciclo de navegación.

En el C172 G1000 se verificó carga y activación en MPDA, MPMG, MMHO, MMTO, KMMV y KSLE. Vectors selecciona el tramo al FAF identificado en la base. Los procedimientos sin pista identificable quedan disponibles para consulta y ensayo local. En un aeropuerto sin aproximaciones en este ciclo, el panel muestra ese estado. El mapa simplifica la línea de ruta y utiliza la guía nativa del GPS para volar tramos y esperas. La carta y el ciclo instalado pueden corresponder a ediciones diferentes. El intercom entre auriculares físicos y la equivalencia completa con un GFC 500 real siguen pendientes.

## Mapa y transpondedor

En Map, toca la flecha norte para alternar North Up y Track Up. La barra de escala y el anillo representan distancias reales para el zoom elegido. En un iPad vertical, el mapa utiliza la proporción de pantalla de la captura del GTN. La franja anterior → activo → siguiente abre el plan de vuelo. Los cuatro campos blancos se configuran desde **Menu → Change User Fields**. La tecla **OBS/SUSP** acciona la tecla correspondiente de la página normal del PFD de la C172 G1000 y comprueba el cambio en el GPS.

El bloque **XPDR** muestra el código y modo actuales. Toca el código para editar cuatro dígitos (0–7) o seleccionar STBY, ON o ALT. IDENT se habilita cuando corresponde al modo de transmisión. Las escrituras requieren que el panel esté emparejado.

## Monitor de motor del iPad

Debajo del GFC 500 se muestran MAP, RPM y potencia del motor 1 como porcentaje de la potencia máxima configurada en el modelo. Las filas EGT y CHT están en °F, con una columna por cilindro del archivo del avión. El monitor incluye temperatura y presión de aceite, voltaje del bus 1, corriente de batería 1 y OAT en °C.

En **Engine 1 → Limits** se pueden consultar las marcas del archivo ACF del avión cargado, en las unidades del monitor. Al alcanzar un límite rojo, su valor pasa a rojo con doble subrayado. Una lectura amarilla requiere que el modelo tenga habilitado el arco amarillo correspondiente en Plane Maker. Las temperaturas EGT/CHT se comparan por cilindro. Las magnitudes sin límites aplicables se enumeran en el diálogo. Para varios motores, el flujo combinado carece de una marca por motor equivalente.

**USED** lee el totalizador de X-Plane desde su inicialización. **REM** lee la masa actual en los tanques. Los galones estadounidenses y GPH usan 6 lb/gal de avgas. **ENDUR** es el tiempo hasta agotar ese remanente al consumo instantáneo combinado de los motores, sin descontar reserva. Con flujo cero o sin lectura se muestra un guion.

## Dos G5 en el iPhone

Con X-Plane y el servidor en la Mac, abre `http://<IP-de-la-Mac>:8750/g5` en Safari desde la misma Wi-Fi. En vertical, el indicador de actitud queda arriba y el HSI abajo. En horizontal se muestran lado a lado. Ambos leen los instrumentos del piloto del avión cargado en X-Plane. Si se pierde la conexión, las pantallas se apagan y aparece un aviso. Para habilitar las perillas, abre [el emparejamiento G5 en la Mac](http://127.0.0.1:8750/pair-g5) y abre la dirección privada en Safari del iPhone. Gira desde el borde de la perilla o arrastra desde su centro hacia arriba o abajo. Un toque abre el menú o confirma el ajuste. El botón izquierdo controla el brillo y, al mantenerlo cinco segundos, apaga ese instrumento.

En el GTN del iPad, la tecla **CDI** alterna GPS y VLOC (NAV1). El HSI del iPhone sigue la fuente del piloto en X-Plane. Para VOR, sintoniza NAV1 y selecciona **Course** con la perilla del HSI. **Heading** mueve el bug de rumbo. Debajo de los instrumentos, **Controles habilitados** indica que el puente verificó la clave de esa pestaña. Toca **Solo lectura · Habilitar controles** para ver las instrucciones.

Las marcas Vx, Vg y Vy y los arcos de IAS corresponden al modelo cargado. El perfil incluido cubre la C172SP terrestre de Laminar según la tabla *Operational Speeds*, página 50 de su manual. Otros modelos siguen mostrando IAS sin estas referencias.

## Edición de la navegación desde Safari

En **Flight Plan**, toca Origin o Destination para elegir los aeropuertos. **Add Waypoint** inserta un punto antes del destino. Toca una fila en ruta para insertar antes o después, moverla hacia arriba o abajo, eliminarla, activar su tramo o hacer Direct-To. **Along Track** crea un punto a una distancia en NM antes (negativa) o después (positiva) sobre el tramo adyacente. **Load Airway** muestra las aerovías accesibles desde ese punto y sus salidas. Las piernas de procedimientos publicados se cambian seleccionando otro procedimiento, pista o transición.

En **PROC → Departure** o **Arrival**, selecciona aeropuerto, procedimiento, pista y transición, revisa la secuencia y pulsa **Load**. Al cambiar el aeropuerto del procedimiento se reemplazan las selecciones anteriores en ese extremo. En **PROC → Approach**, si el aeropuerto difiere del destino, selecciona **Set Destination to …** antes de cargar la aproximación. Un Direct-To a un aeropuerto intermedio mantiene el destino del plan. Para MPBO, el ciclo 2406 ofrece RNAV 09 (ARMIS o TOROG) y RNAV 27 (ESIPI o SIMIX).

**Nearest** ordena aeropuertos, intersecciones, VOR y NDB por distancia a la posición del simulador, hasta 200 NM. Las distancias están en NM y los rumbos geográficos se identifican con °T. **Terrain** compara la altitud MSL del avión con la mayor elevación en cada celda del escenario base de X-Plane instalado. La vista indica su escala, colores y celdas sin datos. Este modo muestra relieve relativo para simulación. No incluye alertas predictivas TAWS ni una capa de obstáculos.

## Reference loop

1. On the Mac, complete Xcode setup and configure Apple Development signing. Pair the unlocked iPad over USB and enable Developer Mode and UI Automation on the device.
2. In automation/, run `npm ci` and `npx appium --address 127.0.0.1`. With the project dependencies installed locally, Appium discovers its XCUITest driver from package.json.
3. Obtain the hardware UDID from Xcode Devices and Simulators. Run `python3 trainer.py start UDID TEAM_ID` from automation/. The session targets the installed classic GTN Trainer. Signing/provisioning of WebDriverAgent must succeed before control is possible.
4. Inspect the returned PNG and matching XML, then run `python3 trainer.py tap X Y` with fractional coordinates derived from that screenshot. Each tap captures both artifacts. Use `observe` for a fresh frame after a transition. End with `stop`.
5. For each workflow, record trainer version, starting flight plan, database, orientation, selected transition, observed tap sequence, prompts, and final active leg. Re-run observed taps from the same initial state and compare with the web panel. For coupling, independently verify the active leg, CDI source, armed and captured modes in the simulator.

Baseline reference is Garmin GTN 725/750 Pilot’s Guide 190-01007-03 Rev R, section 6.4, figures 6-13 through 6-17. Local PDF in references/. Compare the actual trainer before treating a workflow as matched.

## Checks

With the panel server running, execute `node test_panel.cjs` with playwright-core on NODE_PATH and Chrome installed. This checks both transitions against the local navdata and the distinction between load and activate. Hardware checks require the physical devices.

Con X-Plane abierto y el C172 G1000 seleccionado, `node automation/test_approach_touch.cjs MMTO "ILS 15-Z" Vectors` carga y activa esa aproximación en el GPS del simulador desde el panel táctil de Chrome. Si el plan ya tiene otro destino, el ensayo requiere la opción `--replace-destination`. El comando comprueba el aeropuerto, la transición y el fijo activo. Requiere el mismo entorno de Playwright que la prueba anterior. El [informe de vuelos IFR](references/e2e/2026-11-30/report.md) incluye los resultados por aeropuerto y la telemetría.

### Physical iPad observation, 2026-11-30

Classic GTN Trainer 6.73.1, iPad Air M3, landscape. With an empty flight plan and MPDA preselected, the observed path was Home → PROC → Approach → Approach → RNAV 04 GPS LNAV+V. The transition defaulted to Vectors. Opening Transition displayed Vectors, ENLIX and ESLEK. Selecting ENLIX previewed ENLIX, DA402, DILUT, RW04, 490 FT, ESLEK and Hold. Load Approach appeared disabled in this initial state. Load Approach & Activate went directly to Active Flight Plan, showing ENLIX in magenta as the active IAF with a 3000 FT constraint. The panel now reproduces the observed default transition and empty-plan Load availability. Repeat with an existing en-route plan before implementing a general rule for Load.

Local capture IDs in automation/captures: Home 1796049634090358000, Procedures 1796049638707551000, default vectors 1796049655189168000, ENLIX preview 1796049664751208000, active flight plan 1796049672150736000.

### Screen atlas and map data

Open [the local screen atlas](references/screens/index.html) on the Mac. Each entry includes the full iPad screenshot and Appium XML. The captures stay in automation/captures/. Run `python3 automation/screen_atlas.py` to check the file pairs and rebuild the gallery. With a live trainer session and the same landscape layout, `python3 automation/screen_atlas.py --recapture Direct-To.Hold` replays a path. Match the starting plan and waypoint before comparing results. Coordinates in screens.json use a 760 × 515 normalized frame.

For a coupled moving map, use X-Plane's active navigation cycle for fixes, aids, airways and procedure geometry, and its airport database for runway geometry. The installed default cycle observed was 2406. On this Mac, the Garmin Aviation Database Manager download catalog separately listed Basemap Worldwide 26M1, Terrain Worldwide (9 Arc Second) 20T1, Navigation Data Americas 2612, Obstacle Worldwide 26B6 and SafeTaxi Americas 26S6. These are reference product names and versions. Direct Garmin package import has not been established. Open geographic layers such as Natural Earth coastlines and USGS SRTM elevation can supply independent background and relief for Panama. Approach chart images need their own source and coverage checks.

Sources: [Laminar navdata hierarchy](https://developer.x-plane.com/article/navdata-in-x-plane-11/), [Garmin download manager](https://support.garmin.com/en-GB/aviation/faq/nex9UB8u9u3QHKXD5KXJJ7/), [Natural Earth](https://www.naturalearthdata.com/downloads/10m-physical-vectors/), [USGS SRTM](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm-1).

The physical trainer's System Status page displayed WW-ADB2 navigation cycle 2310 and basemap 22M1. Those versions differ from both the local Garmin download catalog and X-Plane. For a Panama approach plate, start with the [AAC MPDA aerodrome publication](https://www.aeronautica.gob.pa/ais-aip/AIP%20PDF%20COMPLETO/1.%20AIP%20-%20Publicacion%20de%20Informacion%20Aeronautica/3.%20AD/AD%202.3-MPDA.pdf) and applicable amendments. Verify the procedure edition against the simulator exercise.

The atlas covers every Home tile and selected secondary screens on the classic GTN 750. The intercom pages show separate pilot, copilot and passenger volume/squelch controls, and a grouping option. The radio pages show COM/NAV standby entry, transfer and Find by Recent, Nearest, Flight Plan and User. The audio panel separately shows monitored receivers, microphone selection, speaker volume and clearance playback. Captures document the controls and visible state. The live integration above was tested separately from the trainer screen captures.

Verified on the device: a short bezel Home press opens Home, a 2-second hold opens Map, and the bezel Direct-To opens its overlay from the Winds utility. COM and NAV XFER swapped the actual displayed standby/active values, and a second transfer restored them. In manual DALT/TAS/Winds mode, inputs of 5,000 ft, 29.92 inHg, CAS 100 kt, TAT 15 °C, heading and track 090°, and GS 90 kt yielded density altitude 5,971 ft, TAS 109 kt and wind from 090° at 19 kt (19 kt headwind). This test case is saved as Utilities.Wind-Worked-Example.

Las pruebas de edición y rendimiento de navegación se ejecutan con `python3 test_navigation.py` y `node automation/test_navigation_touch.cjs` (mismo NODE_PATH). La prueba táctil intercepta las escrituras para conservar el vuelo activo.

## Cambios del 1 de diciembre de 2026

El mapa dibuja las esperas publicadas (circuito con el rumbo de entrada, el sentido de viraje y el tiempo del CIFP) y la aproximación frustrada en línea discontinua. El tramo activo, incluida la espera, se muestra en magenta. Los alcances siguen la escala del GTN (250 ft a 250 NM) y el anillo marca el alcance elegido. La franja inferior indica Hold o D→ y la barra de estado muestra la fase (ENR, TERM, LNAV…), SUSP/OBS y la fuente del CDI. El radio de viraje de la espera está calibrado con el G1000 de X-Plane (`kt/165` en `practice.js`).

`/cockpit` y `/position` leen la misma telemetría UDP que los G5. El mapa se actualiza cuatro veces por segundo.

En el GFC 500, arrastra la perilla HDG o ALT SEL para girarla (derecha o arriba aumenta). El valor llega al avión mientras giras. Un toque abre el teclado y una pulsación larga sincroniza con el rumbo o la altitud actuales. Arrastra la rueda hacia UP o DN para cambiar la referencia de VS o IAS del modo activo.

En los G5, cada paso de la perilla se envía al avión de inmediato y el campo se cierra solo a los cinco segundos. Un giro rápido avanza de cuatro en cuatro grados. En el HSI, **CTR** centra la aguja (curso hacia la estación en VLOC, o hacia el punto en GPS OBS); una pulsación larga de la perilla hace lo mismo durante el ajuste de curso, y sincroniza el bug de rumbo en la vista normal.

Pendiente: página Hold at Waypoint (esperas definidas por el piloto), tramos de arco y viraje de procedimiento en el mapa, y el monitor de motor sobrepasa 20 px en 1024 × 768.

### Pantalla nativa del GTN (600 × 708)

La pantalla del GTN mantiene sus 600 × 708 píxeles y `fitPanel()` escala la unidad completa, así que se ve igual en cualquier dispositivo. `gtn.css` contiene las posiciones medidas sobre las capturas del trainer, recortadas a esa resolución en `references/trainer600/`. En horizontal, el GFC 500 y el monitor de motor quedan en una columna a la derecha, en el mismo orden. En vertical siguen debajo del GTN.

Para comparar una página con el trainer: `node automation/compare.cjs <carpeta> [Home Map Flight-Plan …]` genera imágenes lado a lado (la nuestra a la izquierda).

Para quitar las pestañas de Safari: abre el enlace de emparejamiento en Safari, pulsa Compartir → Añadir a pantalla de inicio y abre el panel desde ese icono. La clave viaja en la dirección guardada. Lo mismo sirve para `/g5` en el iPhone.

Las teclas Up/Down aparecen cuando la lista no cabe en pantalla. La tipografía es DejaVu Sans Condensed (`fonts/`), la más cercana de licencia libre.

Direct-To tiene las pestañas Waypoint/FPL/NRST APT y las búsquedas y la distancia Along Track usan el teclado del GTN (`keypad()` en `navigation.js`; el `<input>` conserva `inputmode="none"`, así que `fill()` y el teclado físico siguen funcionando). Pendiente para igualar el trainer: Hold at Waypoint (la tecla Hold de Direct-To está desactivada), SAR y Remove, páginas COM/NAV y de selección en formato de la unidad, y colores del mapa base de Garmin.

### Emparejamiento opcional

Desde el 1 de diciembre de 2026 el puente acepta controles de cualquier dispositivo de la red local, sin enlace de emparejamiento. Para volver a exigir la clave (por ejemplo en una red compartida), arranca con `python3 server.py --require-key` y usa `/pair` como antes.

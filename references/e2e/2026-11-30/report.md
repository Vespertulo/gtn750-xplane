# Vuelos de prueba del panel GTN/GFC en X-Plane 12

30 de noviembre de 2026. Cessna 172 SP G1000 de Laminar en X-Plane 12.4.4-r2, GPS del piloto y ciclo 2406 de la instalación. Los casos usan el mismo panel y el mismo lector de procedimientos CIFP. Para cada vuelo se situó el avión en el aire antes del tramo a evaluar. Después del inicio, el modelo de vuelo y el piloto automático de X-Plane movieron el avión. La aceleración temporal estuvo habilitada en segmentos de prueba, con el multiplicador de traslación a 1.

| Aeropuerto | Procedimiento | Observación |
|---|---|---|
| MMTO · Toluca | ILS Z 15 | ITLC, 109,50 MHz. Secuenció ALOMI → RW15. Se registraron 43 muestras con localizador y senda capturados. A 1,16 NM, las desviaciones eran 0,00 y 0,01 puntos. |
| MMTO · Toluca | RNAV 33 y paso por el MAP | Capturó la guía final GPS. Para observar la secuencia se mantuvo altura sobre el umbral. El GPS pasó de RW33 a TO810 con AP/NAV y secuenciación normal. La última lectura de RW33 fue a 0,26 NM. No se observó SUSP ni se pudo verificar el toque para liberar la frustrada en este caso. |
| KJFK · Nueva York | ILS 04R | IJFK, 109,50 MHz. Secuenció EBBEE → RW04R. A 1,10 NM y 395 ft MSL, las desviaciones eran de 0,01 puntos en ambos ejes. |
| MMMZ · Mazatlán | ILS 27-1 | IMZT, 111,70 MHz. Secuenció FI27 → RW27. Hubo 32 muestras con el AP y ambos ejes capturados. A 1,15 NM y 449 ft MSL las desviaciones eran 0,01 y 0,01 puntos. |
| MMGL · Guadalajara | Modos del piloto automático con RNAV Z 29 cargada | HDG llevó el avión a 314°. En IAS mantuvo 85 kt en ascenso y capturó 9.000 ft. Con VS seleccionada en −500 ft/min volvió a capturar 8.500 ft. Se verificó la desconexión de AP al terminar. Este caso ejercitó los modos, sin volar la final. |
| KUAO · Aurora | RNAV 17, transición UBG | Se cargó UBG y se activó Direct-To MOKIY antes de la inversión de curso. El GPS voló el tramo HF con AP/NAV, se alejó 2,07 NM y, al volver, secuenció automáticamente a LUTZZ. Se observaron 43 muestras acopladas en el tramo de espera. |
| KMMV · McMinnville | ILS 22 | IMMV, 110,90 MHz. Localizador y senda capturados. Secuenció LIYEV → RW22. Se terminó a 4,88 NM tras confirmar el descenso acoplado. |
| MMOX · Oaxaca | VOR/DME Y 01 | OAX, 112,00 MHz. El GPS secuenció FF01 → MA01. El piloto automático siguió el VOR en NAV1 manteniendo 7.440 ft. Al finalizar a 1,20 NM, la desviación lateral fue de 0,02 puntos. |
| MMHO · Hermosillo | VOR/DME Y 05 y frustrada | HMO, 112,80 MHz. Secuenció FF05 → MA05 con NAV1. Se pulsó TO/GA a 1,83 NM de MA05 y 1.606 ft. Tras volver a acoplar el AP, el avión ascendió hacia HMO hasta 2.224 ft. |
| MPDA · David | RNAV 04, frustrada y espera publicada | Capturó guía vertical GPS después de DILUT. Se pulsó TO/GA a 1,57 NM de RW04 y 568 ft. El avión voló a ESLEK y completó un circuito de espera a derechas con AP/NAV. En la espera se registraron 2.998–3.003 ft, un alejamiento máximo de 2,32 NM y un regreso a 0,04 NM del fijo. |

En el final de Toluca se contrastaron los campos configurables del mapa con la telemetría. El panel mostró GS de 88 kt, distancia de 6,3 NM, ETE de 4 min 18 s y ETA al destino de 18:48 Z.

## Qué mide la prueba

La captura de ILS exigió señal de la estación esperada, CDI en NAV1, servos conectados y captura lateral y vertical en el avión. Para VOR se exigió captura lateral. Para la espera se registró la trayectoria completa, con las pasadas por el fijo, el rumbo y la altitud. El botón TO/GA desconectó los servos del C172 en David y Hermosillo. Para continuar cada frustrada, se aplicó potencia, se comprobó la fuente de navegación y se volvió a conectar el AP.

Las dos correcciones derivadas de los vuelos quedaron cubiertas por pruebas de interfaz. En Hermosillo, la fila activa ahora sigue al fijo que reporta el GPS cuando el índice del puente llega más tarde. En JFK, el plan identifica un tramo VI sin fijo como rumbo para interceptar.

Las selecciones táctiles se ejecutaron en Chrome con eventos de toque, conectado al simulador en vivo. En esta sesión el iPad aceptó abrir Safari, pero Xcode no consiguió habilitar WebDriverAgent para controlar los toques físicos. En JFK se eligió «Continue with Water Only» tras el aviso de escenario regional faltante. Ese vuelo verifica la radionavegación y el piloto automático en final. La imagen del terreno de Nueva York queda pendiente.

Se guardaron 658 muestras de nueve aeropuertos. Al cargar la situación original desde FlyWithLua, X-Plane se cerró. Se volvió a abrir directamente con la situación guardada y se verificaron en vivo la posición en tierra en MPDA (33 ft), RNAV 04 con transición ENLIX, CDI GPS, servos desconectados, objetivos de vuelo, radios y velocidad de simulación normal.

Los vuelos comenzaron en el aire y terminaron al cumplirse la condición de cada prueba. El alcance incluye aproximaciones y frustradas simuladas con este avión y este ciclo. Quedan fuera la toma de contacto, la vigencia de cartas y la equivalencia con hardware Garmin certificado.

[Telemetría de vuelo](telemetry.csv) · [Trayectoria y perfil de la espera de ESLEK](mpda-eslek.png) · [Mapa y campos configurables sobre Toluca](mmto-map.png)

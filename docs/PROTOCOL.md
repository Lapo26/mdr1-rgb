# Protocolo de luz de la HIKSEMI MDR1

Cómo controla la luz el software oficial (HIKSEMI RGB Software 1.0.0.4) y cómo lo reproduce MDR1 RGB.
Se obtuvo observando al programa oficial con un depurador (`tools/research/`), sin modificarlo.

## Hardware

- Caja USB 3.x, `VID_2BDF&PID_0900`, se presenta como disco UAS (`HIKSEMI MDR1`). No expone ningún dispositivo HID.
- Puente USB–NVMe JMicron. El controlador de luz es un chip **ENE** conectado por I²C al puente, en la dirección **0x67**.
- 7 posiciones de color. En la unidad probada, **la primera no enciende** (tampoco con el programa oficial),
  por eso la app solo usa y muestra las otras 6.

## Transporte

El programa oficial abre el disco (`\\?\scsi#disk&ven_hiksemi&prod_mdr1#…`) y envía comandos SCSI propios del
fabricante con `IOCTL_SCSI_PASS_THROUGH_DIRECT` (CDB de 16 bytes):

| CDB[0] | Uso | Campos |
|---|---|---|
| `E2` | lectura de registros del puente | `[4]` subcomando, `[8..11]` dirección (LE), `[12]` largo |
| `E3` | escritura | `[4]` subcomando, `[5..6]` registro del puente, `[8]` dirección I²C, `[12]` largo |

Subcomandos de escritura observados:

| Subcomando | Datos | Significado |
|---|---|---|
| `41` + `09 04` / `0a 04` | `0d` | configuración del I²C del puente (preámbulo) |
| `3F`, dir. `67` | `0d` | preámbulo |
| `3D`, dir. `67` | mensaje ENE | escritura I²C al controlador de luz |

Antes de escribir, el programa oficial siempre hace estas lecturas de estado (`E2`): `A6`/1 byte, `B5`/0x74,
`A2 @0xB35000C8`/4, `A2 @0xB350005C`/4, `92 @0xB35000C4`/4, `92 @0xAC004000`/0x60.
**Si se omiten después de que la caja estuvo inactiva, la caja rechaza las escrituras** y el comando queda
colgado hasta el tiempo límite (Windows llega a reiniciar el dispositivo). La app las repite tras 60 s sin
actividad y usa un tiempo límite de 3 s.

## Mensajes ENE (dentro de `E3 3D`)

| Bytes | Significado |
|---|---|
| `00 hi lo` | seleccionar el registro `0xhilo` |
| `01 v` | escribir un byte en el registro seleccionado |
| `03 n b1..bn` | escribir `n` bytes (máx. 8) desde el registro seleccionado |

Registros usados:

| Registro | Contenido |
|---|---|
| `0x8160`–`0x8174` | colores para los efectos de la caja: 7 × (R, **B**, G) |
| `0x8100`–`0x8114` | colores en modo directo: 7 × (R, B, G), se muestran al instante |
| `0x8020` | `[directo, modo, velocidad, dirección]`; modo 1 = estático, 2 = respiración; velocidad 0 (rápida)…4 |
| `0x802F` | aplicar (escribir `1`) |
| `0x80A0` | guardar (escribir `0xAA`): el efecto de la caja que está corriendo queda en su memoria y se mantiene al desconectarla. El programa oficial no lo usa; `0x802F = 0xAA` no guarda |
| `0x80F2` | el programa oficial escribe un valor variable cada ~1,5 s; no es necesario para la luz |

Ejemplo capturado (efecto 7 con 7 colores distintos):

```
00 81 60   03 08 82 02 00 ff 00 ff 00 00
00 81 68   03 08 ff 00 ff ff 00 ff 00 ff
00 81 70   03 05 ff 00 ff ff ff
00 80 20   03 04 00 07 02 00
00 80 2f   01 01
```

`tests/test_protocol.py` verifica que la app genera exactamente estos bytes.

## Efectos propios de la caja (modo en `0x8021`)

Probados en la caja y filmados a la velocidad 2 (`tools/dev/mode_walk.py` y `tools/dev/mode_film.py`):

| Modo | Lo que se ve | Color |
|---|---|---|
| 0 | apagado | — |
| 1 | fijo | el enviado |
| 2 | respiración (~4 s) | el enviado |
| 3 | destello lento (~1 s prendido, ~1,3 s apagado) | el enviado |
| 4 | toda la barra pasa por todos los colores (~12 s por vuelta), leve degradé | propio |
| 5 | degradé de un tercio del arcoíris que va cambiando (~5 s por vuelta) | propio |
| 6 | respiración que cambia un poco de color en cada ciclo | propio |
| 7 | una luz cruza la barra, la deja prendida y se desvanece (~2,6 s) | el enviado |
| 8 | como el 7, cambiando de color en cada ciclo | propio |
| 9 | barra prendida con un brillo que la recorre (~1,5 s por vuelta) | el enviado |
| 10 | como el 9, cambiando de color de a poco | propio |
| 11 | cambio de color muy lento (~30 s por vuelta), leve degradé | propio |
| 12 | degradé de dos colores que cambia cada ~2,3 s | propio |
| 13 | un color fijo (en 6 s no cambió; probablemente cambia al azar cada tanto) | propio |
| 14 | brillo que fluctúa como un vúmetro | el enviado |
| 15, 17 | fijo | el enviado |
| 16 | degradé de arcoíris fijo | propio |
| 18 | colores claros que cambian cada ~1,5 s | propio |
| 19 | barra prendida con brillos que saltan de LED en LED | el enviado |
| 20 | pasa rápido por todos los colores, en tonos claros (~3,3 s por vuelta) | propio |
| 21 | un color fijo que cambia cada ~4 s | propio |
| 22 | ondas de brillo de los costados al centro (~1 s) | el enviado |
| 23 | arcoíris que corre rápido, con pulsos de brillo | propio |
| 24–31 | nada visible en el video (dos LEDs fijos naranja y azul a simple vista): probablemente no existen | — |

Velocidad en `0x8022`: 0 (rápida) … 4 (lenta). Los modos que usan el color enviado lo toman como un solo color: con
un color distinto por LED (y la primera posición, la del LED que no enciende, en negro) los modos 7 y 9 no muestran
nada, por eso la app copia el primer color también en esa posición.

## Memoria de la caja

Sin guardar, al quedarse sin energía la caja vuelve a su efecto de fábrica (un ciclo de colores). Solo se pueden
guardar los efectos que ejecuta la propia caja (estático, respiración, ...); las animaciones las genera la app cuadro
por cuadro. La app guarda la luz «sin app» (ver Ajustes generales) solo cuando cambia, porque es memoria no volátil.

## Rendimiento medido

Cada comando tarda ~1–2 ms; un cuadro completo en modo directo (6 comandos) permite ~69 cuadros/s.
La app anima a 30 cuadros/s y solo envía un cuadro cuando cambia.

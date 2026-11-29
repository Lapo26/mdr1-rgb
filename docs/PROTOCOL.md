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

Probados uno por uno en la caja (`tools/dev/mode_walk.py`):

| Modo | Efecto |
|---|---|
| 0 | apagado |
| 1 | estático |
| 2 | respiración |
| 3 | destello |
| 4 | ciclo de colores (todos juntos) |
| 5 | arcoíris en movimiento |
| 6 | ciclo de colores con respiración |
| 7 | barrido con estela (un solo color) |
| 8 | estela de colores |
| 9 | persecución (un solo color) |
| 10 | persecución de colores |
| 11 | onda de colores |
| 12 | arcoíris pulsante |
| 13 | parpadeo al azar |
| 14 | no mostró nada útil |
| 15–17 | fijo (como estático) |
| 18 | todos los LEDs cambian de color lentamente, a la vez |
| 19 | carrusel: los LEDs se prenden y apagan en ronda (un solo color) |
| 20 | otro arcoíris en movimiento |
| 21 | color sólido que va cambiando |
| 22 | el color avanza de los costados al centro (un solo color) |
| 23 | un LED prendido y cambios de color en los demás |
| 24–31 | dos LEDs fijos, naranja y azul: probablemente números que la caja no tiene |

Del 15 en adelante no aparecen en ninguna documentación; se encontraron probando (`mode_walk.py --hidden`).

Usan los colores enviados los modos 1, 2, 3, 7 y 9; el resto usa colores propios. Los modos 7 y 9 usan un solo
color: con un color distinto por LED (y la primera posición, la del LED que no enciende, en negro) no muestran nada,
por eso la app copia el primer color también en esa posición.

Velocidad en `0x8022`: 0 (rápida) … 4 (lenta).

## Memoria de la caja

Sin guardar, al quedarse sin energía la caja vuelve a su efecto de fábrica (un ciclo de colores). Solo se pueden
guardar los efectos que ejecuta la propia caja (estático, respiración, ...); las animaciones las genera la app cuadro
por cuadro. La app guarda la luz «sin app» (ver Ajustes generales) solo cuando cambia, porque es memoria no volátil.

## Rendimiento medido

Cada comando tarda ~1–2 ms; un cuadro completo en modo directo (6 comandos) permite ~69 cuadros/s.
La app anima a 30 cuadros/s y solo envía un cuadro cuando cambia.

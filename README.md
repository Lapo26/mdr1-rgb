# MDR1 RGB

Reemplazo libre del software de luces de la caja SSD **HIKSEMI MDR1** para Windows. Moderno, liviano y con
efectos que el programa original no tiene, como luz según lectura/escritura del disco, nivel de llenado,
velocímetro o reacción a la música.

> Proyecto independiente, sin relación con HIKSEMI. Usalo bajo tu propia responsabilidad.

## Efectos

| Básicos | De la caja | Animados | Reactivos |
|---|---|---|---|
| Apagado | Destello | Arcoíris | Lectura / Escritura (y nivel de llenado en reposo) |
| Estático (un color o uno por LED) | Ciclo de colores | KITT | Velocímetro |
| Respiración | Arcoíris de la caja | Fuego | Música (sonido de la PC) |
| | Ciclo que respira | Estrellas | Canister de gritos (medidor de decibeles del micrófono, disco o automático) |
| | Barrido con estela | Patrullero | |
| | Estela de colores | | |
| | Persecución | | |
| | Persecución de colores | | |
| | Onda de colores | | |
| | Arcoíris pulsante | | |
| | Parpadeo al azar | | |
| | Carrusel | | |
| | Desde los costados | | |
| | Arcoíris alternativo | | |
| | Cambios de color | | |

Los básicos y los «de la caja» los ejecuta la propia caja: siguen funcionando sin la app y se guardan en ella.

Al cerrar la app, la caja sigue con algo parecido al efecto (KITT, Arcoíris y Patrullero tienen su versión de la caja;
el resto queda como imagen fija, y en Lectura / Escritura muestra el nivel de llenado) y lo guarda en su memoria, así
lo recuerda aunque la desconectes.

Además: alerta de disco lleno con porcentaje configurable, tema oscuro/claro, icono en la bandeja del sistema,
inicio con Windows y una sola instancia.

## Instalación

Requiere Windows 10/11 de 64 bits. Descargá `MDR1RGB-Setup-<versión>.exe` desde
[Releases](https://github.com/Lapo26/mdr1-rgb/releases) y ejecutalo. Como el instalador no está firmado, Windows
SmartScreen puede avisar: «Más información» → «Ejecutar de todas formas».

La app pide permisos de administrador porque Windows los exige para enviar comandos a un disco. Queda en la
bandeja del sistema y arranca con Windows (se puede desactivar). Si el programa de HIKSEMI está abierto, la app
lo cierra para que no se peleen por la luz (también se puede desactivar).

Para desinstalar: Configuración → Aplicaciones → MDR1 RGB.

### Desde el código

Con Python 3.10+:

```powershell
pythonw run.pyw
```

## Cómo funciona

La caja tiene un puente USB JMicron y un controlador de luz ENE. La app le envía los mismos comandos SCSI que el
programa oficial (ver [docs/PROTOCOL.md](docs/PROTOCOL.md)). Por seguridad:

- solo envía las formas de comando observadas en el programa oficial, y solo a un disco identificado como HIKSEMI MDR1;
- usa tiempos límite cortos y, si la caja no responde, espera antes de reintentar;
- valida el archivo de configuración (colores, rangos y tipos) antes de usarlo;
- llama a las herramientas de Windows por ruta absoluta;
- abre el micrófono solo mientras el efecto que lo usa está activo, y no graba nada.

## Estructura

```
mdr1rgb/
  app.py            arranque: instancia única, permisos, motor + ventana
  engine.py         ejecuta el efecto activo y alimenta sus entradas
  config.py         configuración con validación
  system.py         integración con Windows (inicio, bandeja, instancia única)
  audio.py          nivel del sonido de la PC y del micrófono
  device/           protocolo de la caja (mdr1.py) y consultas del disco (disk.py)
  effects/          un archivo por efecto + base.py
  ui/               tema, dibujo suavizado, controles, bandeja y ventana
tests/              pruebas (python -m unittest discover -s tests -t .)
installer/          build.ps1 (PyInstaller + Inno Setup) y el script del instalador
docs/releases/      notas de cada versión (las usa el action de GitHub al publicar)
tools/dev/          utilidades de desarrollo (demo sin hardware, colores por consola)
tools/research/     cómo se descifró el protocolo
```

### Agregar un efecto

1. Crear `mdr1rgb/effects/mi_efecto.py` con una clase que herede de `AnimatedEffect` (la app envía cuadros) o
   `HardwareEffect` (lo ejecuta la caja), con `params` (valores por defecto) y `controls` (panel de ajustes).
2. Agregar el nombre del módulo a `EFFECT_MODULES` en `mdr1rgb/effects/__init__.py`.

La ventana, la validación de la configuración y el motor lo toman automáticamente.

## Desarrollo

```powershell
python -m unittest discover -s tests -t .
python tools/dev/ui_demo.py --theme dark --effect kitt    # ventana con caja simulada
```

Para armar el instalador (necesita `pip install pyinstaller` e [Inno Setup 6](https://jrsoftware.org/isinfo.php)):

```powershell
powershell -ExecutionPolicy Bypass -File installeruild.ps1   # deja build\installer\MDR1RGB-Setup-<versión>.exe
```

### Publicar una versión

El action de GitHub (`.github/workflows/build.yml`) corre las pruebas y arma el instalador en cada push. Para
publicar: subir `VERSION` en `mdr1rgb/__init__.py`, escribir `docs/releases/vX.Y.Z.md` y empujar la etiqueta:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

El action crea la release con esas notas, el instalador y su `SHA256SUMS.txt`.

## Licencia

MIT. Ver [LICENSE](LICENSE).

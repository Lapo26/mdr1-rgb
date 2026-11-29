# MDR1 RGB

Reemplazo libre del software de luces de la caja SSD **HIKSEMI MDR1** para Windows. Moderno, liviano y con
efectos que el programa original no tiene, como luz según lectura/escritura del disco, nivel de llenado,
velocímetro o reacción a la música.

> Proyecto independiente, sin relación con HIKSEMI. Usalo bajo tu propia responsabilidad.

## Efectos

| Básicos | Animados | Reactivos |
|---|---|---|
| Apagado | Arcoíris | Lectura / Escritura (y nivel de llenado en reposo) |
| Estático (un color o uno por LED) | KITT | Velocímetro |
| Respiración | Fuego | Música (sonido de la PC) |
| | Estrellas | Canister de gritos (automático, disco o micrófono) |
| | Patrullero | |

Además: alerta de disco lleno con porcentaje configurable, tema oscuro/claro, icono en la bandeja del sistema,
inicio con Windows y una sola instancia.

## Uso

Requiere Windows 10/11 y Python 3.10+ (o el instalador, cuando esté disponible).

```powershell
pythonw run.pyw
```

Pide permisos de administrador: Windows los exige para enviar comandos a un disco. Si estás usando el programa
de HIKSEMI, la app lo cierra para que no se peleen por la luz (se puede desactivar).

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

## Licencia

MIT. Ver [LICENSE](LICENSE).

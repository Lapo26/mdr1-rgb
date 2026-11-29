"""Entry point: single instance, admin rights, then engine + window."""
import argparse
import ctypes
import logging
import sys
import threading

from . import APP_NAME, config, system

log = logging.getLogger("mdr1rgb")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="mdr1rgb", description=APP_NAME)
    parser.add_argument("--hidden", action="store_true", help="iniciar en la bandeja, sin mostrar la ventana")
    args = parser.parse_args(argv)

    if system.another_instance_running():
        system.ask_running_instance_to_show()
        return 0
    if not system.is_admin():
        if not system.relaunch_as_admin(sys.argv[1:] if argv is None else argv):
            system.message_box("%s necesita permisos de administrador para controlar la luz de la caja." % APP_NAME,
                               APP_NAME)
        return 0
    if not system.claim_single_instance():  # lost a race against another copy starting at the same moment
        system.ask_running_instance_to_show()
        return 0

    config.setup_logging()
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # crisp text on scaled displays
    except (AttributeError, OSError):
        pass
    settings = config.load()
    lock = threading.Lock()
    if settings["kill_hiksemi"]:
        system.close_official_app()
    if settings["autostart"]:
        system.set_autostart(True)  # also refreshes the path if the app was moved

    from .engine import Engine
    from .ui.window import MainWindow
    engine = Engine(settings, lock)
    engine.start()
    try:
        MainWindow(engine, settings, lock).run(hidden=args.hidden)
    except Exception:
        log.exception("la ventana falló")
        raise
    return 0

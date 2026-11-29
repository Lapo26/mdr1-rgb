"""Windows integration: single instance, admin rights, start with Windows, the official app.

System tools are always called by absolute path (the process runs elevated, so resolving them through
PATH or the current directory could run something else).
"""
import ctypes
import logging
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from xml.sax.saxutils import escape

log = logging.getLogger("mdr1rgb")

TASK_NAME = "MDR1 RGB"
MUTEX_NAME = "Local\\MDR1RGB_SingleInstance"
PORT = 47613                       # 127.0.0.1 only: a second launch asks the running copy to show itself
SHOW_MESSAGE = b"show"
SYSTEM32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
TASKKILL = os.path.join(SYSTEM32, "taskkill.exe")
SCHTASKS = os.path.join(SYSTEM32, "schtasks.exe")
NO_WINDOW = 0x08000000             # CREATE_NO_WINDOW
FROZEN = getattr(sys, "frozen", False)
OFFICIAL_PROCESSES = ("Gaming.exe", "hid.exe")  # HIKSEMI RGB Software

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.OpenMutexW.restype = wintypes.HANDLE
_k32.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
_k32.CreateMutexW.restype = wintypes.HANDLE
_k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
ERROR_ALREADY_EXISTS, ERROR_ACCESS_DENIED = 183, 5
SYNCHRONIZE = 0x00100000
_mutex = None


# --------------------------------------------------------------------------- single instance

def another_instance_running():
    """True if a copy already holds the single-instance mutex (checked without creating it)."""
    h = _k32.OpenMutexW(SYNCHRONIZE, False, MUTEX_NAME)
    if h:
        _k32.CloseHandle(h)
        return True
    return ctypes.get_last_error() == ERROR_ACCESS_DENIED  # exists, owned by an elevated copy


def claim_single_instance():
    """Create the mutex; False if another copy got there first. Held for the life of the process."""
    global _mutex
    _mutex = _k32.CreateMutexW(None, False, MUTEX_NAME)
    return bool(_mutex) and ctypes.get_last_error() != ERROR_ALREADY_EXISTS


def ask_running_instance_to_show(attempts=10):
    for _ in range(attempts):  # the other copy may still be starting up
        try:
            with socket.create_connection(("127.0.0.1", PORT), timeout=0.5) as c:
                c.sendall(SHOW_MESSAGE)
            return True
        except OSError:
            time.sleep(0.3)
    return False


def start_show_listener(on_show):
    """Accepts only the 'show' message from local processes and calls on_show() (from a thread)."""
    def serve():
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            srv.bind(("127.0.0.1", PORT))
        except OSError:
            log.warning("puerto %d ocupado: abrir de nuevo la app no mostrará la ventana", PORT)
            return
        srv.listen(2)
        while True:
            conn, _ = srv.accept()
            with conn:
                conn.settimeout(1)
                try:
                    if conn.recv(len(SHOW_MESSAGE)) == SHOW_MESSAGE:
                        on_show()
                except OSError:
                    pass

    threading.Thread(target=serve, name="show-listener", daemon=True).start()


# --------------------------------------------------------------------------- admin rights

def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def launch_command():
    """(program, arguments) that start this app: used to relaunch elevated and by the logon task."""
    if FROZEN:
        return sys.executable, ""
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        exe = exe[:-len("python.exe")] + "pythonw.exe"
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return exe, '"%s"' % os.path.join(root, "run.pyw")


def relaunch_as_admin(extra_args):
    exe, args = launch_command()
    args = " ".join([args] + ['"%s"' % a.replace('"', "") for a in extra_args]).strip()
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, args, None, 1) > 32


def message_box(text, title):
    ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)


# --------------------------------------------------------------------------- official software

def close_official_app():
    for name in OFFICIAL_PROCESSES:
        subprocess.run([TASKKILL, "/IM", name, "/F"], capture_output=True, creationflags=NO_WINDOW)


# --------------------------------------------------------------------------- start with Windows

TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Controla la luz de la caja HIKSEMI MDR1</Description></RegistrationInfo>
  <Triggers><LogonTrigger><Enabled>true</Enabled><UserId>{user}</UserId><Delay>PT5S</Delay></LogonTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>{user}</UserId><LogonType>InteractiveToken</LogonType>
    <RunLevel>HighestAvailable</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author"><Exec><Command>{exe}</Command><Arguments>{args}</Arguments></Exec></Actions>
</Task>
"""


def set_autostart(enabled):
    """Logon task with highest privileges: starts the app in the tray without a UAC prompt."""
    if not enabled:
        subprocess.run([SCHTASKS, "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, creationflags=NO_WINDOW)
        return True
    exe, args = launch_command()
    user = "%s\\%s" % (os.environ.get("USERDOMAIN", ""), os.environ.get("USERNAME", ""))
    xml = TASK_XML.format(user=escape(user), exe=escape(exe), args=escape((args + " --hidden").strip()))
    fd, path = tempfile.mkstemp(suffix=".xml")
    try:
        with os.fdopen(fd, "w", encoding="utf-16") as f:
            f.write(xml)
        r = subprocess.run([SCHTASKS, "/Create", "/TN", TASK_NAME, "/XML", path, "/F"], capture_output=True,
                           creationflags=NO_WINDOW)
        if r.returncode != 0:
            log.warning("no se pudo crear la tarea de inicio: %s", r.stderr.decode("mbcs", "replace").strip())
        return r.returncode == 0
    finally:
        os.remove(path)

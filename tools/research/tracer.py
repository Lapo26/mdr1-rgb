# gdb Python tracer: logs device opens and the bytes sent to devices by a 32-bit process.
# Usage (from gdb): set TRACE_LOG env var, then `source tracer.py` once the process is at its entry point.
import gdb, os, time

LOG = open(os.environ.get("TRACE_LOG", "trace.log"), "a", buffering=1, encoding="utf-8")


def log(s):
    LOG.write("%.3f %s\n" % (time.time(), s))


def inf():
    return gdb.selected_inferior()


def u32(a):
    return int.from_bytes(bytes(inf().read_memory(a, 4)), "little")


def esp():
    return int(gdb.parse_and_eval("$esp")) & 0xFFFFFFFF


def arg(i):
    return u32(esp() + 4 * (i + 1))


def wstr(p, n=260):
    if not p:
        return ""
    try:
        return bytes(inf().read_memory(p, n * 2)).decode("utf-16le", "replace").split("\x00")[0]
    except gdb.MemoryError:
        return "<?>"


def astr(p, n=260):
    if not p:
        return ""
    try:
        return bytes(inf().read_memory(p, n)).decode("latin-1").split("\x00")[0]
    except gdb.MemoryError:
        return "<?>"


def hexd(p, n, cap=512):
    if not p or n <= 0:
        return ""
    m = min(n, cap)
    try:
        return bytes(inf().read_memory(p, m)).hex(" ") + (" ..." if n > m else "")
    except gdb.MemoryError:
        return "<?>"


class RetBP(gdb.Breakpoint):
    """Temporary breakpoint at a return address: logs the returned handle/value."""

    def __init__(self, addr, label, after=None):
        super().__init__("*0x%x" % addr, internal=True, temporary=True)
        self.label, self.after = label, after

    def stop(self):
        if self.after:
            try:
                self.after()
            except Exception as e:
                log("   -> %s <log error %r>" % (self.label, e))
        else:
            log("   -> %s returned 0x%x" % (self.label, int(gdb.parse_and_eval("$eax")) & 0xFFFFFFFF))
        return False


_last = {}


import re


def entry_addresses(name):
    """Exact entry address of every loaded function called `name` (gdb's `break name`
    skips the prologue, which would shift the stack and garble the arguments)."""
    out = gdb.execute("info address %s" % name, to_string=True)  # raises if not loaded
    probe = gdb.Breakpoint(name, internal=True)
    try:
        info = gdb.execute("maint info breakpoints %d" % probe.number, to_string=True)
    finally:
        probe.delete()
    addrs = set()
    for a, off in re.findall(r"(0x[0-9a-f]+)\s+<(?:[\w.-]+!)?%s(?:\+(\d+))?>" % re.escape(name), info):
        addrs.add(int(a, 16) - int(off or 0))
    if not addrs:
        m = re.search(r"(0x[0-9a-f]+)", out)
        addrs.add(int(m.group(1), 16))
    return sorted(addrs)


class Hook(gdb.Breakpoint):
    def __init__(self, name, fmt, addr):
        super().__init__("*0x%x" % addr, internal=True)
        self.name, self.fmt = name, fmt
        self.silent = True

    def stop(self):
        # kernel32 stubs jmp into kernelbase with the same stack: skip the duplicate hit.
        key = (gdb.selected_thread().num, esp())
        if _last.get(self.name) == key:
            return False
        _last[self.name] = key
        try:
            self.fmt(self)
        except Exception as e:  # never stop the target because of a logging error
            log("%s <log error %r>" % (self.name, e))
        return False


def f_createw(bp):
    path = wstr(arg(0))
    log("CreateFileW %r access=0x%x share=0x%x disp=%d" % (path, arg(1), arg(2), arg(4)))
    RetBP(u32(esp()), "CreateFileW " + path)


def f_createa(bp):
    path = astr(arg(0))
    log("CreateFileA %r access=0x%x" % (path, arg(1)))
    RetBP(u32(esp()), "CreateFileA " + path)


def f_ioctl(bp):
    h, code, ib, isz, ob, osz = (arg(i) for i in range(6))
    if code in (0x4D004, 0x4D014) and isz >= 44:
        f_sptd(h, code, ib, isz, ob)
        return
    log("DeviceIoControl h=0x%x code=0x%x in=%d out=%d IN: %s" % (h, code, isz, osz, hexd(ib, isz)))


def f_sptd(h, code, ib, isz, ob):
    """Decode a 32-bit SCSI_PASS_THROUGH(_DIRECT) request and dump its data both ways."""
    raw = bytes(inf().read_memory(ib, 44))
    cdblen, data_in = raw[6], raw[8]
    n = int.from_bytes(raw[12:16], "little")
    ptr = int.from_bytes(raw[20:24], "little")
    buf = ptr if code == 0x4D014 else ib + ptr  # DIRECT: pointer; plain: offset in the struct
    obuf = ptr if code == 0x4D014 else ob + ptr
    cdb = raw[28:28 + cdblen].hex(" ")
    kind = "IN " if data_in == 1 else ("OUT" if data_in == 0 else "---")
    if data_in == 1:
        log("SCSI h=0x%x %s len=%d CDB[%s]" % (h, kind, n, cdb))
        RetBP(u32(esp()), "SCSI", after=lambda: log("   <- data: %s" % hexd(obuf, n)))
    else:
        log("SCSI h=0x%x %s len=%d CDB[%s] DATA: %s" % (h, kind, n, cdb, hexd(buf, n)))


def f_write(bp):
    h, b, n = arg(0), arg(1), arg(2)
    log("WriteFile h=0x%x n=%d DATA: %s" % (h, n, hexd(b, n)))


def f_read(bp):
    log("ReadFile h=0x%x n=%d" % (arg(0), arg(2)))


def f_hid(name):
    def f(bp):
        log("%s h=0x%x n=%d DATA: %s" % (name, arg(0), arg(2), hexd(arg(1), arg(2))))
    return f


def f_loadlib(bp):
    log("LoadLibrary %r" % (astr(arg(0)) if bp.name.endswith("A") else wstr(arg(0))))


HOOKS = {
    "CreateFileW": f_createw,
    "CreateFileA": f_createa,
    "DeviceIoControl": f_ioctl,
    "WriteFile": f_write,
    "ReadFile": f_read,
    "HidD_SetOutputReport": f_hid("HidD_SetOutputReport"),
    "HidD_SetFeature": f_hid("HidD_SetFeature"),
    "HidD_GetFeature": f_hid("HidD_GetFeature"),
    "LoadLibraryA": f_loadlib,
    "LoadLibraryW": f_loadlib,
}

for name, fn in HOOKS.items():
    try:
        addrs = entry_addresses(name)
        for a in addrs:
            Hook(name, fn, a)
        log("hooked %s at %s" % (name, ", ".join("0x%x" % a for a in addrs)))
    except Exception as e:
        log("could not hook %s: %r" % (name, e))

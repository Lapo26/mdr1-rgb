"""HIKSEMI MDR1 light control (see docs/PROTOCOL.md for how this was worked out).

The box's JMicron USB bridge accepts vendor SCSI commands (CDB E2 = read, E3 = write). An E3 with
sub-command 0x3D carries an I2C write to the ENE LED controller at address 0x67, which speaks the
usual ENE register protocol:
    [00, hi, lo]        select register 0xHILO
    [01, value]         write one byte to the selected register
    [03, n, b1..bn]     write n (<= 8) bytes starting at the selected register

Safety: only the exact command shapes observed from the official software are ever sent, and only
to a disk whose vendor/product identify it as a HIKSEMI MDR1.
"""
import ctypes

from . import win32

LED_COUNT = 7                 # color slots in the controller
WORKING_SLOTS = range(1, 7)   # the first LED of this box is dead (also with the official app)
ENE_ADDR = 0x67
VENDOR, PRODUCT = "HIKSEMI", "MDR1"

MODE_STATIC, MODE_BREATHING = 1, 2
# The box's own effects confirmed on the device (0 off; 7, 9 and 14 showed nothing useful). See docs/PROTOCOL.md.
KNOWN_MODES = {1, 2, 3, 4, 5, 6, 8, 10, 11, 12, 13}
REG_DIRECT = 0x8020           # [direct flag, mode, speed, direction]
REG_APPLY = 0x802F
REG_SAVE, SAVE_VALUE = 0x80A0, 0xAA   # store the current hardware effect: it survives unplugging the box
REG_COLORS_DIRECT = 0x8100    # 7 x (R, B, G) shown immediately in direct mode
REG_COLORS_EFFECT = 0x8160    # 7 x (R, B, G) used by the controller's own effects

IOCTL_SCSI_PASS_THROUGH_DIRECT = 0x4D014
IOCTL_STORAGE_QUERY_PROPERTY = 0x2D1400
SCSI_IOCTL_DATA_OUT, SCSI_IOCTL_DATA_IN = 0, 1
TIMEOUT_S = 3  # short on purpose: a stuck command blocks the whole disk until it times out

# Bridge status reads the official app always performs before writing (sub-command, address, length).
CHECK_READS = [(0xA6, 0, 1), (0xB5, 0, 0x74), (0xA2, 0xB35000C8, 4), (0xA2, 0xB350005C, 4),
               (0x92, 0xB35000C4, 4), (0x92, 0xAC004000, 0x60)]


class NotFound(Exception):
    pass


# --------------------------------------------------------------------------- pure command builders

def cdb_write(sub, b5=0, b6=0, addr=0, length=0):
    cdb = [0] * 16
    cdb[0], cdb[4], cdb[5], cdb[6], cdb[8], cdb[12] = 0xE3, sub, b5, b6, addr, length
    return bytes(cdb)


def cdb_read(sub, addr32, length):
    cdb = [0] * 16
    cdb[0], cdb[4], cdb[12] = 0xE2, sub, length
    cdb[8:12] = list(addr32.to_bytes(4, "little"))
    return bytes(cdb)


def preamble_commands():
    """I2C setup the official app sends before every group of ENE writes."""
    return [(cdb_write(0x41, 0x09, 0x04, 0x00, 1), b"\x0d"),
            (cdb_write(0x41, 0x0A, 0x04, 0x00, 1), b"\x0d"),
            (cdb_write(0x3F, addr=ENE_ADDR, length=1), b"\x0d")]


def ene_command(payload):
    payload = bytes(payload)
    return cdb_write(0x3D, addr=ENE_ADDR, length=len(payload)), payload


def ene_block_commands(reg, data):
    cmds = []
    for i in range(0, len(data), 8):
        chunk = bytes(data[i:i + 8])
        r = reg + i
        cmds.append(ene_command([0x00, r >> 8, r & 0xFF]))
        cmds.append(ene_command([0x03, len(chunk)] + list(chunk)))
    return cmds


def apply_commands():
    return [ene_command([0x00, REG_APPLY >> 8, REG_APPLY & 0xFF]), ene_command([0x01, 0x01])]


def save_commands():
    return [ene_command([0x00, REG_SAVE >> 8, REG_SAVE & 0xFF]), ene_command([0x01, SAVE_VALUE])]


def rbg_bytes(colors):
    """7 slots of (r, g, b) -> controller byte order R, B, G (missing slots are off)."""
    colors = (list(colors) + [(0, 0, 0)] * LED_COUNT)[:LED_COUNT]
    out = []
    for r, g, b in colors:
        out += [int(r) & 0xFF, int(b) & 0xFF, int(g) & 0xFF]
    return out


def clamp_speed(speed):
    return max(0, min(4, int(speed)))


# --------------------------------------------------------------------------- transport

class _SPTD(ctypes.Structure):
    _fields_ = [("Length", ctypes.c_ushort), ("ScsiStatus", ctypes.c_ubyte),
                ("PathId", ctypes.c_ubyte), ("TargetId", ctypes.c_ubyte), ("Lun", ctypes.c_ubyte),
                ("CdbLength", ctypes.c_ubyte), ("SenseInfoLength", ctypes.c_ubyte),
                ("DataIn", ctypes.c_ubyte), ("DataTransferLength", ctypes.c_ulong),
                ("TimeOutValue", ctypes.c_ulong), ("DataBuffer", ctypes.c_void_p),
                ("SenseInfoOffset", ctypes.c_ulong), ("Cdb", ctypes.c_ubyte * 16)]


class _SPTDWithSense(ctypes.Structure):
    _fields_ = [("sptd", _SPTD), ("pad", ctypes.c_ulong), ("sense", ctypes.c_ubyte * 32)]


def _device_identity(handle):
    """(vendor, product) from IOCTL_STORAGE_QUERY_PROPERTY / StorageDeviceProperty."""
    query = (ctypes.c_ubyte * 12)()
    out = (ctypes.c_ubyte * 1024)()
    win32.ioctl(handle, IOCTL_STORAGE_QUERY_PROPERTY, query, 12, out, 1024)
    raw = bytes(out)

    def field(pos):
        off = int.from_bytes(raw[pos:pos + 4], "little")
        if not off or off >= len(raw):
            return ""
        end = raw.find(b"\0", off)
        return raw[off:end if end > 0 else len(raw)].decode("latin-1").strip()

    return field(12), field(16)


def find_mdr1(max_disks=16):
    """\\\\.\\PhysicalDriveN of the HIKSEMI MDR1 (vendor and product must both match)."""
    for n in range(max_disks):
        path = r"\\.\PhysicalDrive%d" % n
        try:
            h = win32.open_device(path, 0)
        except OSError:
            continue
        try:
            vendor, product = _device_identity(h)
        except OSError:
            continue
        finally:
            win32.close(h)
        if vendor.upper() == VENDOR and product.upper() == PRODUCT:
            return path
    raise NotFound("No se encontró la caja HIKSEMI MDR1.")


class ScsiTransport:
    """Sends pass-through commands to the box (needs admin rights)."""

    def __init__(self, path):
        self.path = path
        self.h = win32.open_device(path, win32.GENERIC_READ | win32.GENERIC_WRITE)

    def close(self):
        win32.close(self.h)
        self.h = None

    def send(self, cdb, data=b"", in_len=0):
        size = len(data) or in_len
        buf = ctypes.create_string_buffer(bytes(data), size) if data else ctypes.create_string_buffer(size)
        req = _SPTDWithSense()
        s = req.sptd
        s.Length = ctypes.sizeof(_SPTD)
        s.TargetId = 1
        s.CdbLength = 16
        s.SenseInfoLength = 32
        s.DataIn = SCSI_IOCTL_DATA_IN if in_len else SCSI_IOCTL_DATA_OUT
        s.DataTransferLength = size
        s.TimeOutValue = TIMEOUT_S
        s.DataBuffer = ctypes.cast(buf, ctypes.c_void_p)
        s.SenseInfoOffset = _SPTDWithSense.sense.offset
        for i, b in enumerate(cdb):
            s.Cdb[i] = b
        win32.ioctl(self.h, IOCTL_SCSI_PASS_THROUGH_DIRECT, ctypes.byref(req), ctypes.sizeof(req),
                    ctypes.byref(req), ctypes.sizeof(req))
        if s.ScsiStatus != 0:
            sense = bytes(req.sense)
            raise OSError("La caja rechazó el comando (estado 0x%x, sense 0x%x/%02x/%02x, CDB %s)"
                          % (s.ScsiStatus, sense[2] & 0x0F, sense[12], sense[13], cdb[:13].hex(" ")))
        return buf.raw[:in_len] if in_len else b""


class RecordingTransport:
    """Collects commands instead of sending them (tests and dry runs)."""

    def __init__(self):
        self.sent = []

    def send(self, cdb, data=b"", in_len=0):
        self.sent.append((bytes(cdb), bytes(data), in_len))
        return bytes(in_len)

    def close(self):
        pass


# --------------------------------------------------------------------------- high level

class MDR1:
    def __init__(self, transport):
        self.t = transport

    @classmethod
    def open(cls):
        path = find_mdr1()
        box = cls(ScsiTransport(path))
        box.path = path
        return box

    def close(self):
        self.t.close()

    def _run(self, commands):
        for cdb, data in commands:
            self.t.send(cdb, data)

    def prepare(self):
        """Bridge checks + I2C preamble. Needed after the box sat idle or was reset (~30 ms)."""
        for sub, addr, length in CHECK_READS:
            self.t.send(cdb_read(sub, addr, length), in_len=length)
        self._run(preamble_commands())

    def hw_effect(self, mode, colors, speed=2, direction=0):
        """Let the controller run one of its own effects: no traffic needed afterwards."""
        self._run(ene_block_commands(REG_COLORS_EFFECT, rbg_bytes(colors)))
        self._run(ene_block_commands(REG_DIRECT, [0x00, mode, clamp_speed(speed), direction & 0xFF]))
        self._run(apply_commands())

    def direct_on(self):
        """Direct mode: colors sent with frame() show immediately (for animations)."""
        self._run(ene_block_commands(REG_DIRECT, [0x01]))
        self._run(apply_commands())

    def frame(self, colors):
        self._run(ene_block_commands(REG_COLORS_DIRECT, rbg_bytes(colors)))

    def save(self):
        """Store the hardware effect now running in the controller's memory (kept without power).
        It writes non-volatile memory: call it only when the stored effect really changes."""
        self._run(save_commands())

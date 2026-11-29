"""Audio levels for reactive effects, with plain ctypes (no extra packages).

OutputMeter: peak level of what the PC is playing (Windows' own volume meter, IAudioMeterInformation).
MicLevel:    loudness of the default microphone (winmm waveIn). Nothing is recorded or stored:
             each 50 ms buffer is reduced to one number and reused.
Both return 0..1 and must be used from a single thread (the engine thread).
"""
import array
import ctypes
import math
import logging
import time
from ctypes import wintypes

log = logging.getLogger("mdr1rgb")
ole32 = ctypes.WinDLL("ole32")
winmm = ctypes.WinDLL("winmm")
HRESULT = ctypes.c_long


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8)]

    def __init__(self, text):
        super().__init__()
        ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(self))


CLSID_MMDeviceEnumerator = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
IID_IMMDeviceEnumerator = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
IID_IAudioMeterInformation = GUID("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")
CLSCTX_ALL = 0x17
E_RENDER, E_CONSOLE = 0, 0


def _vcall(obj, index, argtypes, *args):
    """Call method number `index` of a COM interface pointer."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(HRESULT, ctypes.c_void_p, *argtypes)(vtbl[index])
    hr = fn(obj, *args)
    if hr < 0:
        raise OSError("COM error 0x%08x" % (hr & 0xFFFFFFFF))
    return hr


def _release(obj):
    if obj:
        vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(obj)


def com_init():
    """Call once in the thread that will use OutputMeter."""
    ole32.CoInitializeEx(None, 0)  # COINIT_MULTITHREADED


class OutputMeter:
    def __init__(self):
        self.meter = None
        self._open()

    def _open(self):
        self.close()
        enum = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(CLSID_MMDeviceEnumerator), None, CLSCTX_ALL,
                                    ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(enum))
        if hr < 0:
            raise OSError("no audio device enumerator (0x%08x)" % (hr & 0xFFFFFFFF))
        dev = ctypes.c_void_p()
        try:
            _vcall(enum, 4, [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                   E_RENDER, E_CONSOLE, ctypes.byref(dev))  # GetDefaultAudioEndpoint
            meter = ctypes.c_void_p()
            _vcall(dev, 3, [ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
                   ctypes.byref(IID_IAudioMeterInformation), CLSCTX_ALL, None, ctypes.byref(meter))  # Activate
            self.meter = meter
        finally:
            _release(dev)
            _release(enum)

    def level(self):
        """Peak 0..1 of the sound being played right now (re-opens if the default device changed)."""
        v = ctypes.c_float()
        try:
            _vcall(self.meter, 3, [ctypes.POINTER(ctypes.c_float)], ctypes.byref(v))  # GetPeakValue
        except OSError:
            try:
                self._open()
            except OSError:
                return 0.0
            return 0.0
        return max(0.0, min(1.0, v.value))

    def close(self):
        _release(self.meter)
        self.meter = None


# --------------------------------------------------------------------------- microphone

class WAVEFORMATEX(ctypes.Structure):
    _fields_ = [("wFormatTag", wintypes.WORD), ("nChannels", wintypes.WORD), ("nSamplesPerSec", wintypes.DWORD),
                ("nAvgBytesPerSec", wintypes.DWORD), ("nBlockAlign", wintypes.WORD),
                ("wBitsPerSample", wintypes.WORD), ("cbSize", wintypes.WORD)]


class WAVEHDR(ctypes.Structure):
    pass


WAVEHDR._fields_ = [("lpData", ctypes.c_void_p), ("dwBufferLength", wintypes.DWORD),
                    ("dwBytesRecorded", wintypes.DWORD), ("dwUser", ctypes.c_size_t), ("dwFlags", wintypes.DWORD),
                    ("dwLoops", wintypes.DWORD), ("lpNext", ctypes.POINTER(WAVEHDR)), ("reserved", ctypes.c_size_t)]

WAVE_MAPPER = 0xFFFFFFFF
WHDR_DONE = 1
RATE, BUF_MS, NBUF = 16000, 50, 4
winmm.waveInOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), wintypes.UINT, ctypes.POINTER(WAVEFORMATEX),
                             ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD]
for _name in ("waveInPrepareHeader", "waveInUnprepareHeader", "waveInAddBuffer"):
    getattr(winmm, _name).argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), wintypes.UINT]
for _name in ("waveInStart", "waveInStop", "waveInReset", "waveInClose"):
    getattr(winmm, _name).argtypes = [ctypes.c_void_p]


class WAVEINCAPSW(ctypes.Structure):
    _fields_ = [("wMid", wintypes.WORD), ("wPid", wintypes.WORD), ("vDriverVersion", wintypes.UINT),
                ("szPname", wintypes.WCHAR * 32), ("dwFormats", wintypes.DWORD), ("wChannels", wintypes.WORD),
                ("wReserved1", wintypes.WORD)]


winmm.waveInGetDevCapsW.argtypes = [ctypes.c_size_t, ctypes.POINTER(WAVEINCAPSW), wintypes.UINT]


DRVM_MAPPER_PREFERRED_GET = 0x2015
winmm.waveInMessage.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p]


def microphones():
    """[(device id, name)] of the recording devices, the Windows default first."""
    caps = WAVEINCAPSW()
    found = []
    for i in range(winmm.waveInGetNumDevs()):
        if winmm.waveInGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
            found.append((i, caps.szPname))
    preferred, flags = wintypes.DWORD(), wintypes.DWORD()
    if winmm.waveInMessage(ctypes.c_void_p(WAVE_MAPPER), DRVM_MAPPER_PREFERRED_GET, ctypes.byref(preferred),
                           ctypes.byref(flags)) == 0:
        found.sort(key=lambda d: d[0] != preferred.value)
    return found


def short_name(name):
    """'Micrófono (Realtek High Definit' -> 'Realtek High Definit…' (Windows cuts names at 31 characters)."""
    cut = len(name) >= 31
    if "(" in name:
        name = name.split("(", 1)[1].rstrip(")")
    return name + ("…" if cut else "")


class _WaveIn:
    """One open recording device with a ring of small buffers."""

    def __init__(self, device):
        fmt = WAVEFORMATEX(1, 1, RATE, RATE * 2, 2, 16, 0)
        self.h = ctypes.c_void_p()
        rc = winmm.waveInOpen(ctypes.byref(self.h), device, ctypes.byref(fmt), 0, 0, 0)
        if rc != 0:
            self.h = None
            raise OSError("no se pudo abrir el micrófono (código %d)" % rc)
        size = RATE * 2 * BUF_MS // 1000
        self.bufs = [ctypes.create_string_buffer(size) for _ in range(NBUF)]
        self.hdrs = []
        for b in self.bufs:
            hdr = WAVEHDR()
            hdr.lpData = ctypes.cast(b, ctypes.c_void_p)
            hdr.dwBufferLength = size
            winmm.waveInPrepareHeader(self.h, ctypes.byref(hdr), ctypes.sizeof(WAVEHDR))
            winmm.waveInAddBuffer(self.h, ctypes.byref(hdr), ctypes.sizeof(WAVEHDR))
            self.hdrs.append(hdr)
        winmm.waveInStart(self.h)

    def read(self):
        """-> (loudest RMS 0..1, peak sample) of the buffers finished since the last call, or None."""
        best = None
        for hdr, buf in zip(self.hdrs, self.bufs):
            if hdr.dwFlags & WHDR_DONE:
                n = hdr.dwBytesRecorded // 2
                if n:
                    samples = array.array("h", buf.raw[:n * 2])
                    rms = math.sqrt(sum(s * s for s in samples) / n) / 32768
                    peak = max(max(samples), -min(samples))
                    best = (rms, peak) if best is None else (max(best[0], rms), max(best[1], peak))
                hdr.dwFlags &= ~WHDR_DONE
                winmm.waveInAddBuffer(self.h, ctypes.byref(hdr), ctypes.sizeof(WAVEHDR))
        return best

    def close(self):
        if self.h:
            winmm.waveInReset(self.h)
            for hdr in self.hdrs:
                winmm.waveInUnprepareHeader(self.h, ctypes.byref(hdr), ctypes.sizeof(WAVEHDR))
            winmm.waveInClose(self.h)
            self.h = None


class MicLevel:
    """Loudness of the microphone. Starts with the Windows default; if that device delivers pure digital
    silence (virtual devices such as remote-desktop microphones do), it tries the next one until one has
    signal. A real microphone always has some noise, even in a quiet room."""

    SILENT_PEAK = 2          # samples this small count as digital silence
    PROBE_S = 1.5            # silence needed before trying the next device
    RETRY_S = 10.0           # after every device was silent, wait this long per device

    def __init__(self):
        self.devices = microphones()
        self.index = -1
        self.wave = None
        self.name = ""
        self.last = 0.0
        self.floor = 0.0     # background noise level, follows quiet moments quickly and loud ones slowly
        self.misses = 0      # devices tried in a row without signal
        self._next_device()

    def _next_device(self):
        if self.wave:
            self.wave.close()
            self.wave = None
        for _ in range(len(self.devices)):
            self.index = (self.index + 1) % len(self.devices)
            dev, name = self.devices[self.index]
            try:
                self.wave = _WaveIn(dev)
            except OSError:
                continue
            self.name = short_name(name)
            self.silent_since = time.monotonic()
            self.heard = False
            self.floor = None
            log.info("micrófono: %s", self.name)
            return
        raise OSError("no hay ningún micrófono disponible")

    def level(self):
        """Loudness 0..1 of the newest buffers (log scale: -80 dB -> 0, 0 dB -> 1)."""
        got = self.wave.read() if self.wave else None
        now = time.monotonic()
        if got is not None:
            rms, peak = got
            db = 20 * math.log10(max(rms, 1e-6))
            self.last = max(0.0, min(1.0, (db + 80) / 80))
            if peak > self.SILENT_PEAK:   # real signal (devices start with a few silent buffers)
                if not self.heard:
                    self.heard, self.heard_at = True, now
                self.misses, self.silent_since = 0, now
                if self.floor is None:
                    self.floor = self.last
                else:
                    up = 0.05 if now - self.heard_at < 3 else 0.003   # settle fast at first, then slowly
                    self.floor += (self.last - self.floor) * (0.25 if self.last < self.floor else up)
        if not self.heard or now - self.silent_since > 30:
            wait = self.PROBE_S if self.misses < len(self.devices) else self.RETRY_S
            if now - self.silent_since > wait and len(self.devices) > 1:
                self.misses += 1
                try:
                    self._next_device()
                except OSError:
                    self.wave = None
                self.last = 0.0
        return self.last

    @property
    def noise(self):
        return self.floor or 0.0

    def close(self):
        if self.wave:
            self.wave.close()
            self.wave = None

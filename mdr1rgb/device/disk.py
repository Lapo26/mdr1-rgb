"""Disk activity counters, drive letters and space usage for the box's disk (read-only queries)."""
import ctypes
import shutil

from . import win32

IOCTL_DISK_PERFORMANCE = 0x70020
IOCTL_STORAGE_GET_DEVICE_NUMBER = 0x2D1080


class _DiskPerformance(ctypes.Structure):
    _fields_ = [("BytesRead", ctypes.c_longlong), ("BytesWritten", ctypes.c_longlong),
                ("ReadTime", ctypes.c_longlong), ("WriteTime", ctypes.c_longlong),
                ("IdleTime", ctypes.c_longlong), ("ReadCount", ctypes.c_ulong),
                ("WriteCount", ctypes.c_ulong), ("QueueDepth", ctypes.c_ulong),
                ("SplitCount", ctypes.c_ulong), ("QueryTime", ctypes.c_longlong),
                ("StorageDeviceNumber", ctypes.c_ulong), ("StorageManagerName", ctypes.c_wchar * 8)]


class DiskCounters:
    """Cumulative bytes read/written, straight from the disk driver (no admin rights needed)."""

    def __init__(self, path):
        self.h = win32.open_device(path, 0)

    def read(self):
        perf = _DiskPerformance()
        win32.ioctl(self.h, IOCTL_DISK_PERFORMANCE, None, 0, ctypes.byref(perf), ctypes.sizeof(perf))
        return perf.BytesRead, perf.BytesWritten

    def close(self):
        win32.close(self.h)
        self.h = None


def disk_number(physical_path):
    return int(physical_path.rsplit("PhysicalDrive", 1)[1])


def volumes_on(physical_path):
    """Drive letters whose volume lives on the given \\\\.\\PhysicalDriveN."""
    target = disk_number(physical_path)
    letters = []
    mask = win32.k32.GetLogicalDrives()
    for i in range(26):
        if not mask & (1 << i):
            continue
        letter = chr(65 + i)
        if win32.k32.GetDriveTypeW("%s:\\" % letter) not in (2, 3):  # removable / fixed
            continue
        try:
            h = win32.open_device(r"\\.\%s:" % letter, 0)
        except OSError:
            continue
        try:
            out = (ctypes.c_ulong * 3)()  # DeviceType, DeviceNumber, PartitionNumber
            win32.ioctl(h, IOCTL_STORAGE_GET_DEVICE_NUMBER, None, 0, out, ctypes.sizeof(out))
            if out[1] == target:
                letters.append(letter)
        except OSError:
            pass
        finally:
            win32.close(h)
    return letters


def used_fraction(letters):
    total = used = 0
    for letter in letters:
        try:
            u = shutil.disk_usage("%s:\\" % letter)
        except OSError:
            continue
        total += u.total
        used += u.used
    return used / total if total else 0.0

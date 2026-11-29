"""Minimal kernel32 bindings shared by the device modules."""
import ctypes
from ctypes import wintypes

GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
FILE_SHARE_READ, FILE_SHARE_WRITE = 1, 2
FILE_SHARE_RW = FILE_SHARE_READ | FILE_SHARE_WRITE
OPEN_EXISTING = 3

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                                ctypes.c_void_p]
k32.DeviceIoControl.restype = wintypes.BOOL
k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.GetLogicalDrives.restype = wintypes.DWORD
k32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
INVALID_HANDLE = wintypes.HANDLE(-1).value


def open_device(path, access=0):
    """CreateFileW on a device path; raises OSError on failure."""
    h = k32.CreateFileW(path, access, FILE_SHARE_RW, None, OPEN_EXISTING, 0, None)
    if h == INVALID_HANDLE:
        raise OSError(ctypes.get_last_error(), "No se pudo abrir %s" % path)
    return h


def ioctl(handle, code, in_buf=None, in_size=0, out_buf=None, out_size=0):
    got = wintypes.DWORD()
    ok = k32.DeviceIoControl(handle, code, in_buf, in_size, out_buf, out_size, ctypes.byref(got), None)
    if not ok:
        raise OSError(ctypes.get_last_error(), "DeviceIoControl 0x%x falló" % code)
    return got.value


def close(handle):
    if handle:
        k32.CloseHandle(handle)

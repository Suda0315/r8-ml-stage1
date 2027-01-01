"""Patch Canon FAT32/exFAT VBR boot flags on an SD card volume.

Why: the R8 only loads <SD>/autoexec.bin when BOTH boot flags are present:
  1) camera-side EnableBootDisk (tools/canon_bootflag4.py)
  2) this card-side VBR mark (EOS_DEVELOP + BOOTDISK)

Usage (run as Administrator on Windows):
  python patch_vbr.py H            # read-only probe
       python patch_vbr.py H --write    # lock volume, write EOS_DEVELOP/BOOTDISK, verify

Offsets come from Magic Lantern src/bootflags.c:
  FAT32 (type 0x0b/0x0c): VBR + 0x47 "EOS_DEVELOP", + 0x5C "BOOTDISK"
  exFAT (type 0x07):      VBR + 0x82 "EOS_DEVELOP", + 0x7A "BOOTDISK",
                          backup VBR @sector 12, checksum @sector 11 / 23
"""
import ctypes
import hashlib
import struct
import sys
from ctypes import wintypes

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 1
FILE_SHARE_WRITE = 2
OPEN_EXISTING = 3
FILE_ATTRIBUTE_NORMAL = 0x80
INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value

FSCTL_LOCK_VOLUME = 0x00090018
FSCTL_UNLOCK_VOLUME = 0x0009001C
FSCTL_ALLOW_EXTENDED_DASD_IO = 0x00090083

OFF_DEVELOP = 0x47
OFF_BOOTDISK = 0x5C
DEVELOP = b"EOS_DEVELOP"
BOOTDISK = b"BOOTDISK"
ORIG_SHA256 = "D7A7A4A8B5C40F0ECB4F7D0B0D6A"  # optional guard, set by caller

EXFAT_OFF_DEVELOP = 0x82
EXFAT_OFF_BOOTDISK = 0x7A


def exfat_vbr_checksum(vbr12):
    """exFAT VBR checksum over sectors 0-10, skipping volume flags/percent in use."""
    c = 0
    for i in range(512 * 11):
        if i in (106, 107, 112):
            continue
        c = (((c << 31) | (c >> 1)) + vbr12[i]) & 0xFFFFFFFF
    return c


def patch_exfat_half(buf, base):
    buf[base + EXFAT_OFF_DEVELOP:base + EXFAT_OFF_DEVELOP + 11] = DEVELOP
    buf[base + EXFAT_OFF_BOOTDISK:base + EXFAT_OFF_BOOTDISK + 8] = BOOTDISK
    csum = struct.pack("<I", exfat_vbr_checksum(buf[base:base + 512 * 12])) * 128
    buf[base + 512 * 11:base + 512 * 12] = csum


def main():
    drive = sys.argv[1].rstrip(":")
    do_write = "--write" in sys.argv
    expect = None
    for a in sys.argv:
        if a.startswith("--expect="):
            expect = a.split("=", 1)[1].lower()

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
                                wintypes.HANDLE]
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p,
                                    wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                    ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k32.DeviceIoControl.restype = wintypes.BOOL
    k32.SetFilePointerEx.argtypes = [wintypes.HANDLE, ctypes.c_longlong,
                                     ctypes.c_void_p, wintypes.DWORD]
    k32.SetFilePointerEx.restype = wintypes.BOOL
    k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                             ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k32.ReadFile.restype = wintypes.BOOL
    k32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                              ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k32.WriteFile.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL

    path = "\\\\.\\%s:" % drive
    access = GENERIC_READ | (GENERIC_WRITE if do_write else 0)
    share = FILE_SHARE_READ | FILE_SHARE_WRITE
    h = k32.CreateFileW(path, access, share, None, OPEN_EXISTING, 0, None)
    if h == INVALID_HANDLE_VALUE:
        print("CreateFile failed err=%d" % ctypes.get_last_error())
        return 1

    try:
        if do_write:
            got = wintypes.DWORD(0)
            ok = k32.DeviceIoControl(h, FSCTL_LOCK_VOLUME, None, 0, None, 0,
                                     ctypes.byref(got), None)
            err = ctypes.get_last_error()
            print("LOCK_VOLUME ok=%s err=%d" % (bool(ok), err))
            if not ok:
                return 2

        buf = ctypes.create_string_buffer(512)
        n = wintypes.DWORD(0)
        if not k32.SetFilePointerEx(h, 0, None, 0):
            print("seek failed err=%d" % ctypes.get_last_error())
            return 3
        if not k32.ReadFile(h, buf, 512, ctypes.byref(n), None):
            print("read failed err=%d" % ctypes.get_last_error())
            return 3

        raw = buf.raw
        sha = hashlib.sha256(raw).hexdigest().upper()
        print("before: sha256=%s" % sha)
        print("  0x47 [%s]" % raw[OFF_DEVELOP:OFF_DEVELOP + 11].decode("latin1"))
        print("  0x52 [%s]" % raw[0x52:0x5A].decode("latin1"))
        print("  0x5C [%s]" % raw[OFF_BOOTDISK:OFF_BOOTDISK + 8].decode("latin1"))

        is_exfat = raw[3:11] == b"EXFAT   " and raw[510:512] == b"\x55\xaa"
        is_fat32 = raw[0x52:0x57] == b"FAT32"
        if not (is_exfat or is_fat32):
            print("not FAT32 or exFAT VBR, abort")
            return 4
        if expect and sha.lower() != expect.lower():
            print("sha mismatch, abort (want %s)" % expect)
            return 5

        if is_exfat:
            print("  exFAT 0x7A [%s]" % raw[EXFAT_OFF_BOOTDISK:EXFAT_OFF_BOOTDISK + 8].decode("latin1"))
            print("       0x82 [%s]" % raw[EXFAT_OFF_DEVELOP:EXFAT_OFF_DEVELOP + 11].decode("latin1"))
            already = (raw[EXFAT_OFF_DEVELOP:EXFAT_OFF_DEVELOP + 11] == DEVELOP and
                       raw[EXFAT_OFF_BOOTDISK:EXFAT_OFF_BOOTDISK + 8] == BOOTDISK)
            if already:
                print("already patched, nothing to do")
                return 0
            if not do_write:
                print("probe only (use --write to patch)")
                return 0

            w = wintypes.DWORD(0)
            big = ctypes.create_string_buffer(512 * 24)
            if not k32.SetFilePointerEx(h, 0, None, 0):
                print("seek(24) failed err=%d" % ctypes.get_last_error())
                return 3
            if not k32.ReadFile(h, big, 512 * 24, ctypes.byref(n), None):
                print("read(24) failed err=%d" % ctypes.get_last_error())
                return 3
            raw24 = bytearray(big.raw)
            patch_exfat_half(raw24, 0)
            patch_exfat_half(raw24, 512 * 12)
            out24 = ctypes.create_string_buffer(bytes(raw24), 512 * 24)
            if not k32.SetFilePointerEx(h, 0, None, 0):
                print("seek(w24) failed err=%d" % ctypes.get_last_error())
                return 6
            if not k32.WriteFile(h, out24, 512 * 24, ctypes.byref(w), None):
                print("write(24) failed err=%d" % ctypes.get_last_error())
                return 6
            print("write returned %d bytes" % w.value)

            back24 = ctypes.create_string_buffer(512 * 24)
            if not k32.SetFilePointerEx(h, 0, None, 0):
                print("seek(r24) failed err=%d" % ctypes.get_last_error())
                return 7
            if not k32.ReadFile(h, back24, 512 * 24, ctypes.byref(w), None):
                print("readback(24) failed err=%d" % ctypes.get_last_error())
                return 7
            rb24 = back24.raw
            ok = True
            for base in (0, 512 * 12):
                half = rb24[base:base + 512 * 12]
                mark = (half[EXFAT_OFF_DEVELOP:EXFAT_OFF_DEVELOP + 11] == DEVELOP and
                        half[EXFAT_OFF_BOOTDISK:EXFAT_OFF_BOOTDISK + 8] == BOOTDISK)
                cs = int.from_bytes(half[512 * 11:512 * 11 + 4], "little")
                good = mark and cs == exfat_vbr_checksum(half) and \
                    half[3:11] == b"EXFAT   " and half[510:512] == b"\x55\xaa"
                print("  sector %d: mark=%s checksum=%s (%08x)" %
                      (base // 512, mark, cs == exfat_vbr_checksum(half), cs))
                ok = ok and good
            print("verify=%s" % ok)
            return 0 if ok else 8

        already = (raw[OFF_DEVELOP:OFF_DEVELOP + 11] == DEVELOP and
                   raw[OFF_BOOTDISK:OFF_BOOTDISK + 8] == BOOTDISK)
        if already:
            print("already patched, nothing to do")
            return 0
        if not do_write:
            print("probe only (use --write to patch)")
            return 0

        patched = bytearray(raw)
        patched[OFF_DEVELOP:OFF_DEVELOP + 11] = DEVELOP
        patched[OFF_BOOTDISK:OFF_BOOTDISK + 8] = BOOTDISK
        out = ctypes.create_string_buffer(bytes(patched), 512)
        w = wintypes.DWORD(0)
        if not k32.SetFilePointerEx(h, 0, None, 0):
            print("seek(w) failed err=%d" % ctypes.get_last_error())
            return 6
        if not k32.WriteFile(h, out, 512, ctypes.byref(w), None):
            print("write failed err=%d" % ctypes.get_last_error())
            return 6
        print("write returned %d bytes" % w.value)

        # read back through the same locked handle
        back = ctypes.create_string_buffer(512)
        if not k32.SetFilePointerEx(h, 0, None, 0):
            print("seek(r2) failed err=%d" % ctypes.get_last_error())
            return 7
        if not k32.ReadFile(h, back, 512, ctypes.byref(w), None):
            print("readback failed err=%d" % ctypes.get_last_error())
            return 7
        rb = back.raw
        print("after:  0x47 [%s]" % rb[OFF_DEVELOP:OFF_DEVELOP + 11].decode("latin1"))
        print("        0x5C [%s]" % rb[OFF_BOOTDISK:OFF_BOOTDISK + 8].decode("latin1"))
        ok = rb[OFF_DEVELOP:OFF_DEVELOP + 11] == DEVELOP and \
            rb[OFF_BOOTDISK:OFF_BOOTDISK + 8] == BOOTDISK and \
            rb[0x52:0x5A] == b"FAT32   "
        print("verify=%s" % ok)
        return 0 if ok else 8
    finally:
        if do_write:
            got = wintypes.DWORD(0)
            k32.DeviceIoControl(h, FSCTL_UNLOCK_VOLUME, None, 0, None, 0,
                                ctypes.byref(got), None)
        k32.CloseHandle(h)


if __name__ == "__main__":
    sys.exit(main())

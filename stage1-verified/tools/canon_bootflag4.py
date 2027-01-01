"""Set the EnableBootDisk (bootflag) on a Canon EOS R8 via PTP over raw USB (WinUSB/libusb).

Why: the R8 only loads <SD>/autoexec.bin when BOTH boot flags are present:
    1) this camera-side EnableBootDisk flag (written once, persists in camera)
    2) the card-side VBR mark written by patch_vbr.py
Without both, Magic Lantern silently never starts.

Requirements (Windows):
    pip install pyusb
    libusb-1.0.dll (64-bit) in this folder, or pass --libusb <path-to-dll>
    Camera MI_00 interface bound to WinUSB (see docs/R8_魔灯安装必看_注意事项.md §2.3)

Usage:
    python canon_bootflag4.py                 # auto-find libusb-1.0.dll
    python canon_bootflag4.py --libusb C:\\path\\libusb-1.0.dll

Success: every step answers resp 0x2001 and the last line is "RESULT: SUCCESS".
Protocol sequence from DangLamTung/magic-lantern-r8_build150 issue #26:
    OpenSession 0x1002 -> 0x9114 [1] -> 0x9115 [1] -> 0x9116 [0,0,1]
    -> 0x905C x3 (payloads starting with "saitamatch")
    -> 0x9052 [0,0] + "EnableBootDisk\\0" + u32(0)
"""
import ctypes.util
import os
import struct
import sys
import time

# ---------------- args ----------------
DLL = None
_argv = sys.argv[1:]
for i, a in enumerate(_argv):
    if a == "--libusb" and i + 1 < len(_argv):
        DLL = _argv[i + 1]
if DLL is None:
    DLL = os.environ.get("LIBUSB1_DLL")

# ---------------- pyusb import ----------------
try:
    import usb.core
    import usb.util
    import usb.backend.libusb1
except ImportError:
    print("pyusb is not installed. Run: pip install pyusb", file=sys.stderr)
    sys.exit(2)


def _libusb_path():
    if DLL and os.path.isfile(DLL):
        return DLL
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "libusb-1.0.dll"), "libusb-1.0.dll"):
        if os.path.isfile(cand):
            return os.path.abspath(cand)
    found = ctypes.util.find_library("usb-1.0")
    if found:
        return found
    return None


EP_OUT, EP_IN, EP_INT = 0x02, 0x81, 0x83
VID, PID = 0x04A9, 0x330C  # Canon EOS R8

P1 = bytes.fromhex("73 61 69 74 61 6D 61 74 63 68 00 01 00 00 00 04 00 00 00 00 00 00 00 00 00 00 00 01 00 00 00 0C 00 00 00 01 00 00 00 01 00 00 00 67 75 6E 6D 61 66 75 6B 61 79 61 00")
P2 = bytes.fromhex("73 61 69 74 61 6D 61 74 63 68 00 01 00 00 00 02 00 00 00 E0 5B 07 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00")
P3 = bytes.fromhex("73 61 69 74 61 6D 61 74 63 68 00 01 00 00 00 02 00 00 00 05 35 17 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00")
BOOTDISK = b"EnableBootDisk\x00" + struct.pack("<I", 0)
assert len(P1) == 55 and len(P2) == 39 and len(P3) == 39 and len(BOOTDISK) == 19


class PTP:
    def __init__(self, dev):
        self.dev = dev
        self.tid = 0
        usb.util.claim_interface(dev, 0)
        for ep in (EP_OUT, EP_IN, EP_INT):
            try:
                dev.clear_halt(ep)
            except Exception:
                pass

    def next_tid(self):
        self.tid = (self.tid + 1) & 0xFFFFFFFF or 1
        return self.tid

    def _read(self, wait):
        end = time.time() + wait
        buf = b""
        datas = []
        while time.time() < end:
            try:
                buf += bytes(self.dev.read(EP_IN, 1 << 16, timeout=min(2000, max(200, int((end - time.time()) * 1000)))))
            except Exception as e:
                if type(e).__name__ == "USBTimeoutError":
                    continue
                return None, datas, type(e).__name__
            while len(buf) >= 4:
                ln = struct.unpack("<I", buf[:4])[0]
                if len(buf) < ln:
                    break
                typ, rcode, rtid = struct.unpack("<HHI", buf[4:12])
                payload = buf[12:ln]
                buf = buf[ln:]
                if typ == 3:
                    return rcode, datas, None
                if typ == 2:
                    datas.append(payload)
                    continue
                return rcode, datas, "type %d" % typ
        return None, datas, "timeout"

    def out(self, code, params, data, wait=8):
        tid = self.next_tid()
        hdr = struct.pack("<IHHI", 12 + 4 * len(params), 1, code, tid)
        self.dev.write(EP_OUT, hdr + b"".join(struct.pack("<I", p) for p in params), timeout=5000)
        self.dev.write(EP_OUT, struct.pack("<IHHI", 12 + len(data), 2, code, tid) + data, timeout=5000)
        return self._read(wait)

    def noout(self, code, params, wait=8):
        tid = self.next_tid()
        hdr = struct.pack("<IHHI", 12 + 4 * len(params), 1, code, tid)
        self.dev.write(EP_OUT, hdr + b"".join(struct.pack("<I", p) for p in params), timeout=5000)
        return self._read(wait)


def main():
    lib = _libusb_path()
    if not lib:
        print("libusb-1.0.dll not found. Put it next to this script or pass --libusb <path>.", file=sys.stderr)
        return 2
    backend = usb.backend.libusb1.get_backend(find_library=lambda x: lib)
    dev = usb.core.find(idVendor=VID, idProduct=PID, backend=backend)
    if dev is None:
        print("CAMERA_NOT_FOUND (expects Canon EOS R8 on USB id 04A9:330c; camera on, USB cable direct, WinUSB bound to MI_00)")
        return 2
    ptp = PTP(dev)

    def show(label, r):
        rc, data, err = r
        if err:
            print(f"{label}: ERR {err}", flush=True)
        else:
            print(f"{label}: resp {rc:#06x} data={b''.join(data)[:64].hex()}", flush=True)
        return rc

    print("OpenSession 0x1002 ...", flush=True)
    show("OpenSession", ptp.noout(0x1002, [1]))
    time.sleep(0.2)
    show("0x9114 [1]", ptp.noout(0x9114, [1]))
    time.sleep(0.2)
    show("0x9115 [1]", ptp.noout(0x9115, [1]))
    time.sleep(0.2)
    show("0x9116 [0,0,1]", ptp.noout(0x9116, [0, 0, 1], wait=8))
    time.sleep(0.2)
    for i, p in enumerate((P1, P2, P3), 1):
        show(f"0x905C payload#{i} ({len(p)}B)", ptp.out(0x905C, [], p, wait=10))
        time.sleep(0.2)
    print("sending 0x9052 EnableBootDisk ...", flush=True)
    rc, datas, err = ptp.out(0x9052, [0, 0], BOOTDISK, wait=25)
    print("0x9052:", ("ERR " + err) if err else f"resp {rc:#06x} data={b''.join(datas)[:64].hex()}", flush=True)
    ok = (err is None and rc is not None and rc == 0x2001)
    print("RESULT:", "SUCCESS" if ok else "NOT_CONFIRMED", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

import sys, time, struct
base = r"C:/Users/Suda/WorkBuddy/2026-12-29-12-15-27/.tools/pylibs"
sys.path.insert(0, base)
import usb.core, usb.util, usb.backend.libusb1

EP_OUT, EP_IN, EP_INT = 0x02, 0x81, 0x83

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
            try: dev.clear_halt(ep)
            except Exception: pass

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
                if len(buf) < ln: break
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
        hdr = struct.pack("<IHHI", 12 + 4*len(params), 1, code, tid)
        self.dev.write(EP_OUT, hdr + b"".join(struct.pack("<I", p) for p in params), timeout=5000)
        self.dev.write(EP_OUT, struct.pack("<IHHI", 12 + len(data), 2, code, tid) + data, timeout=5000)
        return self._read(wait)

    def noout(self, code, params, wait=8):
        tid = self.next_tid()
        hdr = struct.pack("<IHHI", 12 + 4*len(params), 1, code, tid)
        self.dev.write(EP_OUT, hdr + b"".join(struct.pack("<I", p) for p in params), timeout=5000)
        return self._read(wait)

def main():
    backend = usb.backend.libusb1.get_backend(find_library=lambda x: base + r"/usb1/libusb-1.0.dll")
    dev = usb.core.find(idVendor=0x04A9, idProduct=0x330C, backend=backend)
    if dev is None:
        print("CAMERA_NOT_FOUND"); return 2
    ptp = PTP(dev)
    def show(label, r):
        rc, data, err = r
        if err: print(f"{label}: ERR {err}", flush=True)
        else: print(f"{label}: resp {rc:#06x} data={b''.join(data)[:64].hex()}", flush=True)
        return rc
    show("OpenSession", ptp.noout(0x1002, [1]))
    time.sleep(0.2)
    show("0x9114 [1]", ptp.noout(0x9114, [1]))
    time.sleep(0.2)
    show("0x9115 [1]", ptp.noout(0x9115, [1]))
    time.sleep(0.2)
    show("0x9116 [0,0,1] read", ptp.noout(0x9116, [0, 0, 1], wait=8))
    time.sleep(0.2)
    for i, p in enumerate((P1, P2, P3), 1):
        show(f"0x905C payload#{i} ({len(p)}B)", ptp.out(0x905C, [], p, wait=10))
        time.sleep(0.2)
    print("sending 0x9052 EnableBootDisk ...", flush=True)
    r = ptp.noout  # placeholder
    rc, datas, err = ptp.out(0x9052, [0, 0], BOOTDISK, wait=25)
    print("0x9052:", ("ERR " + err) if err else f"resp {rc:#06x} data={b''.join(datas)[:64].hex()}", flush=True)
    print("RESULT:", "SUCCESS" if (err is None and rc == 0x2001) else "NOT_CONFIRMED", flush=True)
    return 0 if (err is None and rc == 0x2001) else 1

if __name__ == "__main__":
    sys.exit(main())

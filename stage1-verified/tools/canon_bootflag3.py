import sys, time, struct
base = r"C:/Users/Suda/WorkBuddy/2026-12-29-12-15-27/.tools/pylibs"
sys.path.insert(0, base)
import usb.core, usb.util, usb.backend.libusb1

EP_OUT, EP_IN, EP_INT = 0x02, 0x81, 0x83

class PTP:
    def __init__(self, dev):
        self.dev = dev
        self.tid = 0
        usb.util.claim_interface(dev, 0)
        for ep in (EP_OUT, EP_IN, EP_INT):
            try: dev.clear_halt(ep)
            except Exception: pass

    def drain_int(self):
        out = []
        while True:
            try:
                out.append(bytes(self.dev.read(EP_INT, 4096, timeout=150)))
            except Exception:
                break
        return out

    def cmd(self, code, params=(), data=None, wait=15.0):
        self.tid = (self.tid + 1) & 0xFFFFFFFF or 1
        tid = self.tid
        hdr = struct.pack("<IHHI", 12 + 4*len(params), 1, code, tid)
        self.dev.write(EP_OUT, hdr + b"".join(struct.pack("<I", p) for p in params), timeout=5000)
        if data is not None:
            self.dev.write(EP_OUT, struct.pack("<IHHI", 12 + len(data), 2, code, tid) + data, timeout=5000)
        end = time.time() + wait
        buf = b""
        while time.time() < end:
            try:
                buf += bytes(self.dev.read(EP_IN, 1 << 16, timeout=min(3000, max(300, int((end-time.time())*1000)))))
            except Exception as e:
                name = type(e).__name__
                if name == "USBTimeoutError":
                    continue
                return None, None, name
            while len(buf) >= 4:
                ln = struct.unpack("<I", buf[:4])[0]
                if len(buf) < ln: break
                typ, rcode, rtid = struct.unpack("<HHI", buf[4:12])
                payload = buf[12:ln]
                buf = buf[ln:]
                if typ == 3:
                    return rcode, payload, None
                if typ == 2:
                    continue
                return rcode, payload, "type %d" % typ
        return None, None, "timeout"

def main():
    backend = usb.backend.libusb1.get_backend(find_library=lambda x: base + r"/usb1/libusb-1.0.dll")
    dev = usb.core.find(idVendor=0x04A9, idProduct=0x330C, backend=backend)
    if dev is None:
        print("CAMERA_NOT_FOUND"); return 2
    ptp = PTP(dev)
    def show(label, r):
        code, payload, err = r
        if err: print(f"{label}: ERR {err}", flush=True)
        else: print(f"{label}: resp {code:#06x} payload={payload[:64].hex()}", flush=True)
        return code
    show("OpenSession", ptp.cmd(0x1002, [1]))
    time.sleep(0.2)
    for i in range(3):
        show(f"0x9050 #{i+1}", ptp.cmd(0x9050, wait=6))
        time.sleep(0.2)
        print("   int events:", [e[:32].hex() for e in ptp.drain_int()], flush=True)
    payload = b"EnableBootDisk\x00" + struct.pack("<I", 0)
    r = ptp.cmd(0x9052, [0, 0], data=payload, wait=20)
    code = show("0x9052 EnableBootDisk", r)
    print("RESULT:", "SUCCESS" if code == 0x2001 else "NOT_CONFIRMED", flush=True)
    return 0 if code == 0x2001 else 1

if __name__ == "__main__":
    sys.exit(main())

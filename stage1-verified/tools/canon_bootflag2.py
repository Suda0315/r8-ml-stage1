import sys, time, struct
base = r"C:/Users/Suda/WorkBuddy/2026-12-29-12-15-27/.tools/pylibs"
sys.path.insert(0, base)
import usb.core, usb.util, usb.backend.libusb1

EP_OUT, EP_IN = 0x02, 0x81


class PTP:
    def __init__(self, dev):
        self.dev = dev
        self.tid = 0
        usb.util.claim_interface(dev, 0)
        for ep in (0x02, 0x81, 0x83):
            try:
                dev.clear_halt(ep)
            except Exception:
                pass

    def _tid(self):
        self.tid = (self.tid + 1) & 0xFFFFFFFF or 1
        return self.tid

    def cmd(self, code, params=(), data=None):
        tid = self._tid()
        hdr = struct.pack("<IHHI", 12 + 4 * len(params), 1, code, tid)
        self.dev.write(EP_OUT, hdr + b"".join(struct.pack("<I", p) for p in params), timeout=5000)
        if data is not None:
            self.dev.write(EP_OUT, struct.pack("<IHHI", 12 + len(data), 2, code, tid) + data, timeout=5000)
        # read until response block
        deadline = time.time() + 8
        buf = b""
        while time.time() < deadline:
            try:
                chunk = self.dev.read(EP_IN, 1 << 16, timeout=3000)
            except Exception as e:
                return None, None, "%s" % type(e).__name__
            buf += bytes(chunk)
            if len(buf) >= 4:
                ln = struct.unpack("<I", buf[:4])[0]
                if len(buf) >= ln:
                    typ, rcode, rtid = struct.unpack("<HHI", buf[4:12])
                    params = list(struct.unpack("<%dI" % min(5, (ln - 12) // 4), buf[12:12 + 4 * min(5, (ln - 12) // 4)])) if ln > 12 else []
                    if typ == 3:
                        return rcode, params, None
                    if typ == 2:  # data block, keep reading for response
                        buf = buf[ln:]
                        continue
                    return rcode, params, "unexpected type %d" % typ
        return None, None, "timeout"


def main():
    backend = usb.backend.libusb1.get_backend(find_library=lambda x: base + r"/usb1/libusb-1.0.dll")
    dev = usb.core.find(idVendor=0x04A9, idProduct=0x330C, backend=backend)
    if dev is None:
        print("CAMERA_NOT_FOUND")
        return 2
    ptp = PTP(dev)
    ok = lambda r: "OK" if r[0] == 0x2001 else ("ERR %s" % r[2] if r[2] else "%04X params=%s" % (r[0], [hex(p) for p in r[1]]))
    r = ptp.cmd(0x1002, [1]); print("OpenSession:", ok(r)); time.sleep(0.3)
    r = ptp.cmd(0x9114, [1]); print("SetRemoteMode(1):", ok(r)); time.sleep(0.3)
    r = ptp.cmd(0x9115, [1]); print("SetEventMode(1):", ok(r)); time.sleep(0.3)
    for i in range(3):
        r = ptp.cmd(0x9050); print("0x9050 #%d:" % (i + 1), ok(r)); time.sleep(0.3)
    payload = b"EnableBootDisk\x00" + struct.pack("<I", 0)
    r = ptp.cmd(0x9052, [0, 0], data=payload); print("0x9052 EnableBootDisk:", ok(r))
    print("RESULT:", "SUCCESS" if r[0] == 0x2001 else "FAILED")
    return 0 if r[0] == 0x2001 else 1


if __name__ == "__main__":
    sys.exit(main())

import sys, os, struct, time
base = r"C:/Users/Suda/WorkBuddy/2026-12-29-12-15-27/.tools/pylibs"
sys.path.insert(0, base)
import usb.core, usb.util, usb.backend.libusb1

DLL = base + r"/usb1/libusb-1.0.dll"
EP_OUT, EP_IN, EP_INT = 0x02, 0x81, 0x83

RESP = {
    0x2001: "OK", 0x2002: "GeneralError", 0x2003: "SessionNotOpen",
    0x2004: "InvalidTransactionID", 0x2005: "OperationNotSupported",
    0x2006: "ParameterNotSupported", 0x2007: "IncompleteTransfer",
    0x2008: "InvalidStorageID", 0x2009: "InvalidObjectHandle",
    0x200A: "StoreNotAvailable", 0x200B: "StoreNotOpen",
    0x200C: "StoreAlreadyOpen", 0x2019: "DeviceBusy",
    0x201D: "InvalidParentObject", 0x201E: "InvalidDevicePropFormat",
    0x201F: "InvalidDevicePropValue", 0x2020: "OperationNotSupported?",
    0xA001: "Canon_SessionAlreadyOpened", 0xA002: "Canon_InvalidTransactionID",
    0xA005: "Canon_IncompleteTransfer",
}


def rname(code):
    return "%04X(%s)" % (code, RESP.get(code, "?"))


class PTP:
    def __init__(self, dev):
        self.dev = dev
        self.tid = 0
        usb.util.claim_interface(dev, 0)

    def _tid(self):
        self.tid = (self.tid + 1) & 0xFFFFFFFF
        if self.tid == 0:
            self.tid = 1
        return self.tid

    @staticmethod
    def _hdr(length, typ, code, tid):
        return struct.pack("<IHHI", length, typ, code, tid)

    def _read_container(self, timeout=8000):
        buf = bytearray()
        first = True
        total = None
        while True:
            chunk = self.dev.read(EP_IN, 1 << 16, timeout=timeout)
            buf += bytes(chunk)
            if total is None:
                if len(buf) >= 4:
                    total = struct.unpack("<I", buf[:4])[0]
                else:
                    continue
            if total is not None and len(buf) >= total:
                break
            if total is not None and total <= 0 or total > (1 << 20):
                break
        if len(buf) < 12:
            raise RuntimeError("short container: %d" % len(buf))
        length, typ, code, tid = struct.unpack("<IHHI", buf[:12])
        payload = bytes(buf[12:min(len(buf), length)])
        params = []
        if typ == 3 and len(payload) >= 4:
            n = min(len(payload) // 4, 5)
            params = list(struct.unpack("<%dI" % n, payload[: 4 * n]))
        return typ, code, tid, params, payload

    def send_cmd(self, code, params=()):
        tid = self._tid()
        blk = self._hdr(12 + 4 * len(params), 1, code, tid) + b"".join(
            struct.pack("<I", p) for p in params
        )
        n = self.dev.write(EP_OUT, blk, timeout=5000)
        return tid

    def send_data(self, code, tid, data):
        blk = self._hdr(12 + len(data), 2, code, tid) + data
        n = self.dev.write(EP_OUT, blk, timeout=5000)
        return n

    def read_resp(self, timeout=8000):
        typ, code, tid, params, payload = self._read_container(timeout)
        if typ != 3:
            raise RuntimeError("expected response block, got type %d code %04X" % (typ, code))
        return code, params, tid


def main():
    backend = usb.backend.libusb1.get_backend(find_library=lambda x: DLL)
    dev = usb.core.find(idVendor=0x04A9, idProduct=0x330C, backend=backend)
    if dev is None:
        print("camera not found")
        return 2
    ptp = PTP(dev)
    print("claimed interface 0, tid base", ptp.tid)

    ok = False
    for i in range(3):
        tid = ptp.send_cmd(0x9050)
        try:
            code, params, rtid = ptp.read_resp()
        except Exception as e:
            print("0x9050 #%d tid=%d error: %r" % (i + 1, tid, e))
            return 3
        print("0x9050 #%d -> %s tid=%d (resp tid=%d) params=%s"
              % (i + 1, rname(code), tid, rtid, [hex(p) for p in params]))
        time.sleep(0.3)

    payload = b"EnableBootDisk\x00" + struct.pack("<I", 0)
    assert len(payload) == 19, len(payload)
    tid = ptp.send_cmd(0x9052, [0, 0])
    n = ptp.send_data(0x9052, tid, payload)
    print("0x9052 tid=%d cmd sent, data sent %d bytes" % (tid, n))
    try:
        code, params, rtid = ptp.read_resp(timeout=10000)
    except Exception as e:
        print("0x9052 read response failed: %r" % (e,))
        return 4
    print("0x9052 -> %s tid=%d (resp tid=%d) params=%s"
          % (rname(code), tid, rtid, [hex(p) for p in params]))
    print("RESULT:", "SUCCESS" if code == 0x2001 else "FAILED")

    # probe boot-flag related device properties (read only)
    for prop, name in [(0xD1A1, "BootConfig"), (0xD1A2, "BootFlag"), (0xD1A3, "BootDisk"), (0xD1A4, "ScriptMode")]:
        try:
            t = ptp.send_cmd(0x1015, [prop])  # GetDevicePropValue
            data = None
            try:
                typ, dcode, dtid, dparams, payload = ptp._read_container(timeout=4000)
                if typ == 2:
                    data = payload
                    typ2, dcode2, dtid2, dparams2, payload2 = ptp._read_container(timeout=4000)
                    print("  prop %s (%04X) data=%s resp=%s" % (name, prop, data.hex() if data is not None else None, rname(dcode2) if typ2 == 3 else typ2))
                else:
                    print("  prop %s (%04X) -> %s params=%s" % (name, prop, rname(dcode), [hex(p) for p in dparams]))
            except Exception as e:
                print("  prop %s (%04X) read err: %r" % (name, prop, e))
        except Exception as e:
            print("  prop %s send err: %r" % (name, e))
    return 0 if code == 0x2001 else 1


if __name__ == "__main__":
    sys.exit(main())

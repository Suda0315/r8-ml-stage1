import sys, os, time
base=r"C:/Users/Suda/WorkBuddy/2026-12-29-12-15-27/.tools/pylibs"
for p in [base, base+r"/win32", base+r"/win32/lib", base+r"/pythonwin", base+r"/pywin32_system32"]:
    if p not in sys.path: sys.path.insert(0,p)
os.add_dll_directory(base+r"/pywin32_system32")
from pywinauto import Application

def conn():
    app = Application(backend="win32").connect(title_re=".*Zadig.*")
    return app.window(title_re=".*Zadig.*")

if __name__ == "__main__":
    w = conn()
    m = w.menu()
    for it in m.items():
        print("TOP:", it.text())
        for sub in it.items():
            print("   SUB:", sub.text())

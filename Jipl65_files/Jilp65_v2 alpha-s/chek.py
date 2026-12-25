import sys, os, traceback

print("Python:", sys.version)
print("Executable:", sys.executable)
print("CWD:", os.getcwd())
print()

try:
    import PyQt6
    print("PyQt6: OK")
except Exception as e:
    print("PyQt6: FAIL -", e)

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    print("PyQt6-WebEngine: OK")
except Exception as e:
    print("PyQt6-WebEngine: FAIL -", e)

print()
for fn in ["main.py", "installer.py"]:
    p = os.path.join(os.getcwd(), fn)
    print(fn, "exists:", os.path.exists(p), "size:", os.path.getsize(p) if os.path.exists(p) else 0)

print()
print("Импорт main...")
try:
    import main
    print("main: OK")
except Exception:
    traceback.print_exc()

print()
print("Импорт installer...")
try:
    import installer
    print("installer: OK")
except Exception:
    traceback.print_exc()
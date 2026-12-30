"""Stand-ins for the parts of Windows the app touches: the registry (winreg), the names of running copies, the dialogs."""
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

import sololuck_miner as m

ADDR = "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"        # BIP173's own example
RUN, OFF = m.RUN_KEY, m.RUN_OFF_KEY
take_name, name_taken = m.take_name, m.name_taken           # the real ones: Window puts stand-ins in their place
init_engine, resolve_engine = m.MinerApp._init_engine, m.MinerApp._resolve_start_engine      # these too
HOME = "C:\\Users\\me\\Downloads\\"


def shares(n):
    return "[2026-12-29 18:00:00] %d Accepted %d S0 R0 B0, 0.512 sec (20ms)" % (n, n)


class Registry(types.ModuleType):
    """winreg as far as the app uses it: keys that are not there, values that are not there, a PC that forbids writing."""
    HKEY_CURRENT_USER, REG_SZ, REG_EXPAND_SZ = "HKCU", 1, 2

    def __init__(self):
        super().__init__("winreg")
        self.keys, self.refuse = {RUN: {}}, False

    class Key:
        def __init__(self, values): self.values = values
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def OpenKey(self, root, path):
        assert root == "HKCU"
        if path not in self.keys:
            raise FileNotFoundError(path)
        return self.Key(self.keys[path])

    def CreateKey(self, root, path):
        assert root == "HKCU"
        if self.refuse:
            raise PermissionError("policy")
        return self.Key(self.keys.setdefault(path, {}))

    def SetValueEx(self, k, name, zero, kind, value):
        assert zero == 0
        k.values[name] = (value, kind)

    def DeleteValue(self, k, name):
        if name not in k.values:
            raise FileNotFoundError(name)
        del k.values[name]

    def QueryValueEx(self, k, name):
        if name not in k.values:
            raise FileNotFoundError(name)
        return k.values[name]


def as_windows_reads_it(line):
    """The first two arguments of a command line, by the rule Windows has for quotes."""
    assert line.startswith('"') and line.count('"') == 2, line
    path, rest = line[1:].split('"')
    return path, rest.split()


class Window(unittest.TestCase):
    """The real window of the app on a hidden screen, as the .exe on a Windows PC would open it."""

    def setUp(self):
        self.reg, self.asked, self.told, self.answer = Registry(), [], [], True
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.cfg = os.path.join(self.dir.name, "sololuck_miner.cfg")
        self.running = set()                       # the names other copies hold
        self.engine = os.path.join(self.dir.name, "cpuminer-sse2.exe")
        open(self.engine, "w").close()
        self.exe(HOME + "SoloLuckMiner-v1.12.1.exe")
        no = lambda *a, **k: None
        for p in (mock.patch.dict(sys.modules, winreg=self.reg), mock.patch.object(m, "autostart_possible", lambda: True),
                  mock.patch.object(sys, "argv", ["SoloLuckMiner.exe"]), mock.patch.object(m, "APP_CFG_PATH", self.cfg),
                  mock.patch.object(m, "app_dir", lambda: self.dir.name),
                  mock.patch.object(m, "chain_cfg_path", lambda k: os.path.join(self.dir.name, "sololuck_miner_%s.cfg" % k)),
                  mock.patch.object(m.MinerApp, "_init_engine", no), mock.patch.object(m.MinerApp, "_check_update", no),
                  mock.patch.object(m.MinerApp, "_pump", no), mock.patch.object(m.MinerApp, "_resolve_start_engine", lambda s: self.engine),
                  mock.patch.object(m, "take_name", self.running_take), mock.patch.object(m, "name_taken", lambda who: who in self.running),
                  mock.patch.object(m.messagebox, "askyesno", self.ask), mock.patch.object(m.messagebox, "showinfo", lambda *a, **k: self.told.append(a[1])),
                  mock.patch.object(m.messagebox, "showerror", lambda *a, **k: self.told.append(a[1])),
                  mock.patch.object(m.messagebox, "askretrycancel", lambda *a, **k: self.told.append(a[1]))):
            p.start()
            self.addCleanup(p.stop)
        self.taken = []

    def running_take(self, who):
        self.taken.append(who)

    def exe(self, path):
        """Which file is running: the same as starting that .exe."""
        p = mock.patch.object(sys, "executable", path)
        p.start()
        self.addCleanup(p.stop)

    def windows_starts_it(self):
        sys.argv.append("--autostart")

    def ask(self, *a, **k):
        self.asked.append(a[1])
        return self.answer() if callable(self.answer) else self.answer

    def open(self):
        """The app starts. One that was open is closed first, as on a PC."""
        if getattr(self, "now", None):
            self.close(self.now)
        root = self.now = m.tk.Tk()
        root.report_callback_exception = lambda *a: None      # what a cut-off question leaves behind
        self.addCleanup(lambda: self.close(root))
        app = m.MinerApp(root)
        root.update()
        return app

    @staticmethod
    def close(root):
        try:
            root.destroy()
        except m.tk.TclError:
            pass

    def share(self, app, n=1):
        app._handle_line(shares(n))
        app.root.update()

    def line(self):
        return self.reg.keys[RUN].get("SoloLuckMiner", (None, None))[0]

    def saved(self):
        with open(self.cfg) as f:
            return json.load(f)

    def save(self, **what):
        with open(self.cfg, "w") as f:
            json.dump(what, f)

    def log(self, app):
        return app.log.get("1.0", "end")

    def box(self, app):
        def walk(w):
            for c in w.winfo_children():
                yield c
                yield from walk(c)
        return [w for w in walk(app.root) if w.winfo_class() == "Checkbutton"]

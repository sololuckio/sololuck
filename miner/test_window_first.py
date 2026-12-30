"""The first minute (1.12.1): nothing is fetched and Windows asks nothing before somebody has typed an address and pressed Start; then the app says first what Windows is about to ask."""
import os
import unittest
from unittest import mock

import sololuck_miner as m
import winstub
from winstub import ADDR, Window

BEST, BASE = "cpuminer-avx2.exe", "cpuminer-sse2.exe"


class Now:
    """A thread that is done before start() comes back."""
    def __init__(self, target=None, args=(), daemon=None): self.go = lambda: target(*args)
    def start(self): self.go()


class FirstStart(Window):
    def setUp(self):
        super().setUp()
        os.remove(self.engine)                                    # a PC that never had the app: no engine
        self.fetched, self.fails, self.listed, self.say, self.here = [], None, False, True, None
        for p in (mock.patch.object(m.MinerApp, "_init_engine", winstub.init_engine), mock.patch.object(m.MinerApp, "_resolve_start_engine", winstub.resolve_engine),
                  mock.patch.object(m.threading, "Thread", Now), mock.patch.object(m, "find_user_miner", lambda: None), mock.patch.object(m, "find_local_engine", lambda: self.here),
                  mock.patch.object(m, "preferred_builds", lambda: [BEST, BASE]), mock.patch.object(m, "verify_engine_file", lambda p: True),
                  mock.patch.object(m, "download_engine", self.fetch), mock.patch.object(m, "av_exclusion_present", self.look), mock.patch.object(m, "_shield_engine_folder", self.rule),
                  mock.patch.object(m, "add_av_exclusion", lambda: self.fail("Windows asked outside of the download"))):
            p.start()
            self.addCleanup(p.stop)

    def look(self, timeout=15):
        self.patience = timeout                                   # the window asks too when it opens, that one may give up early
        return self.listed

    def rule(self, report, look=True):
        self.assertFalse(look, "it looked a moment ago: the question follows our words at once")
        self.ruled = True

    def fetch(self, report=lambda s: None, shield=True):
        """What the download was given: True = the rule just before it, False = none, "itself" = left to the download."""
        self.fetched.append("itself" if shield else getattr(self, "ruled", False))
        self.ruled = False
        if self.fails:
            raise self.fails
        d = m.engine_dir()
        self.here = os.path.join(d, BEST)
        open(self.here, "w").close()
        return self.here

    def app(self, addr=ADDR):
        a = self.open()
        self.boxes = []
        a._ask_shield = lambda: (self.boxes.append(1), self.say)[1]
        a.addr_var.set(addr)
        self.drain(a)
        return a

    def drain(self, a):
        """What the window's own clock does: one message after the other, and what they put off."""
        for _ in range(20):
            while not a.q.empty():
                a._handle_event(a.q.get_nowait())
            a.root.update()

    def press(self, a):
        """Start, until nothing moves any more. The command line of the engine, or None."""
        with mock.patch.object(m.subprocess, "Popen") as run:
            a.start()
            self.drain(a)
        cmd = run.call_args[0][0] if run.called else None
        self.assertLessEqual(run.call_count, 1)
        a.proc = None
        return cmd

    def test_01_opening_it_asks_nothing_and_fetches_nothing(self):
        a = self.app()
        self.assertEqual((self.fetched, self.boxes, self.told, self.asked), ([], [], [], []))
        self.assertEqual(a.engine_lbl.cget("text"), "Engine: comes with your first Start (one time, about 18 MB)")
        self.assertEqual(a.start_btn.cget("state"), "normal")

    def test_02_a_wrong_address_comes_first(self):
        a = self.app("not an address")
        self.assertIsNone(self.press(a))
        self.assertIn("not a valid Bitcoin address", self.told[0])
        self.assertEqual((self.fetched, self.boxes), ([], []))

    def test_03_continue_lets_windows_ask_then_it_mines_by_itself(self):
        a = self.app()
        cmd = self.press(a)
        self.assertEqual((self.boxes, self.fetched), ([1], [True]), "one box, and the download with the rule before it")
        self.assertGreaterEqual(self.patience, 60, "an old PC needs longer than 15 seconds for its first PowerShell")
        self.assertEqual(cmd[0], self.here)
        self.assertEqual(cmd[cmd.index("-u") + 1], ADDR + ".pc")
        self.assertEqual(self.told, [])

    def test_04_without_it_the_engine_comes_without_the_rule(self):
        self.say = False
        a = self.app()
        self.assertIsNotNone(self.press(a))
        self.assertEqual((self.boxes, self.fetched), ([1], [False]))

    def test_05_closing_the_box_is_as_if_start_had_not_been_pressed(self):
        self.say = None
        a = self.app()
        self.assertIsNone(self.press(a))
        self.assertEqual((self.fetched, a.start_btn.cget("state"), self.told), ([], "normal", []))
        self.assertIn("stopped", a.status_lbl.cget("text"))
        self.say = True
        self.assertIsNotNone(self.press(a), "the next Start asks again")
        self.assertEqual((len(self.boxes), self.fetched), (2, [True]))

    def test_06_nothing_to_ask_no_box(self):
        for listed, day in ((True, ""), (None, ""), (False, "2026-12-30")):       # the rule can be seen; no Defender on this PC; the app noted a yes
            with self.subTest(listed=listed, day=day), mock.patch.object(m, "shield_day", lambda: day):
                self.here, self.listed, self.fetched = None, listed, []
                a = self.app()
                self.assertIsNotNone(self.press(a))
                self.assertEqual((self.boxes, self.fetched), ([], [False]), "no prompt out of nowhere either")

    def test_07_a_failed_download_says_so_and_start_offers_it_again(self):
        self.fails = OSError("no net")
        a = self.app()
        self.assertIsNone(self.press(a))
        self.assertEqual((a.start_btn.cget("state"), len(self.told)), ("normal", 1))
        self.assertIn("Retry the download now?", self.told[0])
        self.fails = None
        with mock.patch.object(m.messagebox, "askretrycancel", lambda *a, **k: True):
            self.assertIsNotNone(self.press(a))
        self.assertEqual((self.fetched, len(self.boxes)), ([True, True], 2))

    def test_08_an_engine_that_is_there_mines_at_once(self):
        os.makedirs(os.path.join(self.dir.name, m.ENGINE_DIR_NAME), exist_ok=True)
        self.here = os.path.join(self.dir.name, m.ENGINE_DIR_NAME, BEST)
        open(self.here, "w").close()
        a = self.app()                                            # an update of 1.12.0
        self.assertTrue(a.engine_ready)
        self.assertEqual(self.press(a)[0], self.here)
        self.assertEqual((self.fetched, self.boxes), ([], []))

    def test_09_defender_took_the_fast_one_nothing_before_start(self):
        os.makedirs(os.path.join(self.dir.name, m.ENGINE_DIR_NAME), exist_ok=True)
        slow = self.here = os.path.join(self.dir.name, m.ENGINE_DIR_NAME, BASE)
        open(slow, "w").close()
        a = self.app()
        self.assertEqual((self.fetched, self.boxes, a.engine_ready), ([], [], True))
        self.assertEqual(os.path.basename(self.press(a)[0]), BEST)
        self.assertEqual((self.fetched, self.boxes), ([True], [1]))
        self.here, self.fails, self.fetched = slow, OSError("no net"), []
        os.remove(os.path.join(self.dir.name, m.ENGINE_DIR_NAME, BEST))
        a = self.app()
        self.assertEqual(self.press(a)[0], slow, "no net: the slow one is better than none")

    def test_10_started_by_windows_it_fetches_at_once_and_asks_nothing(self):
        self.windows_starts_it()
        a = self.app()
        self.assertEqual((self.fetched, self.boxes, a.engine_ready), (["itself"], [], True))       # and there it asks nothing: test_22

    def test_11_an_update_does_not_cut_in_while_the_engine_comes(self):
        a = self.app()
        a._update_info = {"version": "1.13.0"}
        a._start_after, a._apply_update = True, lambda: self.fail("the app would close under the user's hands")
        a._handle_event(("__UPDREADY__", "x.exe"))
        a._start_after, done = False, []
        a._apply_update = lambda: done.append(1)
        a._handle_event(("__UPDREADY__", "x.exe"))
        self.assertEqual(done, [1])


class Box(Window):
    """The box itself: what stands in it, and what each way out of it says."""
    def answer_of(self, do):
        a = self.open()
        seen = {}

        def act():
            d = next(w for w in a.root.winfo_children() if isinstance(w, m.tk.Toplevel))
            seen["text"] = "\n".join(self.texts(d))
            seen["fits"] = d.winfo_reqwidth() <= 620
            do(d)
        a.root.after(60, act)
        a.root.after(8000, a.root.destroy)         # a screen that takes no keys must not wait for ever
        got = m.MinerApp._ask_shield(a)
        self.assertEqual([w for w in a.root.winfo_children() if isinstance(w, m.tk.Toplevel)], [], "the box is gone")
        return got, seen

    def texts(self, w):
        for c in w.winfo_children():
            if isinstance(c, (m.tk.Label, m.tk.Button)):
                yield c.cget("text")
            yield from self.texts(c)

    def button(self, d, text):
        def walk(w):
            for c in w.winfo_children():
                if isinstance(c, m.tk.Button) and c.cget("text") == text:
                    return c
                r = walk(c)
                if r:
                    return r
        return walk(d)

    def test_20_every_way_out(self):
        for name, do, want in (("Continue", lambda d: self.button(d, "Continue").invoke(), True), ("Without it", lambda d: self.button(d, "Without it").invoke(), False),
                               ("Escape", lambda d: d.event_generate("<Escape>"), None), ("the cross", lambda d: d.tk.call(d.protocol("WM_DELETE_WINDOW")), None)):
            if name == "Escape" and os.name == "nt":
                continue                  # an invisible session on Windows gives no window the keys
            with self.subTest(name):
                got, seen = self.answer_of(lambda d: (d.focus_force(), d.update(), do(d)))
                self.assertIs(got, want)
        for w in ("One question from Windows", "Windows PowerShell", "this one folder", "sololuck.io/miner", "You can also go on without it"):
            self.assertIn(w, seen["text"])
        self.assertTrue(seen["fits"])


class Download(unittest.TestCase):
    def test_30_the_rule_goes_before_the_download_or_not_at_all(self):
        for shield, calls in ((True, 1), (False, 0)):
            with mock.patch.object(m, "_shield_engine_folder") as rule, mock.patch.object(m, "_http_get", side_effect=OSError("stop here")):
                self.assertRaises(OSError, m.download_engine, lambda s: None, shield)
                self.assertEqual(rule.call_count, calls)


if __name__ == "__main__":
    unittest.main()

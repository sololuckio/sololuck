"""The start with Windows: the question, the line in the start-up list, what Windows starts, two copies.      bash run.sh"""
import base64
import ctypes
import os
import sys
import time
import types
import unittest
from unittest import mock

import sololuck_miner as m
import winstub
from winstub import ADDR, HOME, OFF, RUN, Window, as_windows_reads_it


class Question(Window):
    def test_01_asked_once_after_the_first_share(self):
        app = self.open()
        for line in ("Stratum difficulty set to 0.0005", "[2026-12-29 17:59:00] 1 A0 S0 Rejected 1 B0, 0.5 sec (20ms)"):
            app._handle_line(line)
            app.root.update()
        self.assertEqual(self.asked, [], "nothing before the first accepted share")
        self.share(app)
        self.assertEqual(len(self.asked), 1)
        for words in ("25% now", "costs some electricity and pays nothing unless this PC finds a block", "take the tick out"):
            self.assertIn(words, self.asked[0])
        self.assertEqual(as_windows_reads_it(self.line()), (HOME + "SoloLuckMiner-v1.12.0.exe", ["--autostart"]))
        self.assertEqual(self.reg.keys[RUN]["SoloLuckMiner"][1], self.reg.REG_SZ, "a % in the path is a letter, not a variable")
        self.assertEqual(app.auto_var.get(), 1)
        self.share(app, 2)
        self.share(self.open())
        self.assertEqual(len(self.asked), 1, "never again after an answer")

    def test_02_a_no_changes_nothing_and_is_kept(self):
        self.answer = False
        self.share(self.open())
        self.assertEqual((len(self.asked), self.line(), self.saved()["asked_autostart"]), (1, None, True))
        self.share(self.open())
        self.assertEqual(len(self.asked), 1)

    def test_03_no_answer_is_no_answer(self):
        """The PC goes off while the question stands there: the next run may ask, this one does not ask twice."""
        def cut_off():
            raise RuntimeError("the PC goes off")
        self.answer = cut_off
        app = self.open()
        self.share(app)
        self.assertEqual((len(self.asked), self.saved()["asked_autostart"], self.line()), (1, False, None))
        self.answer = False
        self.share(app, 2)
        self.assertEqual(len(self.asked), 1, "once per run")
        self.share(self.open())
        self.assertEqual((len(self.asked), self.saved()["asked_autostart"]), (2, True))

    def test_04_never_when_windows_started_it(self):
        self.windows_starts_it()
        self.share(self.open())
        self.assertEqual((self.asked, self.line()), ([], None))

    def test_05_coming_from_1_11_5_is_asked_once_too(self):
        self.save(chain="btc", cpu_pct=60)                       # what 1.11.5 leaves behind
        app = self.open()
        self.assertEqual(self.asked, [], "the update itself asks nothing")
        self.share(app)
        self.assertEqual((len(self.asked), self.saved()), (1, {"chain": "btc", "cpu_pct": 60, "asked_autostart": True}))
        self.assertIn("60% now", self.asked[0])
        self.share(self.open())
        self.assertEqual(len(self.asked), 1)

    def test_06_settings_that_cannot_be_kept_are_no_reason_to_ask_at_every_start(self):
        with mock.patch.object(m, "APP_CFG_PATH", os.path.join(self.dir.name, "not", "there", "x.cfg")):
            app = self.open()
            self.share(app)
            self.assertEqual(self.asked, [])
            self.box(app)[0].invoke()                            # the tick still works
        self.assertIsNotNone(self.line())

    def test_07_the_tick_is_an_answer_too(self):
        app = self.open()
        box, = self.box(app)
        box.invoke()
        self.assertIsNotNone(self.line())
        box.invoke()
        self.assertEqual((self.line(), app.auto_var.get()), (None, 0))
        self.share(app)
        self.share(self.open())
        self.assertEqual(self.asked, [])

    def test_08_already_on_is_not_asked(self):
        self.reg.keys[RUN]["SoloLuckMiner"] = ('"%sSoloLuckMiner-v1.12.0.exe" --autostart' % HOME, 1)
        app = self.open()
        self.share(app)
        self.assertEqual((self.asked, self.saved()["asked_autostart"]), ([], True))
        self.box(app)[0].invoke()                                # taken out again
        self.share(self.open())
        self.assertEqual((self.asked, self.line()), ([], None))

    def test_09_from_source_or_on_another_system_there_is_no_question_and_no_box(self):
        with mock.patch.object(m, "autostart_possible", lambda: False):
            app = self.open()
            self.assertEqual(self.box(app), [])
            self.share(app)
        self.assertEqual((self.asked, self.line()), ([], None))


class Line(Window):
    def test_10_the_line_follows_the_updates(self):
        """1.12.0 says yes; 1.12.1 and 1.13.0 come as new files with new names; the old ones are deleted afterwards."""
        app = self.open()
        self.box(app)[0].invoke()
        for new in ("SoloLuckMiner-v1.12.1.exe", "SoloLuckMiner-v1.13.0.exe"):
            app._update_path = os.path.join(self.dir.name, new)
            with mock.patch.object(m.subprocess, "Popen") as run:
                app._apply_update()
            started, = [c[0][0] for c in run.call_args_list]
            self.assertEqual(started, [os.path.join(self.dir.name, new)], "opened by the user: no flag")
            self.exe(started[0])                                 # the new file runs
            app = self.open()
            self.assertEqual(as_windows_reads_it(self.line()), (started[0], ["--autostart"]))
            self.assertEqual(app.auto_var.get(), 1)

    def test_11_an_update_while_windows_started_it_keeps_mining(self):
        self.windows_starts_it()
        app = self.open()
        app._update_path = HOME + "SoloLuckMiner-v1.12.1.exe"
        with mock.patch.object(m.subprocess, "Popen") as run:
            app._apply_update()
        self.assertEqual(run.call_args[0][0], [HOME + "SoloLuckMiner-v1.12.1.exe", "--autostart"])

    def test_12_a_moved_file_is_found_again_when_it_is_opened(self):
        self.reg.keys[RUN]["SoloLuckMiner"] = ('"D:\\gone\\SoloLuckMiner-v1.12.0.exe" --autostart', 1)
        self.exe("E:\\new place\\SoloLuckMiner-v1.12.0.exe")
        self.assertEqual(self.open().auto_var.get(), 1)
        self.assertEqual(as_windows_reads_it(self.line())[0], "E:\\new place\\SoloLuckMiner-v1.12.0.exe")

    def test_13_a_no_is_not_turned_into_a_yes_by_an_update(self):
        self.answer = False
        self.share(self.open())
        self.exe(HOME + "SoloLuckMiner-v1.12.1.exe")
        self.assertEqual((self.open().auto_var.get(), self.line()), (0, None))

    def test_14_spaces_and_letters_of_other_languages(self):
        for path in ("C:\\Users\\José Núñez\\Мои загрузки\\SoloLuckMiner-v1.12.0.exe", "C:\\Users\\王小明\\下載 (2)\\SoloLuckMiner-v1.12.0.exe",
                     "C:\\Users\\O'Brien & Söhne\\100% ^x\\SoloLuckMiner-v1.12.0.exe"):
            self.exe(path)
            self.assertTrue(m.set_autostart(True))
            self.assertEqual(as_windows_reads_it(self.line()), (path, ["--autostart"]))

    def test_15_a_line_too_long_for_windows_is_not_promised(self):
        fits = "C:\\" + "a" * (260 - 3 - 4 - len('"" --autostart')) + ".exe"
        self.exe(fits)
        self.assertEqual((m.set_autostart(True), len(self.line())), (True, 260))
        self.assertFalse(m.set_autostart(False))
        self.exe(fits[:-4] + "b.exe")
        app = self.open()
        self.box(app)[0].invoke()
        self.assertEqual((self.line(), app.auto_var.get()), (None, 0))
        self.assertIn("Windows did not accept that. The start with Windows stays off.", self.log(app))

    def test_16_a_pc_that_forbids_it_shows_no_yes(self):
        self.reg.refuse = True
        app = self.open()
        self.share(app)
        self.assertEqual((self.line(), app.auto_var.get(), len(self.asked)), (None, 0, 1))
        self.assertIn("stays off", self.log(app))
        self.share(self.open())
        self.assertEqual(len(self.asked), 1)

    def test_17_switched_off_in_task_manager_shows_as_off_and_a_new_tick_switches_it_on(self):
        app = self.open()
        self.box(app)[0].invoke()
        self.reg.keys[OFF] = {"SoloLuckMiner": (bytes([3, 0, 0, 0] + [7] * 8), 3)}
        before = self.line()
        self.exe(HOME + "SoloLuckMiner-v1.12.1.exe")
        app = self.open()
        self.assertEqual((app.auto_var.get(), self.line()), (0, before), "the app does not undo what the user did there")
        self.box(app)[0].invoke()
        self.assertEqual((app.auto_var.get(), self.reg.keys[OFF]), (1, {}))
        self.reg.keys[OFF]["SoloLuckMiner"] = (bytes([2] + [0] * 11), 3)
        self.assertTrue(m.autostart_on(), "an even first byte: on")

    def test_18_without_windows_there_is_no_list(self):
        with mock.patch.dict(sys.modules, winreg=None):
            self.assertEqual((m.autostart_on(), m.set_autostart(True)), (False, False))
        self.reg.keys.pop(RUN)
        self.assertFalse(m.autostart_on())


class StartedByWindows(Window):
    def setUp(self):
        super().setUp()
        self.windows_starts_it()
        self.reg.keys[RUN]["SoloLuckMiner"] = (m.autostart_line(), self.reg.REG_SZ)      # that is why Windows started it
        self.runs = []

    def go(self, app, **popen):
        app.addr_var.set(ADDR)
        app.engine_ready = True
        with mock.patch.object(m.subprocess, "Popen", **popen) as run:
            app.start_by_windows()
        return run

    def test_19_it_mines_with_what_was_saved(self):
        self.save(chain="btc", cpu_pct=50, asked_autostart=True)
        app = self.open()
        run = self.go(app)
        cmd = run.call_args[0][0]
        self.assertEqual(cmd[cmd.index("-o") + 1:cmd.index("-o") + 4], ["stratum+tcp://sololuck.io:3335", "-u", ADDR + ".pc"])
        self.assertEqual(self.saved()["cpu_pct"], 50)
        self.assertEqual(self.told + self.asked, [])
        app.proc = object()
        with mock.patch.object(m.subprocess, "Popen") as second:
            app.start()                                          # one engine per window, whoever asks for it
        second.assert_not_called()
        app.proc = None

    def test_20_without_an_address_or_an_engine_it_waits_without_a_word(self):
        app, later = self.open(), []
        app.root.after = lambda ms, f=None: later.append((ms, f))
        app.start = lambda **k: self.runs.append(k)
        app.addr_var.set("not an address")
        app.engine_ready = True
        app.start_by_windows()
        self.assertEqual((self.runs, later), ([], []))
        app.addr_var.set(ADDR)
        app.engine_ready = False
        app.start_by_windows()
        for _ in range(30):
            if later:
                self.assertEqual(later[0][0], 30000)
                later.pop()[1]()
        self.assertEqual((self.runs, later), ([], []), "ten minutes, then it stops looking")
        app.start_by_windows()
        app.engine_ready = True
        later.pop()[1]()
        self.assertEqual((self.runs, self.told, self.asked), ([{"quiet": True}], [], []))

    def test_21_trouble_goes_to_the_log_not_into_a_dialog(self):
        blocked = OSError(225, "virus")
        blocked.winerror = 225
        app = self.open()
        self.go(app, side_effect=blocked)
        self.assertEqual(self.told, [])
        self.assertIn("The mining engine isn't available.", self.log(app))
        with mock.patch.object(m.subprocess, "Popen", side_effect=blocked):
            app.start()                                          # the Start button, pressed by the user
        self.assertEqual(len(self.told), 1)

    def test_22_no_administrator_prompt_and_no_question_about_an_engine(self):
        with mock.patch.object(m.os, "name", "nt"), mock.patch.object(m, "av_exclusion_present", lambda: False), \
                mock.patch.object(m, "add_av_exclusion") as prompt:
            m._shield_engine_folder()
            prompt.assert_not_called()
            sys.argv.remove("--autostart")
            m._shield_engine_folder()
            prompt.assert_called_once()
        self.windows_starts_it()
        self.assertIs(self.open()._user_engine_choice, False)
        sys.argv.remove("--autostart")
        self.assertIsNone(self.open()._user_engine_choice)

    def test_23_a_retry_after_a_crash_stays_quiet(self):
        app = self.open()
        self.go(app)
        app.proc = None
        with mock.patch.object(m, "engine_dir", lambda: self.dir.name), mock.patch.object(m, "verify_engine_file", lambda p: True), \
                mock.patch.object(app, "start") as again:
            app.engine_path = "cpuminer-avx512.exe"
            self.assertTrue(app._try_sse2_fallback(0xC000001D))
        again.assert_called_once_with(True)

    def test_36_the_user_was_faster(self):
        """In the minute after sign-in the user takes the tick out, or starts and stops by hand. Then nothing starts by itself."""
        app = self.open()
        self.box(app)[0].invoke()
        self.go(app).assert_not_called()
        self.box(app)[0].invoke()
        with mock.patch.object(m.subprocess, "Popen"):
            app.start()
            app.stop()
        self.go(app).assert_not_called()


class TwoCopies(Window):
    def main(self):
        seen = {}
        def loop(root):
            root.update()
            seen.update(root=root, state=root.state(), after=root.tk.splitlist(root.tk.call("after", "info")))
        with mock.patch.object(m.tk.Tk, "mainloop", loop), mock.patch.object(m.MinerApp, "start_by_windows", lambda s: seen.update(went=True)), \
                mock.patch.object(m, "AUTOSTART_WAIT_MS", 1):
            m.main()
            if seen:
                self.addCleanup(self.close, seen["root"])
                seen["root"].after(30, seen["root"].quit)
                m.tk.Misc.mainloop(seen["root"])
        return seen

    def test_24_opened_by_hand(self):
        seen = self.main()
        self.assertEqual((self.taken, seen["state"], seen.get("went"), self.told), (["hand"], "normal", None, []))

    def test_25_started_by_windows(self):
        self.windows_starts_it()
        states = []
        with mock.patch.object(m.tk.Tk, "iconify", lambda r: states.append(r.state())):
            seen = self.main()
        self.assertEqual((self.taken, states, seen.get("went")), (["windows"], ["withdrawn"], True))

    def test_26_the_second_copy_says_so_and_goes(self):
        self.running = {"windows"}
        self.assertEqual(self.main(), {}, "no window, no mining")
        self.assertEqual(self.taken, [], "and it holds no name the first copy would give way to")
        self.assertIn("already open: Windows started it", self.told[0])

    def test_27_two_copies_opened_by_hand_mine_side_by_side_as_before(self):
        self.running = {"hand"}
        self.assertEqual((self.main()["state"], self.told), ("normal", []))

    def test_28_windows_gives_way_to_a_copy_that_is_open(self):
        self.windows_starts_it()
        app = self.open()
        app.addr_var.set(ADDR)
        app.engine_ready, app.start = True, lambda **k: self.fail("both would mine")
        self.running = {"hand"}
        app.start_by_windows()
        with self.assertRaises(m.tk.TclError):
            app.root.state()                                     # closed

    def test_29_the_names_are_one_pair(self):
        """What take_name() makes is what name_taken() looks for. Windows' own part of it: windows/on_windows.py"""
        made, k = [], types.SimpleNamespace(CreateMutexW=mock.Mock(return_value=77), OpenMutexW=mock.Mock(), CloseHandle=mock.Mock(return_value=1))
        k.CreateMutexW.side_effect = lambda a, own, name: made.append(name) or 77
        k.OpenMutexW.side_effect = lambda access, inherit, name: 78 if name in made else None
        with mock.patch.object(ctypes, "WinDLL", lambda n, **kw: k, create=True), mock.patch.object(ctypes, "get_last_error", lambda: 2, create=True):
            self.assertFalse(winstub.name_taken("hand"))
            winstub.take_name("hand")
            self.assertEqual((winstub.name_taken("hand"), winstub.name_taken("windows")), (True, False))
        k.CloseHandle.assert_called_once_with(78)
        self.assertFalse(winstub.name_taken("hand"), "not Windows: nothing is taken")


class Counted(unittest.TestCase):
    def test_30_the_update_question_says_who_started_it(self):
        urls = []
        with mock.patch.object(m, "_http_get", lambda u, **k: urls.append(u) or {"version": m.APP_VERSION}):
            for argv in (["x.exe"], ["x.exe", "--autostart"]):
                with mock.patch.object(sys, "argv", argv):
                    self.assertIsNone(m.check_for_update())
        self.assertEqual(urls, ["https://sololuck.io/miner-latest.json", "https://sololuck.io/miner-latest.json?by=windows"])

    def test_31_the_selftest_shows_the_line(self):
        with mock.patch.object(sys, "executable", "C:\\a b\\x.exe"):
            self.assertEqual(m.autostart_line(), '"C:\\a b\\x.exe" --autostart')
        with open(m.__file__, encoding="utf-8") as f:
            src = f.read()
        self.assertIn('w("start-up line: %s" % autostart_line())', src)
        self.assertNotIn('open(out, "w").write', src, "a report has to be able to name a folder in any language")

    def test_32_powershell_answers_in_letters_of_any_language(self):
        with mock.patch.object(m.subprocess, "run", return_value=types.SimpleNamespace(stdout="C:\\José\n")) as run:
            self.assertEqual(m._ps_run("(Get-MpPreference).ExclusionPath"), "C:\\José\n")
        self.assertEqual((run.call_args[1]["encoding"], run.call_args[1].get("text")), ("utf-8", None))
        self.assertTrue(run.call_args[0][0][3].startswith("try{[Console]::OutputEncoding="))
        self.assertTrue(run.call_args[0][0][3].endswith("(Get-MpPreference).ExclusionPath"))


class Look(Window):
    """What a real PC showed on 29 December 2026: colour codes in the log, and after a start by Windows a scroll bar and a cut line."""

    def setUp(self):
        super().setUp()
        p = mock.patch.object(m, "av_exclusion_present", lambda: False)      # the longest window: the engine is not shielded yet
        p.start()
        self.addCleanup(p.stop)

    def mining(self, height, hidden=False, letters=None):
        """The window after its first share. Hidden: Windows started it, and the user brings it up later. Letters: their size in %."""
        if getattr(self, "now", None):
            self.close(self.now)
        root = self.now = m.tk.Tk()
        self.addCleanup(self.close, root)
        if letters:
            root.tk.call("tk", "scaling", 96 * letters / 100 / 72)
        if hidden:
            root.withdraw()
        with mock.patch.object(m, "window_geometry", lambda *a: (m.WIN_NATURAL_W, height)):
            app = m.MinerApp(root)
        root.update()
        app._asked_autostart, app._cur_addr = True, ADDR
        self.share(app)
        root.deiconify()
        root.update()
        return app

    def cut(self, app):
        """The texts that are not wholly there."""
        right = app.canvas.winfo_rootx() + app.canvas.winfo_width()

        def walk(w):
            for c in w.winfo_children():
                if c.winfo_manager():                                        # what is put away on purpose has none
                    yield c
                    yield from walk(c)
        return [c.cget("text")[:30] for c in walk(app.body)
                if c.winfo_class() in ("Label", "Button", "Checkbutton") and c.cget("text")
                and (not c.winfo_ismapped() or c.winfo_width() < c.winfo_reqwidth() or c.winfo_height() < c.winfo_reqheight()
                     or c.winfo_rootx() + c.winfo_width() > right)]

    def test_33_a_few_pixels_too_short_the_log_gives_way(self):
        need = self.mining(2000).body.winfo_reqheight()                      # what everything needs with the fonts of this PC
        for hidden in (False, True):
            with self.subTest(hidden_first=hidden):
                app = self.mining(need - 20, hidden)
                self.assertEqual((app._vbar_shown, self.cut(app)), (False, []))

    def test_34_a_small_screen_scrolls_and_cuts_nothing(self):
        for hidden in (False, True):
            with self.subTest(hidden_first=hidden):
                app = self.mining(620, hidden)
                self.assertEqual((app._vbar_shown, self.cut(app)), (True, []))

    def test_43_larger_letters_push_nothing_of_the_shield_out(self):
        """125 to 175 % is usual on laptops. Before a yes and after it the line and its button are wholly there."""
        was = self.mining(900).root.tk.call("tk", "scaling")
        for letters in (125, 150, 175):
            for day in ("", "2026-12-29"):
                with self.subTest(letters=letters, day=day), mock.patch.object(m, "shield_day", lambda: day):
                    app = self.mining(900, letters=letters)
                    self.assertTrue(app._vbar_shown and app.av_btn.cget("text"))
                    self.assertEqual([t for t in self.cut(app) if "hield" in t], [])
        app.root.tk.call("tk", "scaling", was)                               # it holds for the whole screen

    def test_35_the_log_shows_words_not_colour_codes(self):
        app = self.open()
        for line in ("[2026-12-29 20:05:57] 3 \x1b[01;32mAccepted 3 \x1b[0mS0 \x1b[0mR0 \x1b[0mB0\x1b[0m, 39.895 sec (7ms)\x1b[0m",
                     "[2026-12-29 20:02:33]\x1b[36m New Work: Block 982169, Tx 13, Netdiff 1.2667e+014, Job 6b2dd1b700006326\x1b[0m",
                     "\x07[2026-12-29 20:06:10] 4 A3 S0 \x1b[31mRejected 1\x1b[0m B0, 0.5 sec (20ms)"):
            app._handle_line(line)
        text = self.log(app)
        self.assertNotRegex(text, r"[\x00-\x08\x0b-\x1f]|\[[0-9;]*m")
        self.assertIn("[2026-12-29 20:05:57] 3 Accepted 3 S0 R0 B0, 39.895 sec (7ms)\n[2026-12-29 20:02:33] New Work: Block 982169", text)
        self.assertEqual((app.accepted, app.rejected), (3, 1))
        self.assertEqual([app.log.tag_names(app.log.search(w, "1.0")) for w in ("Accepted 3", "New Work", "Rejected 1")],
                         [("c_" + m.GREEN[1:],), (), ("c_" + m.RED[1:],)], "the colours the app itself gives a line stay")


class Shield(Window):
    """Windows shows Defender's list of exclusions to administrators only. What the user reads has to be true without it."""
    HIDDEN = "N/A: Must be an administrator to view exclusions"          # a real PC, 29 December 2026, with ordinary rights

    def row(self, app, listing=HIDDEN):
        """The line and its button, as the window shows them after asking Windows. None: Defender does not answer."""
        def ask(command, timeout=15):
            return "" if listing is None else ("ok\n" if "'ok'" in command else "") + listing + "\n"
        with mock.patch.object(m.os, "name", "nt"), mock.patch.object(m, "_ps_run", ask):
            app._refresh_av_ui()
        return app.av_lbl.cget("text"), app.av_btn.cget("text")

    def press(self, app, code):
        """The user presses the button, and Windows' own prompt ends with this code."""
        with mock.patch.object(m.os, "name", "nt"), mock.patch.object(m, "_ps_run", lambda *a, **k: "ok\n" + self.HIDDEN), \
                mock.patch.object(m.subprocess, "run", return_value=types.SimpleNamespace(returncode=code, stdout="")) as run:
            app._on_shield_result(m.add_av_exclusion())
        return run.call_args[0][0][-1]

    def test_37_a_yes_is_kept_although_windows_hides_the_list(self):
        app = self.open()
        for hidden in (self.HIDDEN, "N/V: Nur Administratoren sehen Ausschl\u00fcsse", ""):
            text, button = self.row(app, hidden)
            self.assertTrue(text.endswith("Done already? Once more does no harm."), "it claims neither yes nor no: " + text)
            self.assertEqual(button, "Shield it")
        self.press(app, 77)
        self.assertIn("Shielded \u2713", self.log(app))
        done = ("\U0001f6e1 Shielded from Windows Defender on %s \u2713" % time.strftime("%Y-%m-%d"), "Shield it again")
        self.assertEqual(self.row(app), done)
        app = self.open()
        self.assertEqual(self.row(app), done, "the next start knows it too")
        os.rename(self.dir.name, self.dir.name + "x")                    # the rule names the folder: moved, it is a new one
        try:
            with mock.patch.object(m, "app_dir", lambda: self.dir.name + "x"):
                self.assertEqual(self.row(app)[1], "Shield it")
        finally:
            os.rename(self.dir.name + "x", self.dir.name)

    def test_38_without_a_yes_there_is_no_claim(self):
        app = self.open()
        for code in (1, 0):                                              # declined; an answer that says nothing
            self.press(app, code)
            self.assertIn("Windows did not confirm the exclusion", self.log(app))
            self.assertNotIn("Shielded", self.log(app))
            self.assertEqual(self.row(app)[1], "Shield it")

    def test_39_the_prompt_itself_looks_whether_the_rule_is_there(self):
        outer = self.press(self.open(), 77)
        inner = base64.b64decode(outer.split("'-EncodedCommand','")[1].split("'")[0]).decode("utf-16-le")
        self.assertTrue("-Wait -PassThru" in outer and "exit $p.ExitCode" in outer)
        self.assertIn("(Get-MpPreference).ExclusionPath) -contains '%s'){exit 77}" % os.path.join(self.dir.name, m.ENGINE_DIR_NAME), inner)
        self.assertLess(inner.index("Add-MpPreference -ExclusionPath"), inner.index("{exit 77}"))

    def test_40_a_list_that_can_be_read_counts_and_no_answer_is_no_offer(self):
        app, ours = self.open(), os.path.join(self.dir.name, m.ENGINE_DIR_NAME)
        self.assertEqual(self.row(app, "C:\\Games\n" + ours), ("\U0001f6e1 Mining engine is shielded from antivirus \u2713", ""))
        self.assertEqual(self.row(app, "C:\\Games")[1], "Shield it")
        with mock.patch.object(app.av_frame, "pack_forget") as hide:
            self.row(app, None)                                          # another antivirus: Defender is off and has no list
            hide.assert_called_once()

    def test_41_the_yes_at_the_first_start_shows_at_once(self):
        app = self.open()
        self.row(app)
        app._handle_event(("__ENG__", "cpuminer-avx2.exe", "downloaded"))
        self.assertEqual(app.av_btn.cget("text"), "Shield it")
        with mock.patch.object(m.os, "name", "nt"), mock.patch.object(m.subprocess, "run", return_value=types.SimpleNamespace(returncode=77, stdout="")):
            m.add_av_exclusion()                                         # what the download of the engine does before it
        app._handle_event(("__ENG__", "cpuminer-avx2.exe", "downloaded"))
        self.assertEqual(app.av_btn.cget("text"), "Shield it again")

    def test_42_a_copy_with_more_rights_is_still_a_copy(self):
        """A copy that runs as administrator: Windows may refuse to open its name. Then it is there all the same."""
        for error, there in ((5, True), (2, False)):                     # access denied; no such name
            k = types.SimpleNamespace(OpenMutexW=mock.Mock(return_value=None), CloseHandle=mock.Mock())
            with mock.patch.object(ctypes, "WinDLL", lambda n, **kw: k, create=True), mock.patch.object(ctypes, "get_last_error", lambda: error, create=True):
                self.assertIs(winstub.name_taken("hand"), there)


if __name__ == "__main__":
    unittest.main()

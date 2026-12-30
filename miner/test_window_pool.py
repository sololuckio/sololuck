"""One Bitcoin pool: the second one, closed in October 2026, is gone from the app, its texts and its scripts.      bash run.sh"""
import glob
import os
import re
import unittest
from unittest import mock

import sololuck_miner as m
from winstub import ADDR, Window

HERE = os.path.dirname(os.path.abspath(__file__))


class OnePool(Window):
    def command(self, app):
        app.addr_var.set(ADDR)
        app.engine_ready = True
        with mock.patch.object(m.subprocess, "Popen") as run:
            app.start()
        return run.call_args[0][0]

    def test_01_whoever_used_the_second_pool_lands_on_the_one_there_is(self):
        """1.11.5 never wrote its choice down, so nothing can point at the closed pool. Even a file that names it is passed over."""
        self.save(chain="btc", cpu_pct=25, pool="US", host="us.stratum.sololuck.io", pinned="us.stratum.sololuck.io")
        app = self.open()
        cmd = self.command(app)
        self.assertEqual(cmd[cmd.index("-o") + 1], "stratum+tcp://sololuck.io:3335")
        self.assertEqual(app.pool_lbl.cget("text"), "stratum+tcp://sololuck.io:3335")
        self.assertEqual(app.pool_hint.cget("text"), m.CHAINS["btc"]["hint"])

    def test_02_told_once_and_only_who_comes_from_an_older_version(self):
        words = "SoloLuck's second Bitcoin pool closed in October 2026."
        self.assertNotIn(words, self.log(self.open()), "a new user never had it")
        self.save(chain="btc", cpu_pct=25)
        self.assertIn(words + " The app no longer offers it: Bitcoin mines to sololuck.io.", self.log(self.open()))
        self.assertNotIn(words, self.log(self.open()))
        self.assertEqual(self.saved(), {"chain": "btc", "cpu_pct": 25, "asked_autostart": False}, "telling is not asking")

    def test_03_the_address_and_the_name_of_the_pc_stay(self):
        self.save(chain="btc", cpu_pct=25)
        with open(os.path.join(self.dir.name, "sololuck_miner_btc.cfg"), "w") as f:
            f.write('{"chain": "btc", "addr": "%s", "worker": "attic"}' % ADDR)
        cmd = self.command(self.open())
        self.assertEqual(cmd[cmd.index("-u") + 1], ADDR + ".attic")

    def test_04_bitcoin_cash_is_as_it_was(self):
        app = self.open()
        app.chain_var.set("bch")
        app._on_chain()
        self.assertEqual(app.pool_lbl.cget("text"), "stratum+tcp://bch.sololuck.io:3333")

    def test_05_a_pool_that_does_not_answer_is_tried_again_by_the_engine(self):
        app = self.open()
        self.command(app)
        for _ in range(3):
            app._handle_line("Stratum connection failed: retry after 10 seconds")
        self.assertIn("reconnecting", app.status_lbl.cget("text"))
        self.assertIsNotNone(app.proc, "it stays where it is")
        app.proc = None

    def test_06_no_file_of_the_source_names_it_any_more_or_says_where_machines_stand(self):
        files = [f for f in glob.glob(os.path.join(HERE, "*")) if os.path.isfile(f) and not os.path.basename(f).startswith(("test_", "winstub"))
                 and not f.endswith((".out", ".cfg", ".sh.asc"))]
        self.assertLessEqual({"sololuck_miner.py", "README.md", "gen-miners.py", "build.bat"}, {os.path.basename(f) for f in files})
        for f in files:
            with open(f, encoding="utf-8") as h:
                text = h.read()
            found = re.findall(r"(?i)us\.stratum|\bUS pool|Asia|Phoenix|Jakarta|Singapore|Indonesia|\b(?:two|both|second) (?:Bitcoin )?pools?\b", text)
            if f.endswith("sololuck_miner.py"):
                self.assertEqual(found, ["second Bitcoin pool"], "the one sentence that says it closed")
            else:
                self.assertEqual(found, [], os.path.basename(f))

    def test_07_the_version_stands_everywhere(self):
        self.assertEqual(m.APP_VERSION, "1.12.1")
        self.assertIn("v1.12.1", self.open().root.title())
        for name in ("README.md", "gen-miners.py", "build.bat", "build-run.ps1", "SIGNING.md", "sololuck_miner.py"):
            with open(os.path.join(HERE, name), encoding="utf-8") as f:
                self.assertNotRegex(f.read().replace("settings of 1.11.5 or older", ""), r"1\.11\.5", name)


if __name__ == "__main__":
    unittest.main()

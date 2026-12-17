import shutil
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class HubCLI(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.d = Path(self.td.name)
        (self.d / ".test-copy").touch()
        src = Path(__file__).resolve().parent
        for name in ("hub.py", "seed.json"):
            shutil.copy2(src / name, self.d / name)
        (self.d / "proof.txt").write_text("proof", encoding="utf8")

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(self.d / "hub.py"), *args],
            cwd=self.d, capture_output=True, encoding="utf8", timeout=20,
        )

    def ok(self, *args):
        p = self.run_cli(*args)
        self.assertEqual(p.returncode, 0, (args, p.stdout, p.stderr))
        return p

    def tok(self, *args):
        p = self.ok(*args)
        s = p.stdout.strip()
        self.assertEqual(len(p.stdout.splitlines()), 1, p.stdout)
        self.assertTrue(s.isascii() and s.isdigit(), p.stdout)
        return s

    def bad(self, *args):
        p = self.run_cli(*args)
        self.assertNotEqual(p.returncode, 0, (args, p.stdout, p.stderr))
        return p

    def init(self):
        self.ok("status")

    def test_note_privacy(self):
        self.init()
        ta = self.tok("claim", "04", "Alpha", "--use", "device")
        canary = "CANARY_NOTE_7f3a9c"
        self.ok("note", "04", "Alpha", ta, "--result", canary, "--next", "next step")
        gemini = self.d / "GEMINI.md"
        public = gemini.read_text(encoding="utf8")
        self.assertNotIn(canary, public)
        self.assertIn(canary, (self.d / "HANDOFF.md").read_text(encoding="utf8"))

    def test_parallel_claim_and_wrong_writer(self):
        self.init()
        barrier = threading.Barrier(2)

        def claim(person):
            barrier.wait()
            return self.run_cli("claim", "04", person, "--use", "device")

        with ThreadPoolExecutor(max_workers=2) as pool:
            ps = list(pool.map(claim, ("Alpha", "Beta")))
        wins = [p for p in ps if p.returncode == 0]
        self.assertEqual(len(wins), 1, [(p.returncode, p.stdout, p.stderr) for p in ps])
        winner = "Alpha" if ps[0].returncode == 0 else "Beta"
        loser = "Beta" if winner == "Alpha" else "Alpha"
        self.assertTrue(wins[0].stdout.strip().isascii() and wins[0].stdout.strip().isdigit())
        tl = self.tok("claim", "43", loser)
        self.bad("note", "04", loser, tl, "--result", "x", "--next", "y")

    def test_flash_handoff_and_leave(self):
        self.init()
        ta = self.tok("claim", "04", "Alpha", "--use", "device")
        self.ok("start", "04", "Alpha", ta, "--job", "flash-1", "--kind", "flash",
                "--result", "started", "--next", "continue")
        self.bad("leave", "04", "Alpha", ta, "--result", "x", "--next", "y")
        tb = self.tok("takeover", "04", "Beta", ta, "--result", "handoff",
                      "--evidence", "proof.txt")
        self.assertNotEqual(ta, tb)
        self.bad("leave", "04", "Beta", tb, "--result", "x", "--next", "y")
        self.bad("note", "04", "Alpha", ta, "--result", "x", "--next", "y")
        self.bad("end", "04", "Alpha", ta, "--result", "x", "--next", "y",
                 "--evidence", "proof.txt")
        self.ok("end", "04", "Beta", tb, "--result", "done", "--next", "done",
                "--evidence", "proof.txt")
        self.ok("leave", "04", "Beta", tb, "--result", "bye", "--next", "bye")


    def test_cross_task_lock_and_build(self):
        t = self.tok("claim","04","A","--use","device","build")
        self.bad("claim","43","B","--use","device")
        self.bad("claim","43","B","--use","repo")
        self.bad("claim","43","B","--use","build")
        self.bad("claim","04","B")
        self.ok("claim","43","B")
        self.ok("leave","04","A",t,"--result","paused","--next","resume")
        self.ok("claim","47","C","--use","device")

    def test_restore_and_tamper(self):
        self.init()
        rev = (self.d/"REVISION").read_text()
        (self.d/"CURRENT.md").unlink()
        self.init()
        self.assertEqual(rev,(self.d/"REVISION").read_text())
        self.assertTrue((self.d/"CURRENT.md").is_file())
        tip = self.d/"HISTORY"/"00000001.json"
        tip.write_bytes(tip.read_bytes()+b" ")
        self.bad("status")

    def test_job_and_evidence(self):
        t=self.tok("claim","04","alpha")
        msg=["--result","x","--next","y"]
        self.bad("start","04","alpha",t,"--kind","flash","--job","j1",*msg)
        self.bad("leave","04","alpha",t,"--phase","verified",*msg)
        self.bad("leave","04","alpha",t,"--phase","verified","--evidence","missing",*msg)
        self.ok("start","04","alpha",t,"--kind","review","--job","j1",*msg)
        self.ok("end","04","alpha",t,"--evidence","proof.txt",*msg)
        self.bad("start","04","alpha",t,"--kind","review","--job","j1",*msg)
        self.ok("leave","04","alpha",t,"--phase","verified","--evidence","proof.txt",*msg)
        self.bad("claim","04","B")
        for file in ("ACTIVE-JOBS","DEVICE","LOCKS"):
            doc=json.loads((self.d/(file+".json")).read_bytes())
            self.assertEqual(str(doc["rev"]), (self.d/"REVISION").read_text().split()[0])

if __name__ == "__main__":
    unittest.main()

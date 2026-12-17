"""TB371FC GitHub incremental auto-sync (stdlib only).

Scans local sources, copies changed files (redacted for text, incl. UTF-16)
into this archive repo, refreshes CSV manifests, snapshots uncommitted
worktree diffs, then commits+pushes archive repo and pushes source branches.

Sources:
- D:/TB371FC-Project            -> archive-20261216/project/
- D:/capture (text-like files)  -> archive-20261216/capture-text/
- D:/capture/TB371FC-20261216-OpenCode (.ko/.so/.candidate) -> candidates-20261216/
- key images -> archive-20261216/images/ (see SPECS below)
Secrets never enter the repo: text is redacted before writing; files over
limits are registered in manifests instead of being committed.

Usage:
  python sync_archive.py [--dry-run] [--upload-releases] [--no-push]
State: <repo>/.git/tb371fc-sync-state.json  (local only, not committed)
Log:   <repo>/.git/tb371fc-sync.log (local, never feeds the next commit)
"""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import tempfile
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ARCH = REPO / "archive-20261216"
MANIFESTS = ARCH / "manifests"
PROJECT_SRC = Path(r"D:\TB371FC-Project")
CAPTURE_SRC = Path(r"D:\capture")
OPENCODE_SRC = CAPTURE_SRC / "TB371FC-20261216-OpenCode"
CENTRAL_SRC = Path(os.environ.get("TB371FC_CENTRAL", r"D:\TB371FC-Kernel-Evolution"))
ARCHIVE_REMOTE = "https://github.com/Qinyibo/TB371FC-A17-ACK-Archive-20261216.git"
STATE_FILE = REPO / ".git" / "tb371fc-sync-state.json"
TEXT_MAX = 95 * 1024 * 1024
NOEXT_MAX = 5 * 1024 * 1024
GIT_MAX = 100 * 1024 * 1024
PNG_TOPDIRS = {"TB371FC-20261216-OpenCode", "TB371FC-20261216-Gemini-Review"}
TEXT_EXTS = {
    ".txt", ".log", ".md", ".xml", ".csv", ".tsv", ".sh", ".json", ".patch",
    ".diff", ".py", ".ps1", ".dts", ".c", ".h", ".ini", ".cfg", ".conf",
    ".properties", ".yaml", ".yml", ".toml", ".mk", ".rc", ".bat", ".cmd",
    ".html", ".htm", ".sha256", ".out", ".orig", ".sums", ".result",
    ".lst", ".cnf", ".defconfig", ".config",
}
CANDIDATE_EXTS = {".ko", ".so", ".candidate"}
RESERVED_NAMES = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}

def remap_rel(rel: Path) -> Path:
    """Windows reserved device names (aux/con/...) cannot be opened by git;
    remap such path components in the archive copy (aux -> aux-files)."""
    parts = []
    for i, part in enumerate(rel.parts):
        if part.split(".")[0].lower() in RESERVED_NAMES:
            if i == len(rel.parts) - 1 and "." in part:
                stem, rest = part.split(".", 1)
                parts.append(f"{stem}-files.{rest}")
            else:
                parts.append(part + "-files")
        else:
            parts.append(part)
    return Path(*parts) if parts else rel
_SERIAL = "".join(map(chr, [72, 65, 49, 87, 48, 74, 65, 51]))  # device serial (char-built; literal must not enter repo)
PATTERNS = [
    ("device_serial", re.compile(re.escape(_SERIAL)), "TB371FC-UNIT-A"),
    ("lan_ipv4", re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"), "<LAN-IP>"),
    ("mac_addr", re.compile(r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b"), "<MAC>"),
    ("host_path_win", re.compile(r"[A-Za-z]:[/\\]Users[/\\][^/\\\s\"']+"), "<HOST-HOME>"),
    ("host_path_unix", re.compile(r"[/]Users/(?!<HOSTUSER>)[^/\s\"']+"), "/Users/<HOSTUSER>"),
    ("host_path_home", re.compile(r"[/]home/(?!<HOSTUSER>)[^/\s\"']+"), "/home/<HOSTUSER>"),
    ("email", re.compile(r"[\w.+-]+@[A-Za-z][A-Za-z0-9-]*\.[A-Za-z]{2,}\b"), "<EMAIL>"),
    ("secret_token", re.compile(r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})"), "<REDACTED-SECRET>"),
    ("secret_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "<REDACTED-KEY>"),
]
IMAGE_SPECS = [
    (OPENCODE_SRC / "04-qmp" / "boot-qmp01" / "boot-qmp01.img", "boot-qmp01/boot-qmp01.img", "QMP01", "verified-current-boot_a"),
    (OPENCODE_SRC / "01-usb" / "boot-lpm02" / "boot-lpm02.img", "boot-lpm02/boot-lpm02.img", "LPM02", "candidate-not-flashed"),
    (CAPTURE_SRC / "TB371FC-20261207-TWRP-STAGED" / "dtbo_a.img", "twrp-staged/dtbo_a.img", "TWRP-STAGED", "staged-dtbo_a"),
    (CAPTURE_SRC / "TB371FC-20261215-P0" / "Night-1216-0237" / "Recheck" / "Kbd" / "boot-kb01.img", "boot-kb01/boot-kb01.img", "KB01", "rollback-baseline-boot_a"),
]
RELEASE_SPECS = [
    ("vendor-pno01.img", CAPTURE_SRC / "TB371FC-20261215-P0" / "Night-1216-0237" / "Recheck" / "PNO" / "vendor-pno01.img", "PNO01 verified-current-vendor_a"),
    ("vendor-chg02.img", OPENCODE_SRC / "09-charger" / "candidate" / "vendor-chg02.img", "CHG02 candidate-not-flashed (#09)"),
    ("system-media32.img", OPENCODE_SRC / "MEDIA32" / "system-media32.img", "MEDIA32 verified-current-system_a"),
    ("system-rc9.raw", CAPTURE_SRC / "TB371FC-20261210-A17-RC9" / "system.raw", "RC9 rollback baseline (raw)"),
    ("system-rc9-sparse.img", CAPTURE_SRC / "TB371FC-20261210-A17-RC9" / "system.img", "RC9 rollback baseline (sparse)"),
    ("vendor_a_labeled-rc9.raw", CAPTURE_SRC / "TB371FC-20261210-A17-RC9" / "vendor_a_labeled.raw", "RC9 vendor_a_labeled raw (rollback reference)"),
    ("boot_a-twrp-staged.img", CAPTURE_SRC / "TB371FC-20261207-TWRP-STAGED" / "boot_a.img", "TWRP staged boot_a (rollback reference)"),
    ("vendor_a-twrp-staged.raw", CAPTURE_SRC / "TB371FC-20261207-TWRP-STAGED" / "vendor_a.raw", "TWRP staged vendor_a raw (rollback reference)"),
]

def now_str():
    return datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S +08:00")

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def redact(data: bytes, counts: dict) -> bytes:
    # The host kmsg collector interleaves plain ASCII connection markers
    # with UTF-16LE records. Decode records strictly before matching secrets.
    if data.startswith(b"=== CONNECT ") and b"\0" in data[:4096]:
        parts = re.split(rb"(=== (?:DIS)?CONNECT [0-9: .+-]+\r?\n)", data)
        if len(parts) < 3:
            raise ValueError("Missing live-log markers")
        data = b"".join(v if i % 2 else v.decode("utf-16-le").encode("utf-8")
                        for i, v in enumerate(parts))
    if data[:2] == b"\xff\xfe":
        enc = "utf-16"
    elif data[:2] == b"\xfe\xff":
        enc = "utf-16-be"
    elif b"\x00" in data[:4096]:
        enc = "utf-16-le"
    else:
        enc = "utf-8-surrogate"
    try:
        text = data.decode("utf-8", errors="surrogateescape") if enc == "utf-8-surrogate" else data.decode(enc)
    except UnicodeDecodeError as exc:
        raise ValueError("Cannot safely redact input") from exc
    for name, pat, repl in PATTERNS:
        text, n = pat.subn(repl, text)
        counts[name] = counts.get(name, 0) + n
    if enc == "utf-16":
        return text.encode("utf-16")
    if enc == "utf-16-be":
        return text.encode("utf-16-be")
    if enc == "utf-16-le":
        return text.encode("utf-16-le")
    return text.encode("utf-8", errors="surrogateescape")

def sniff_text(p: Path) -> bool:
    with p.open("rb") as f:
        head = f.read(8192)
    return b"\x00" not in head or head[:2] in (b"\xff\xfe", b"\xfe\xff")

def run(cmd, cwd=None, timeout=900):
    env = os.environ.copy()
    if cmd[0] in ("gh", "git") and (cmd[0] == "gh" or "push" in cmd):
        # Respect Windows user settings without changing global Git configuration.
        proxy = urllib.request.getproxies().get("https")
        if proxy:
            env["HTTPS_PROXY"] = proxy
        env["GIT_TERMINAL_PROMPT"] = "0"
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")

class Sync:
    def __init__(self, dry=False, upload_releases=False, push=True):
        self.dry = dry
        self.flag_upload_releases = upload_releases
        self.do_push = push
        self.counts = {n: 0 for n, _, _ in PATTERNS}
        self.log = []
        self.state = self.load_state()
        self.changed_files = 0
        self.deleted_files = 0
        self.new_files = 0
        self.errors = []

    def note(self, msg):
        self.log.append(msg)
        print(msg, flush=True)

    def load_state(self):
        if STATE_FILE.is_file():
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return {}

    def save_state(self):
        if self.dry:
            return
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(STATE_FILE)

    def stat_key(self, p: Path):
        st = p.stat()
        return [st.st_size, st.st_mtime_ns]

    def is_text_source(self, p: Path, topname: str) -> str:
        ext = p.suffix.lower()
        size = p.stat().st_size
        if ext in TEXT_EXTS:
            return "text" if size <= TEXT_MAX else "oversize-text"
        if ext == ".png" and topname in PNG_TOPDIRS and size <= 10 * 1024 * 1024:
            return "binary"
        if ext == "" and size <= NOEXT_MAX and sniff_text(p):
            return "text"
        if ext in CANDIDATE_EXTS and topname == "TB371FC-20261216-OpenCode":
            return "binary"
        return "other"

    def copy_one(self, src: Path, dst: Path, kind: str):
        if self.dry:
            return True
        dst.parent.mkdir(parents=True, exist_ok=True)
        if kind == "text":
            data = src.read_bytes()
            if src.is_relative_to(PROJECT_SRC):
                rel = src.relative_to(PROJECT_SRC)
                if rel.parts[0] == "HISTORY" and src.suffix == ".json":
                    entry = json.loads(data)
                    task = entry.get("task", {})
                    data = json.dumps({"rev": entry["rev"], "time": entry["time"],
                        "id": entry.get("id"), "action": entry["action"],
                        "status": task.get("phase"), "result": task.get("result"),
                        "next": task.get("next"), "git": entry.get("git", {}).get("head")},
                        ensure_ascii=False, indent=2).encode()
                elif rel.as_posix() in ("DEVICE.json", "LOCKS.json", "ACTIVE-JOBS.json"):
                    doc = json.loads(data)
                    safe = {"rev": doc["rev"]}
                    if "device" in doc:
                        d = doc["device"]
                        safe.update(mode=d["mode"], **{key:d[key]["sha256"] for key in ("boot_a", "vendor_a")})
                    else:
                        safe["occupied"] = sorted(doc.get("locks", doc.get("jobs", {})))
                    data = json.dumps(safe, ensure_ascii=False, indent=2).encode()
                elif rel.as_posix() == ".tip":
                    data = ("revision " + data.decode().split()[0] + "\n").encode()
            dst.write_bytes(redact(data, self.counts))
        else:
            with src.open("rb") as f:
                head = f.read(8192) if src.stat().st_size <= 16 * 1024 * 1024 else b""
            if head and (head[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" not in head):
                dst.write_bytes(redact(src.read_bytes(), self.counts))
            else:
                shutil.copy2(src, dst)
        return True

    def scan_tree(self, src_root: Path, dst_root: Path, top_filter=None):
        seen = set()
        if not src_root.is_dir():
            return seen
        for root, dirs, files in os.walk(src_root):
            dirs[:] = sorted(d for d in dirs if d != ".git")
            for fn in sorted(files):
                src = Path(root) / fn
                rel = src.relative_to(src_root)
                topname = rel.parts[0] if rel.parts else ""
                key = f"{dst_root.name}:{rel.as_posix()}"
                seen.add(key)
                try:
                    size = src.stat().st_size
                except OSError as exc:
                    self.errors.append(f"stat failed {src}: {exc}")
                    continue
                prev = self.state.get(key)
                cur = [size, src.stat().st_mtime_ns]
                if src_root == PROJECT_SRC:
                    cur.append("project-summary-v1")
                if prev and prev.get("stat") == cur:
                    continue
                kind = self.is_text_source(src, topname)
                dst = dst_root / remap_rel(rel)
                if kind in ("text", "binary"):
                    if self.copy_one(src, dst, kind):
                        self.state[key] = {"stat": cur, "kind": kind, "dst": str(dst), "size": size}
                        if prev:
                            self.changed_files += 1
                        else:
                            self.new_files += 1
                else:
                    sha = ""
                    if size > GIT_MAX or kind == "oversize-text":
                        try:
                            sha = sha256_file(src)
                        except OSError as e:
                            self.errors.append(f"hash fail {src}: {e}")
                    self.state[key] = {"stat": cur, "kind": kind, "dst": str(dst), "size": size, "sha256": sha}
        return seen

    def handle_deletions(self, seen_by_root):
        for key in list(self.state.keys()):
            rootname = key.split(":", 1)[0]
            if rootname in seen_by_root and key not in seen_by_root[rootname]:
                dst = self.state[key].get("dst", "")
                if dst and not self.dry:
                    target = Path(dst).resolve()
                    if not target.is_relative_to(ARCH.resolve()):
                        raise ValueError("Archive output outside root")
                    target.unlink(missing_ok=True)
                del self.state[key]
                self.deleted_files += 1
                self.note(f"deleted-source -> removed archived copy: {dst}")

    def refresh_manifests(self):
        if self.dry:
            return
        MANIFESTS.mkdir(parents=True, exist_ok=True)
        # capture-topdirs from archived tree
        rows = {}
        base = ARCH / "capture-text"
        if base.is_dir():
            for top in sorted(base.iterdir()):
                if not top.is_dir():
                    continue
                nf = nb = 0
                for r, _d, fs in os.walk(top):
                    for fn in fs:
                        try:
                            nb += (Path(r) / fn).stat().st_size
                            nf += 1
                        except OSError:
                            pass
                rows[top.name] = [top.name, nf, nb]
        with open(MANIFESTS / "capture-topdirs.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["topdir", "archived_text_files", "archived_text_bytes"])
            w.writerows(rows.values())
        # images + candidates from archived copies
        def csv_from_dir(subdir, header, keyname):
            rows2 = []
            base2 = ARCH / subdir
            if base2.is_dir():
                for p in sorted(base2.rglob("*")):
                    if p.is_file():
                        rows2.append([str(p.relative_to(base2)), p.stat().st_size, sha256_file(p)])
            with open(MANIFESTS / keyname, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(header)
                w.writerows(rows2)
        csv_from_dir("candidates-20261216", ["relpath", "bytes", "sha256"], "candidates-sha256.csv")
        img_rows = []
        for src, dstrel, tag, role in IMAGE_SPECS:
            dst = ARCH / "images" / dstrel
            if dst.is_file():
                img_rows.append([tag, role, str(src), dstrel, dst.stat().st_size, sha256_file(dst), "git:archive-20261216/images/" + dstrel])
        with open(MANIFESTS / "images-sha256.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["tag", "role", "source_path", "archive_relpath", "bytes", "sha256", "destination"])
            w.writerows(img_rows)
        # release assets: specs + oversize text from state
        rel_rows = []
        for asset, src, role in RELEASE_SPECS:
            if src.is_file():
                key = f"release:{asset}"
                cur = self.stat_key(src)
                prev = self.state.get(key)
                if prev and prev.get("stat") == cur and prev.get("sha256"):
                    rel_rows.append([asset, src.stat().st_size, prev["sha256"], str(src), role])
                else:
                    sha = sha256_file(src)
                    self.state[key] = {"stat": cur, "sha256": sha, "size": src.stat().st_size}
                    rel_rows.append([asset, src.stat().st_size, sha, str(src), role])
        queued = {}
        for key, v in self.state.items():
            if v.get("kind") == "oversize-text" and v.get("sha256"):
                queued[key] = v
        for key, v in sorted(queued.items()):
            rel_rows.append([Path(key.split(":", 1)[1]).name, v.get("size", ""), v.get("sha256", ""), key, "oversize-text-log->release"])
        with open(MANIFESTS / "release-assets.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["asset_name", "bytes", "sha256", "source_path", "role"])
            w.writerows(rel_rows)
        # release queue: big binaries/text not yet in Release (tracked locally)
        qrows = []
        for key, v in sorted(self.state.items()):
            if v.get("kind") in ("oversize-text", "other") and (v.get("size") or 0) > GIT_MAX:
                qrows.append([key, v.get("size", ""), v.get("sha256", "")])
        with open(MANIFESTS / "release-queue.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["source_relpath", "bytes", "sha256"])
            w.writerows(qrows)
        if any(self.counts.values()):
            self.note("redacted " + str(self.counts))

    def snapshot_worktree_diffs(self):
        if self.dry or not CENTRAL_SRC.is_dir():
            return
        outdir = MANIFESTS / "worktree-diffs"
        outdir.mkdir(parents=True, exist_ok=True)
        rc, listing = run(["git", "-C", str(CENTRAL_SRC), "worktree", "list", "--porcelain"])
        paths = []
        if rc == 0:
            for line in listing.splitlines():
                if line.startswith("worktree "):
                    paths.append(Path(line.split(" ", 1)[1].strip()))
        if CENTRAL_SRC not in paths:
            paths.append(CENTRAL_SRC)
        batch3 = Path.home() / ".codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution"
        if batch3.is_dir() and batch3 not in paths:
            paths.append(batch3)
        for wt in paths:
            if not (wt / ".git").exists():
                continue
            parent_label = wt.parent.name or (wt.drive.rstrip(":").lower() if wt.drive else "root")
            base_name = f"{parent_label}-{wt.name}"
            name = re.sub(r"[^A-Za-z0-9_.-]+", "_", base_name) or "wt"
            rc1, st = run(["git", "-C", str(wt), "status", "--porcelain=v1", "-uno"])
            rc2, diff = run(["git", "-C", str(wt), "diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD", "--"])
            text = f"worktree: {wt}\nstatus_rc={rc1}\n{st}\n---diff---\n"
            body = redact((text + diff).encode("utf-8", errors="surrogateescape"), self.counts)
            (outdir / f"{name}.diff").write_bytes(body)

    def git_archive(self):
        if self.dry:
            self.note("dry-run: skip git commit/push")
            return ""
        rc, staged = run(["git","-C",str(REPO),"diff","--cached","--name-only"])
        if rc or staged.strip():
            self.errors.append("Archive index not empty or unreadable. Review before syncing.")
            return ""
        rc, branch = run(["git","-C",str(REPO),"branch","--show-current"])
        if rc or branch.strip() != "exp/a17-qpr2-batch3":
            self.errors.append("Archive branch mismatch")
            return ""
        names = subprocess.check_output(["git","-C",str(REPO),"ls-files","--modified",
            "--others","--exclude-standard","-z","--","archive-20261216"]).split(b"\0")
        for name in set(filter(None, names)):
            path = REPO / name.decode("utf-8")
            if not path.exists():
                continue
            if path.is_symlink() or path.stat().st_size >= GIT_MAX:
                self.errors.append(f"Unsafe path or size: {path.name}")
                return ""
            if path.suffix.lower() in TEXT_EXTS or (not path.suffix and sniff_text(path)):
                data = path.read_bytes()
                if redact(data, {}) != data:
                    self.errors.append(f"Unredacted archive text: {path.name}")
                    return ""
        rc_cfg, out_cfg = run(["git", "-C", str(REPO), "config", "core.longpaths", "true"])
        if rc_cfg != 0:
            self.note(f"archive config FAILED rc={rc_cfg}: {out_cfg.strip()[-500:]}")
            self.errors.append(f"git config failed rc={rc_cfg}: {out_cfg[-1000:]}")
            return ""
        rc_add, out_add = run(["git", "-C", str(REPO), "add", "archive-20261216"])
        if rc_add != 0:
            self.note(f"archive add FAILED rc={rc_add}: {out_add.strip()[-500:]}")
            self.errors.append(f"git add failed rc={rc_add}: {out_add[-1000:]}")
            return ""
        rc_diff, out_diff = run(["git", "-C", str(REPO), "diff", "--cached", "--quiet"])
        if rc_diff == 0:
            self.note("archive: no staged changes")
            return ""
        if rc_diff != 1:
            self.note(f"archive diff FAILED rc={rc_diff}: {out_diff.strip()[-500:]}")
            self.errors.append(f"git diff --cached failed rc={rc_diff}: {out_diff[-1000:]}")
            return ""
        msg = f"autosync: {now_str()} (+{self.new_files} new, {self.changed_files} changed, {self.deleted_files} deleted)"
        rc3, out = run(["git", "-C", str(REPO), "commit", "-m", msg])
        tail = out.strip().splitlines()[-1] if out.strip() else ""
        if rc3 != 0:
            self.note(f"archive commit FAILED rc={rc3}: {tail}")
            self.errors.append(f"archive commit failed rc={rc3}: {out[-1000:]}")
            return ""
        self.note(f"archive commit rc={rc3}: {tail}")
        rc4, head = run(["git", "-C", str(REPO), "rev-parse", "HEAD"])
        if rc4 != 0:
            self.note(f"archive rev-parse FAILED rc={rc4}: {head.strip()[-500:]}")
            self.errors.append(f"git rev-parse HEAD failed rc={rc4}: {head[-1000:]}")
            return ""
        return head.strip()

    def private_remote(self, root, name, url):
        rc, origin = run(["git", "-C", str(root), "remote", "get-url", "--push", "--all", name])
        slug = url.removeprefix("https://github.com/").removesuffix(".git")
        if rc or origin.strip().removesuffix(".git") != url.removesuffix(".git"):
            self.errors.append(f"unexpected push destination for {name}")
            return False
        rc, out = run(["gh","repo","view",slug,"--json","visibility","--jq",".visibility"])
        if rc or out.strip() != "PRIVATE":
            self.errors.append(f"private visibility not established for {name}, rc={rc}")
            return False
        return True

    def archive_push(self):
        if self.dry or not self.do_push:
            return
        if not self.private_remote(REPO, "github-archive", ARCHIVE_REMOTE):
            return
        rcp, outp = run(["git", "-C", str(REPO), "push", "github-archive", "exp/a17-qpr2-batch3"], timeout=1800)
        tail = outp.strip().splitlines()[-1] if outp.strip() else ""
        if rcp != 0:
            self.note(f"archive push FAILED rc={rcp}: {tail}")
            self.errors.append(f"archive push failed rc={rcp}: {outp[-2000:]}")
            return
        self.note(f"archive push rc={rcp}: {tail}")

    def push_source(self):
        if self.dry or not self.do_push or not CENTRAL_SRC.is_dir():
            return
        if not self.private_remote(CENTRAL_SRC, "origin", "https://github.com/Qinyibo/TB371FC-Kernel-Evolution.git"):
            return
        rc, out = run(["git", "-C", str(CENTRAL_SRC), "push", "origin", "--all"], timeout=1800)
        self.note(f"source push --all rc={rc}: {out.strip().splitlines()[-1] if out.strip() else ''}")
        if rc != 0:
            self.errors.append(f"source push failed rc={rc}: {out[-2000:]}")

    def upload_releases(self):
        if self.dry or not self.flag_upload_releases:
            return
        # Upload spec assets missing from Release images-20261216 (idempotent-ish).
        rc, view = run(["gh", "release", "view", "images-20261216", "-R", "Qinyibo/TB371FC-A17-ACK-Archive-20261216", "--json", "assets"], timeout=120)
        if rc:
            self.errors.append(f"Release lookup failed rc={rc}")
            return
        existing = {a["name"] for a in json.loads(view)["assets"]}
        tmplink = Path(tempfile.gettempdir()) / "tb371fc-release-links"
        tmplink.mkdir(parents=True, exist_ok=True)
        for asset, src, _role in RELEASE_SPECS:
            if asset in existing or not src.is_file():
                continue
            link = tmplink / asset
            try:
                if link.exists():
                    link.unlink()
                link.hardlink_to(src)
            except OSError:
                shutil.copy2(src, link)
            rc2, out2 = run(["gh", "release", "upload", "images-20261216", "-R", "Qinyibo/TB371FC-A17-ACK-Archive-20261216", str(link)], timeout=3600)
            self.note(f"release upload {asset} rc={rc2}")
            if rc2 != 0:
                self.errors.append(f"release upload {asset} failed: {out2[-1000:]}")

    def append_sync_log(self, head):
        if self.dry:
            return
        line = (f"\n## {now_str()} autosync head={head or '-'} new={self.new_files} "
                f"changed={self.changed_files} deleted={self.deleted_files} errors={len(self.errors)}\n")
        for m in self.log:
            line += f"- {m}\n"
        for e in self.errors:
            line += f"- ERROR: {e}\n"
        with open(REPO / ".git" / "tb371fc-sync.log", "a", encoding="utf-8") as f:
            f.write(line)

    def main(self):
        self.note(f"autosync start {now_str()} dry={self.dry} push={self.do_push} upload_releases={self.flag_upload_releases}")
        seen = {}
        seen["project"] = self.scan_tree(PROJECT_SRC, ARCH / "project")
        # project HISTORY handled inside scan (subtree). capture next:
        seen["capture-text"] = self.scan_tree(CAPTURE_SRC, ARCH / "capture-text")
        if not PROJECT_SRC.is_dir() or not CAPTURE_SRC.is_dir():
            raise FileNotFoundError("Missing archive source root")
        self.handle_deletions(seen)
        # key images (binary, spec-driven)
        for src, dstrel, _tag, _role in IMAGE_SPECS:
            if src.is_file():
                dst = ARCH / "images" / dstrel
                prev = self.state.get(f"images:{dstrel}")
                cur = self.stat_key(src)
                if not prev or prev.get("stat") != cur:
                    if self.copy_one(src, dst, "binary"):
                        self.state[f"images:{dstrel}"] = {"stat": cur, "kind": "binary", "dst": str(dst), "size": src.stat().st_size}
                        self.changed_files += 1 if prev else 0
                        self.new_files += 0 if prev else 1
        self.snapshot_worktree_diffs()
        self.refresh_manifests()
        if self.errors:
            self.append_sync_log("")
            return 1
        head = self.git_archive()
        if not self.errors:
            self.save_state()
            self.archive_push()
            self.push_source()
        if not self.errors and self.do_push:
            self.upload_releases()
        self.append_sync_log(head)
        self.note(f"autosync done new={self.new_files} changed={self.changed_files} deleted={self.deleted_files} errors={len(self.errors)}")
        return 1 if self.errors else 0

if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    up_rel = "--upload-releases" in sys.argv
    do_push = "--no-push" not in sys.argv and not dry
    lock = REPO / ".git" / "tb371fc-sync.lock"
    fd = None
    try:
        import msvcrt
        fd = open(lock, "a+")
        fd.seek(0)
        msvcrt.locking(fd.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as exc:
        sys.exit(f"sync lock unavailable: {exc}")
    try:
        sys.exit(Sync(dry=dry, upload_releases=up_rel, push=do_push).main())
    finally:
        fd.close()

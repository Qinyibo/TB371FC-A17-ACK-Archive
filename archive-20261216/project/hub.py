"""TB371FC local coordination. Never runs a build, adb, fastboot or a network command."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE = ROOT == Path("D:/TB371FC-Project")
HISTORY = ROOT / "HISTORY"
EXPORT = Path("D:/capture/TB371FC-Shared-Progress")
SEED = ROOT / "seed.json"
PHASE = dict(open="待推进", active="执行中", human="等到场", blocked="受阻", verified="已验", deferred="另案")
KINDS = {"flash":"device", "test":"device", "build":"build", "edit":"repo", "review":None}
def check(ok, message):
    if not ok:
        raise ValueError(message)

def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf8")

def write(path, data, *, append=False):
    if not append and path.is_file() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, prefix=".hub-") as out:
        tmp = Path(out.name)
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    try:
        if append:
            check(not path.exists(), "历史编号重复")
            os.rename(tmp, path)
        else:
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

@contextmanager
def mutex():
    with (ROOT / ".hub.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield

def git_state(repo):
    if not LIVE:
        return dict(head="0"*40, branch="test", dirty=[], fingerprint="test")
    def git(*args):
        return subprocess.run(["git","--no-optional-locks","-C",repo,*args],
                              stdout=subprocess.PIPE, check=True, timeout=12).stdout
    head = git("rev-parse","HEAD").decode().strip()
    branch = git("rev-parse","--abbrev-ref","HEAD").decode().strip()
    raw = git("-c","core.quotepath=false","status","--porcelain=v1","-uno")
    diff = git("diff","--no-ext-diff","--no-textconv","--binary","HEAD","--") if raw else b""
    staged = git("diff","--cached","--no-ext-diff","--no-textconv","--binary","HEAD","--") if raw else b""
    check(head == git("rev-parse","HEAD").decode().strip(), "读取期间 HEAD 变化，请重查")
    return dict(head=head, branch=branch, dirty=raw.decode().splitlines(),
                fingerprint=digest(head.encode()+branch.encode()+raw+diff+staged))

def replay():
    raw = SEED.read_bytes()
    check(digest(raw)=="7fd62276d1c2e4e5aa1f7a0de9e89143e253a42bcaefecf091459f2af27e4bf6","初始清单已改变，停止导出")
    s = json.loads(raw)
    check(set(s["order"]) == set(s["tasks"]), "种子清单不完整")
    s.update(rev=0, chain=digest(raw), jobs={}, recent=[], last={}, used=set())
    HISTORY.mkdir(exist_ok=True)
    for i, f in enumerate(sorted(HISTORY.glob("*.json")), 1):
        b = f.read_bytes()
        e = json.loads(b)
        check(f.name == f"{i:08}.json" and e["rev"] == i and e["prev"] == s["chain"],
              "历史缺失或改写，暂停更新 "+f.name)
        apply(s,e,b)
    marker = ROOT / ".tip"
    if marker.is_file():
        r, h = marker.read_text().split()
        check(s["rev"] >= int(r) and (s["rev"] > int(r) or h == s["chain"]), "历史尾部缺失或变化")
    elif (ROOT/"CURRENT.md").exists() and not s["rev"]:
        raise ValueError("缺失项目历史，禁止重置")
    return s

def apply(s,e,data):
    s.update(rev=e["rev"],chain=digest(data),time=e["time"])
    if "git" in e:
        s["git"]=e["git"]
    if "device" in e:
        s["device"]=e["device"]
    if "decision" in e:
        s["decisions"].append(e["decision"])
    if "task" in e:
        k,t=e["id"],e["task"]
        if k not in s["tasks"]:
            s["order"].append(k)
        s["tasks"][k]=t
        if "job" in t:
            s["used"].add(t["job"]["id"])
        s["last"]=dict(id=k,action=e["action"],actor=e["actor"],rev=e["rev"],time=e["time"])
        s["recent"]=[k]+[x for x in s["recent"] if x!=k][:5]

def locks(s):
    return {r:dict(id=k,owner=t["owner"],lease=t["lease"],since=t["since"])
            for k,t in s["tasks"].items() for r in t.get("resources",[])}

def save(s,event):
    e=dict(rev=s["rev"]+1,time=now(),prev=s["chain"],**event)
    data=encode(e)
    write(HISTORY / f"{e['rev']:08}.json",data,append=True)
    apply(s,e,data)
    write(ROOT/".tip",f"{s['rev']} {s['chain']}\n".encode())

def proof(name):
    p=Path(name).resolve(strict=True)
    check(p.is_file() and p.stat().st_size>0, "证据必须是已有非空文件")
    with p.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    return {"path":str(p),"sha256":sha}

def device_snapshot(name, original):
    d=json.loads(Path(name).read_text(encoding="utf-8-sig"))
    for key in ("target","product","slot"):
        check(d[key]==original[key],"设备身份或槽位不符")
    for key in ("boot_a","vendor_a"):
        im=d[key]
        check(re.fullmatch("[a-f0-9]{64}",im["sha256"]) and im["size"]>0 and im["tag"] and im["path"],"镜像信息不完整")
    for key in ("observed","usb","wireless","dock","mode","evidence"):
        check(d[key],"缺少 "+key)
    return {k:d[k] for k in original}

def change(s,a):
    k,op=a.id,a.action
    check(re.fullmatch("[A-Za-z0-9_-]{1,40}",a.actor),"请使用独立的 Agent 会话名")
    e=dict(action=op,id=k,actor=a.actor)
    if op=="add":
        check(k not in s["tasks"] and re.fullmatch("[A-Z0-9_-]{2,24}",k),"题号重复或不合法")
        check(a.title and a.next and a.result,"需要标题、依据和下一步")
        t=dict(title=a.title,priority=a.priority,phase="open",group="新")
    else:
        t=s["tasks"][k].copy()
    if op=="claim":
        check(t["phase"]!="active","已被领取")
        check(t["phase"]=="open" or a.result and a.evidence,"重新打开须附原因和证据")
        busy=locks(s)
        for r in a.use:
            check(r not in busy,f"{r} 已占用 {busy.get(r)}")
        if {"repo","build"}.intersection(a.use):
            check(not {"repo","build"}.intersection(busy),"共享源码与构建图正在使用，请等待或做独立离线任务")
        t.update(phase="active",resources=sorted(set(a.use)),base=s["git"]["fingerprint"])
    elif op!="add":
        check(t.get("lease")==a.lease and t["phase"]=="active","接班号已失效或任务未领取")
        check(op=="takeover" or a.actor==t["owner"],"非当前持有人")
        check(a.result,"请记录结果或接手依据")
        if op=="takeover":
            check(t["owner"]!=a.actor and a.evidence,"须更换会话名并附核查证据")
            check(not a.next,"接班必须继承现有断点，核实后再更新")
            e["previous_owner"]=t["owner"]
            e["handover_reason"]=a.result
        else:
            check(a.next,"请明确下一步或结束条件")
    if op in ("claim","takeover"):
        t.update(owner=a.actor,lease=s["rev"]+1,since=now())
    if op=="start":
        check(a.kind and a.job and "job" not in t and a.job not in s["used"],"缺少作业类型、编号或作业重复")
        check(a.kind!="flash" or s["device"]["mode"]!="unverified_after_flash_intent","上次写入后必须先核实设备基线")
        required=KINDS[a.kind]
        check(not required or required in t["resources"],"缺少资源 "+str(required))
        check(a.kind not in ("flash","build") or s["git"]["fingerprint"]==t["base"],"源码发生变化，核对后用 ack-base 确认")
        if a.kind=="flash":
            e["device"]=dict(s["device"],mode="unverified_after_flash_intent",usb="unknown",wireless="unknown",dock="unknown")
        t["job"]=dict(id=a.job,kind=a.kind,started=now(),plan=a.result,base=t["base"])
    if op=="end":
        check("job" in t and a.evidence,"须有在途作业与结束证据")
        e["finished"]=t.pop("job")
    if op=="ack-base":
        check("job" not in t and a.evidence,"重新核对基线需无在途作业并提供证据")
        t["base"]=s["git"]["fingerprint"]
    if op=="decide":
        check(a.evidence,"裁定需证据")
        e["decision"]=f"#{k} {a.result} ({a.evidence})"
    if op=="device":
        check("device" in t["resources"] and a.snapshot and a.evidence,"须持有设备、提供快照与证据")
        e["device"]=device_snapshot(a.snapshot,s["device"])
    if op=="leave":
        check("job" not in t,"作业尚未结束，禁止释放")
        check(a.phase!="verified" or a.evidence,"通过结论必须提供证据")
        if a.phase=="verified":
            check("device" not in t["resources"] or s["device"]["mode"]!="unverified_after_flash_intent","先核设备和回读记录")
            check(s["git"]["fingerprint"]==t["base"],"先核对变更并用 ack-base 确认")
        t["phase"]=a.phase
        for key in ("owner","resources","lease","since","base"):
            del t[key]
    if a.evidence:
        e["proof"]=proof(a.evidence)
        if op!="takeover":
            t["proof"]=e["proof"]
    if a.result and op!="takeover":
        t["result"]=a.result
    if a.next:
        t["next"]=a.next
    t.update(updated=now(),revision=s["rev"]+1)
    save(s,dict(e,task=t))
    return t.get("lease",s["rev"])

def public(s):
    # Only frozen, reviewed titles and enum states cross the export boundary.
    seed=json.loads(SEED.read_bytes())
    head=s["git"]["head"]
    check(re.fullmatch("[a-f0-9]{40}",head),"无效 Git 版本")
    lines=["# TB371FC · AOSP 17 QPR2 协作摘要", "",f"修订 {s['rev']} · {s['time']} · Git {head}",
           "仅供交叉复核。实际任务、锁、证据及在机状态以主机为准。代码提交不等于已刷入。",
           "原生实现、可复现、单变量、先保留首错。已验仅指题目范围内的验收。",
           "", "以下按处理顺序列出，预设题目以外的项目仅列数量。",
           f"新增未公开条目 {len(s['tasks'])-len(seed['tasks'])} 项。",""]
    for k in seed["order"]:
        lines.append(f"- {k} · {PHASE[s['tasks'][k]['phase']]} · {seed['tasks'][k]['title']}")
    return ("\n".join(lines)+"\n").encode()

def render(s):
    r=s["rev"]
    git=s["git"]
    tasks=s["tasks"]
    order=s["order"]
    d=s["device"]
    active=[k for k in order if tasks[k]["phase"]=="active"]
    jobs={k:dict(t["job"],owner=t["owner"]) for k,t in tasks.items() if "job" in t}
    pending=[k for k in order if tasks[k]["phase"]=="open"]
    lock=locks(s)
    title=f"修订 {r} · {s['time']} · 由 hub.py 生成，禁止手改"
    for file,key,value in [("DEVICE","device",d),("ACTIVE-JOBS","jobs",jobs),("LOCKS","locks",lock)]:
        write(ROOT/(file+".json"),encode(dict(rev=r,**{key:value})))
    def md(name,lines):
        write(ROOT/(name+".md"),("\n".join([f"# TB371FC · {name}",title,""]+lines)+"\n").encode())
    def detail(k):
        t=tasks[k]
        label=f"#{k} {t['title']} · {PHASE[t['phase']]}"
        if t["phase"]=="active":
            label+=f" · {t['owner']} 接班号 {t['lease']} · {','.join(t['resources']) or '隔离离线'}"
            if t["base"]!=git["fingerprint"]:
                label+=" · 源码基线已变"
        return label
    def brief(k):
        t=tasks[k]
        row=[f"### {detail(k)}",t["result"],"下一步 → "+t["next"]]
        if "proof" in t:
            row.append("关联证据见 "+t["proof"]["path"])
        if "job" in t:
            row.append("**在途勿重发** "+json.dumps(t["job"],ensure_ascii=False))
        return row+[""]
    current=[f"源码 {git['branch']} @ {git['head']} · 已跟踪改动 {len(git['dirty'])}",
             f"工作树 {s['repo']}",*["- "+x for x in git["dirty"]],
             f"设备记录 {d['mode']} · {d['observed']} · {d['boot_a']['tag']} + {d['vendor_a']['tag']}",
             "设备记录永不代替当前读数。未登记的进程、编译、刷机与 ADB 均须另核。",
             f"登记执行 {len(active)} · 在途 {len(jobs)} · 设备持有人 {lock.get('device',{}).get('owner','无登记')}",
             "最近任务事件 "+(json.dumps(s["last"],ensure_ascii=False) if s["last"] else "初始化，尚未领取"),
             "可领取顺序 "+"、".join(pending[:8]),""]
    md("CURRENT",current+["- "+detail(k) for k in active])
    md("HANDOFF",current+["## 在途、最近更新和优先候选",""]+
       [line for k in dict.fromkeys(active+s["recent"]+pending[:3]) for line in brief(k)]+[
        "## 资料","原始证据与题号见 "+s["topics"],"历史基底见 "+d["evidence"],
        "长提示词 "+s["reference"],"在途作业先按原句柄核实，人工许可不继承。"])
    md("TASKS",["- "+detail(k)+" → "+tasks[k]["next"] for k in order])
    md("ISSUES",[line for k in order for line in brief(k)])
    md("DECISIONS",["- "+x for x in s["decisions"]])
    gemini=public(s)
    write(ROOT/"GEMINI.md",gemini)
    if LIVE:
        EXPORT.mkdir(exist_ok=True)
        check(not any(f.name!="PROGRESS.md" and not f.name.startswith(".hub-") for f in EXPORT.iterdir()),"公开摘要目录内出现其他文件")
        write(EXPORT/"PROGRESS.md",gemini)
    write(ROOT/"REVISION",f"{r} {s['chain']}\n".encode())
    return "\n".join(current)

def main():
    isolated = ROOT.parent == Path(tempfile.gettempdir()).resolve() and (ROOT/".test-copy").exists()
    check(LIVE or isolated,
          "共享中心请用 Windows Python 从 D:/TB371FC-Project 启动，勿在副本或 WSL Linux 上另起账本")
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("status")
    for op in ("add","claim","takeover","note","start","end","ack-base","device","decide","leave"):
        p=sub.add_parser(op)
        p.add_argument("id")
        p.add_argument("actor")
        if op not in ("add","claim"):
            p.add_argument("lease",type=int)
        p.add_argument("--result")
        p.add_argument("--next")
        p.add_argument("--evidence")
        if op=="add":
            p.add_argument("--title",required=True)
            p.add_argument("--priority",default="P1",choices=["P0","P1","P2"])
        if op=="claim":
            p.add_argument("--use",nargs="+",choices=["device","build","repo"],default=[])
        if op=="start":
            p.add_argument("--kind",choices=KINDS,required=True)
            p.add_argument("--job",required=True)
        if op=="leave":
            p.add_argument("--phase",choices=[x for x in PHASE if x!="active"],default="open")
        if op=="device":
            p.add_argument("--snapshot",required=True)
    a=parser.parse_args()
    with mutex():
        s=replay()
        git=git_state(s["repo"])
        if git!=s.get("git"):
            save(s,dict(action="git",git=git))
        if a.action=="status":
            print(render(s))
        else:
            number=change(s,a)
            render(s)
            print(number)
if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as err:
        sys.exit(f"hub: {err}。先运行 status 核对已记录的修订，禁止盲重发。")

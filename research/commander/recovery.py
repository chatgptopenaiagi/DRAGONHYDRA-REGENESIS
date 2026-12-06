from pathlib import Path
import collections,csv,json,os,re,sqlite3,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,LOCAL,ROOT,check,sha,write,utc
G=LOCAL/"GoldenBaselines/Phase8-Golden-20260830-115838"
G2=LOCAL/"GoldenBaselines/Golden-Baseline-2-20260831-142925"
PARTS={
"Observer":["Observer/LocalAI.ObserverService.cs","Tools/Test-LocalAIObserver.ps1"],
"Broker":["Broker/LocalAI.BrokerService.cs","Tools/Test-LocalAIBroker.ps1"],
"Local Planner":["Tools/Invoke-LocalAIEngineeringPlanner.ps1","Tools/Get-LocalAIEngineeringPlan.ps1"],
"Engineering Commander":["Tools/Invoke-LocalAICommander.ps1","Tools/Get-LocalAICommanderStatus.ps1"],
"Credit Governor":["Tools/Get-LocalAICreditPolicy.ps1","Tools/Resolve-LocalAIRoute.ps1"],
"Sentinel":["Sentinel/LocalAI.SentinelService.cs","Tools/Test-LocalAISentinel.ps1"],
"Mission registry":["Tools/Get-LocalAIEngineeringMission.ps1","Tools/New-LocalAIEngineeringMission.ps1"],
"Task queue":["Tools/Get-LocalAITaskQueue.ps1","Tools/New-LocalAITaskBatch.ps1"],
"Codex workers":["Tools/Start-LocalAICodexWorkers.ps1","Tools/Get-LocalAIWorkerStatus.ps1"],
"Phase 9A Action Contract":["Phase9/LocalAI.Action.Common.ps1","Tools/New-LocalAIAction.ps1"],
"Phase 9B Read-Only Executor":["Phase9/LocalAI.ReadOnlyExecutor.Common.ps1","Tools/Invoke-LocalAIReadOnlyAction.ps1"],
"Phase 9C Policy Engine":["Phase9/LocalAI.PolicyEngine.Common.ps1","Tools/Evaluate-LocalAIAction.ps1"],
"Phase 9D Write Executor":["Phase9/LocalAI.SandboxWrite.Common.ps1","Tools/Invoke-LocalAISandboxWriteAction.ps1"],
"Rollback ledger":["Tools/Undo-LocalAISandboxWriteAction.ps1","Tools/Get-LocalAISandboxRollback.ps1"],
"Stale-write protection":["Phase9/LocalAI.SandboxWrite.Common.ps1"],
"Golden Baseline comparator":["Tools/New-LocalAIGoldenBaseline2.ps1","Tools/Test-LocalAIDisasterRecovery.ps1"],
"Approval gate":["Phase9/LocalAI.Approval.Common.ps1","Tools/Request-LocalAIActionApproval.ps1","Tools/Consume-LocalAIActionApproval.ps1"],
"LocalAI MCP":["MCP/server.mjs","MCP/bridge/Invoke-LocalAIMcpBridge.ps1"],
"Qwen orchestrator":["Orchestrator/LocalAI.QwenService.cs"]}
SKIP={"secrets",".git","polymarket-sports-trading-bot-master"}
def total():
    counts=collections.Counter();excluded=[];errors=0
    def visit(p):
        nonlocal errors
        try:
            with os.scandir(p) as scan:
                for f in scan:
                    s=f.stat(follow_symlinks=False)
                    if s.st_file_attributes&1024:counts["skipped_reparse"]+=1;continue
                    if f.is_dir(follow_symlinks=False):
                        if f.name.lower() in SKIP:excluded.append(str(Path(f.path).relative_to(LOCAL)));continue
                        counts["directories"]+=1;visit(f.path)
                    else:counts["files"]+=1;counts["logical_bytes"]+=s.st_size
        except OSError:errors+=1
    visit(check(LOCAL));return dict(counts,excluded_subtrees=excluded,unreadable=errors,scope="Metadata sizes; excludes protected or unrelated subtrees; compressed snapshots and duplicates count toward logical size.")
def source(rel):
    p=check(LOCAL/rel,LOCAL)
    if not p.is_file():return {"path":rel,"status":"missing"}
    s=p.read_text(encoding="utf-8-sig",errors="replace")
    names=sorted(set(re.findall(r"(?im)^\s*function\s+([A-Z][\w-]{2,70})",s)))
    tables=sorted(set(x.lower() for x in re.findall(r"(?i)\blocalai\.([a-z][a-z_0-9]{1,60})\b",s) if "_" in x))
    return dict(path=rel,bytes=p.stat().st_size,sha256=sha(p),functions=names,referenced_identifiers=tables,status="source recovered")
def run():
    manifest=check(G/"PHASE8-GOLDEN-MANIFEST.csv",G)
    with manifest.open(encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
    idx={r["path"].replace("\\","/").lower():r for r in rows}
    parts={};sources={}
    for k,paths in PARTS.items():
        for rel in paths:
            if rel in sources:continue
            rec=source(rel);sources[rel]=rec
            row=idx.get("live-snapshot/"+rel.lower())
            if row:
                p=check(G/Path(row["path"]),G);h=sha(p)
                rec.update(golden_snapshot_sha256=h,manifest_matches=h==row["sha256"].lower(),live_matches_snapshot=rec.get("sha256")==h)
        parts[k]=dict(classification="recovered" if all(sources[p]["status"]!="missing" for p in paths) else "partially recovered",evidence=paths,original_runtime="unverified")
    second=check(G2/"GOLDEN-BASELINE-2-MANIFEST.json",G2);g2=json.loads(second.read_bytes().decode("utf-8-sig"));selected=[]
    for row in g2["files"]:
        path=Path(row["source"])
        if not path.is_relative_to(LOCAL) or path.suffix.lower() not in (".ps1",".cs") or path.is_relative_to(LOCAL/"Secrets"):continue
        snap=check(Path(row["snapshot"]),G2)
        selected.append(dict(path=str(path),snapshot=str(snap),manifest_matches=sha(snap)==row["sha256"].lower(),live_matches=path.is_file() and sha(path)==row["sha256"].lower(),sha256=sha(snap)))
    hist={}
    for n in ("mission-2","task-queue-all","task-batches-all","worker-status","commander-status"):
        p=check(G/"state"/(n+".json"),G);d=json.loads(p.read_bytes().decode("utf-8-sig"))
        safe={"sha256":sha(p),"manifest_matches":sha(p)==idx["state/"+n+".json"]["sha256"].lower()}
        if isinstance(d,list):safe["snapshot_records"]=len(d)
        elif n=="mission-2":safe["steps"]=len(d["steps"])
        else:safe["historical_counts"]={k:v for k,v in d["commander"].items() if type(v)==int}
        hist[n]=safe
    mem=check(LOCAL/"memory/memory.db",LOCAL);sqlite={"path":str(mem),"bytes":mem.stat().st_size}
    if not any(Path(str(mem)+s).exists() for s in ("-wal","-shm","-journal")):
        before=sha(mem)
        cx=sqlite3.connect(mem.as_uri()+"?mode=ro&immutable=1",uri=True)
        try:
            sqlite["tables"]=[r[0] for r in cx.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name") if re.fullmatch(r"[a-zA-Z_]\w{0,80}",r[0])]
        finally:cx.close()
        sqlite.update(sha256=before,stable=before==sha(mem))
    return dict(observed_utc=utc(),roots={str(p):p.is_dir() for p in [LOCAL,Path("C:/AI-Workspaces"),Path("C:/Codex-Projects"),Path("C:/xampp/MICROSOFT-CLI-FUSION"),Path("C:/xampp/DOT-CODEX-MIAUMIAU"),ROOT]},tree=total(),components=parts,sources=sources,
        phase8=dict(path=str(G),records=len(rows),manifest_sha256=sha(manifest),json_manifest_sha256=sha(G/"PHASE8-GOLDEN-MANIFEST.json"),scope="Selected project source and sanitized state only; no blanket claim for all manifest rows.",historical_state=hist),
        later_baseline=dict(path=str(G2),manifest_sha256=sha(second),record_count=len(g2["files"]),selected=selected,historical_counts={k:v for k,v in g2["sql_counts"].items() if type(v)==int}),sqlite=sqlite)
if __name__=="__main__":
    r=run();write(HERE/"scratch/latest-probes/RECOVERY.json",r);print(r["tree"],len(r["sources"]),len(r["later_baseline"]["selected"]))

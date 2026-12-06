from guard import HERE,ROOT,sha,utc
import json
def load(name):return json.loads((HERE/name).read_bytes())
def build():
    rows=[]
    def add(title,status,detail,*refs):rows.append(dict(title=title,status=status,detail=detail,evidence=list(refs)))
    follow=load("observed/listener-followup.json");disc=load("observed/discovery.json");hist=load("RECOVERY.json")
    add("Gaussian square · MCP","verified","Qwen requested one registered experiment. SymPy, SciPy and fixed SQL agreed on (1, 2) and (4, 32).","observed/gaussian.json","gaussian-protocol.json")
    add("llama.cpp agent options","help verified","Six requested switches appear in the installed binary help. Browser-provided tool calls are human evidence.","observed/runtime-help.json","observed/browser-human.json")
    add("Copilot prompt budget","blocked","The full CLI request was 13,912 input tokens on the 8,192-token listener. The original 4,272-token display is separate evidence.","observed/copilot-provider-default.json","observed/copilot-context-human.json")
    add("GPU process memory","measured","Windows attributed 1,984,696,320 bytes of dedicated GPU memory to PID 38264 in one sample.","observed/wddm.json")
    add("Paired residual trace","contradicted","Qwen mismatched seven of eight fixture-level squared residuals in the follow-up diagnostic.","observed/trace-review.json")
    add("Qwen3-Coder 30B","verified","Two correct math probes on PID 36180; later listener PID "+str(follow["pid"])+" advertised "+str(min(follow["context"]))+" tokens.","observed/attached-brier.json","observed/attached-descriptive.json","observed/listener-followup.json")
    add("Qwen source review","contradicted","Compact review fit 274 prompt tokens. It returned 0.375 twice; compiled outputs differed.","observed/local-code-review.json")
    add("Qwen3 4B Sentinel","asset verified","Published GGUF digest matched. Foreground probes produced no usable structured answer.","ASSET-REGISTRY.json","observed/4b-cpu.json","observed/4b-cuda.json")
    add("llama.cpp and CUDA","verified in part","54 installed binary files matched the pinned release archives. GPU memory below is device-wide.","ASSET-REGISTRY.json","observed/host-metadata.json")
    add("Codex Desktop and CLI","verified","Current chat implemented the mission; installed CLI version "+disc["cli"]["codex"]["version"]+".","mission.json","observed/discovery.json")
    large=HERE/"observed/copilot-larger-slot.json"
    if large.exists():
        r=load("observed/copilot-larger-slot.json")
        add("Copilot CLI · full review",r["status"],"8,192-token listener. CLI exit "+str(r["resources"]["exit"])+"; observed answer "+str(r["review"])+".","observed/copilot-larger-slot.json")
    add("Copilot CLI · 4K slot","blocked","Full and shortened agent prompts exceeded context. One-shot decision did not return an offline review.","observed/copilot-review.json","observed/copilot-excerpt.json","observed/copilot-decision.json","observed/copilot-context-human.json")
    add("Codex and Copilot SDKs","unverified","Scoped package discovery only. No SDK package installation or agent registration.","observed/host-metadata.json")
    add("Commander and Credit Governor","sources recovered","Historical planning and routing scripts survived; new local policy uses fixed task and tool registries.","RECOVERY.json","planner.py")
    add("Original Broker and Observer","sources recovered","Broker checks ports 8080/8081. No matching registered Windows service or visible LocalAI SQL database.","RECOVERY.json","observed/discovery.json")
    add("Sentinel and approval gate","sources recovered","4B and Phase 9 approval sources survived. Human tickets have no executor in this mission.","RECOVERY.json")
    add("Task and rollback memory","historical evidence","Phase 8 snapshot contains one mission with three steps. Later snapshot records 27 actions and two tickets.","RECOVERY.json")
    add("SQL Server and PostgreSQL","bounded adapters","Live SQL Server catalog inspected over LPC. PostgreSQL adapter retains earlier sealed verification.","observed/discovery.json","../fusion/ENGINEERING-RECEIPT.json")
    add("Visual Studio Community","verified","Compiled and executed synthetic C++ with warnings as errors; both Brier scores matched.","observed/experiment.json","forecast.cpp")
    add("Visual Studio Build Tools","installed metadata","Separate Build Tools environment script found. This experiment used Community.","observed/host-metadata.json")
    add("SSMS and SQL Tools MCP","prior sealed evidence","SSMS 22.12.1. SQL Tools MCP 3.0.0.0 was cataloged in the prior experiment.","../fusion/observed/ssms.json","../fusion/observed/microsoft-mcp.json")
    add("Microsoft Fusion MCP","verified handshake","Live challenge echoed; returned build matrix is a historical receipt.","observed/connectors.json")
    add("Anaconda MCP","verified","NumPy matrix multiplication independently reproduced paired Brier losses from residuals.","observed/connectors.json")
    add("Scientific MCP and Math Lab","verified","Live stdio statistics agreed with Qwen; Commander rejected an unregistered experiment.","observed/interop.json")
    add("Scientific Instrument Center","linked","Existing 43-card native interface opens from this console.","../fusion/CAPABILITY-REGISTRY.json","console.py")
    add("Write and rollback policy","verified","Expected SHA checked, stale write rejected, rollback restored identical bytes in a fresh local journal.","observed/experiment.json","ledger.py")
    add("Storage and forecast seal","verified scope","252 prior Git blobs and the 180-record forecast seal checked. Child working paths use the validated C: volume.","observed/preservation-before.json","observed/volume-scope.json")
    return dict(schema=1,observed_utc=utc(),mission="DHR-CMD-001",chat="01a24bf8-b9a9-7893-aa7e-3906d1211488",instruments=rows,
                recovered_components=hist["components"],external_service_authority="existing named loopback server and explicit fixed probes only")

import json,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE
def main(action):
    if action=="verify":
        from integrity import verified
        print(json.dumps(verified(),indent=2));return 0
    if action=="reference":
        import statistics as s
        data=json.loads((HERE/"definitions.json").read_bytes());x=data["x"]
        print(json.dumps(dict(mean=s.mean(x),variance_sample=s.variance(x),variance_population=s.pvariance(x),sd_sample=s.stdev(x),sd_population=s.pstdev(x))));return 0
    if action in ("gui","credentials"):
        import tkinter as tk
        root=tk.Tk()
        if action=="gui":
            from center import Center
            Center(root)
        else:
            from credentials import Credentials
            Credentials(root)
        root.mainloop();return 0
    if action=="test":
        import unittest
        suite=unittest.defaultTestLoader.discover(str(HERE),pattern="test_fusion.py")
        return int(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if action=="mcp-smoke":
        return subprocess.call([sys.executable,"-I","-B",str(HERE/"science_mcp_probe.py")])
    dest=HERE/".tmp"/"runs"/uuid.uuid4().hex;dest.mkdir(parents=True)
    print("New local run",dest,flush=True)
    if action=="replay":
        from database_cycle import cycle as db
        from driver_matrix import run as drivers
        from lab import cycle
        from metadata import run as host
        from ssms_research import run as ssms
        from vendor_probe import run as vendor
        from publication import publish
        from labplot_smoke import observe
        from provider_inventory import run as providers
        d=db(dest);drivers(dest);providers(dest);host(dest);rows=cycle(dest)
        from time_series import run as timeseries
        timeseries(dest);observe(dest);ssms(dest);vendor(dest);publish(dest,dest/"CAPABILITY-REGISTRY.json")
        return int(any(d["probes"][k]["result"]["status"]!="verified" for k in ("postgresql","sqlserver")) or rows["sqlite"]["status"]!="verified" or any(v["status"]=="contradicted" for v in rows.values()))
    if action=="database":
        from database_cycle import cycle
        from driver_matrix import run
        from provider_inventory import run as providers
        report=cycle(dest);run(dest);providers(dest)
        print(json.dumps({k:v["result"]["status"] for k,v in report["probes"].items()}))
        return 0 if all(report["probes"][k]["result"]["status"]=="verified" for k in ("postgresql","sqlserver")) else 1
    if action=="science":
        from lab import cycle
        rows=cycle(dest,local_db=False)
        return int(rows["sqlite"]["status"]!="verified" or any(v["status"]=="contradicted" for v in rows.values()))
    if action=="ssms":
        from ssms_research import run
        from vendor_probe import run as vendor
        run(dest);return int(vendor(dest)["status"]!="catalog_verified")
    if action=="gui-smoke":
        return subprocess.call([sys.executable,"-I","-B",str(HERE/"center.py"),"--smoke",str(dest/"center.png")])
    if action=="gpu-viewer":
        from viewer import view
        return int(not view())
    raise ValueError("unregistered action")
if __name__=="__main__":sys.exit(main(sys.argv[1]))

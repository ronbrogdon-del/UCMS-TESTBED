"""Gas-electric seam testbed: rebuild the settled starting state and check it against the recorded runs (UCMS).
Steps (each skipped if already done; progress is saved to ges_checkpoint.zip after every step):
  1. find Texas7k_Gas.json among the uploaded files (a zip from the Texas A&M page is fine)
  2. convert with t7k_to_gts.py (... 1000 2 k); conversion_log.json must equal records/conversion_log.json
  3. 4-hour spin-up, then eleven 12-hour chunks (to 136 h), same settings as long_spin.sh / long_spin_ext.sh
  4. compare each chunk's weakest margin with records/longspin_drift.csv and longspin_ext_drift.csv
  5. rerun tuning case T03 (24 h) and compare it minute by minute with records/tune1/T03_strain_med_by_minute.csv
  6. write testbed_state.zip (converted case + 136-hour state + Texas7k_Gas.json + REPLICATION_REPORT.md)
Usage: python3 ges_replicate.py [search_dir=.]"""
import csv, glob, hashlib, json, os, shutil, subprocess, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ges_setup import ROOT, EXP, julia

HERE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
CKPT = os.path.join(HERE, "ges_checkpoint.zip")
FLOOR = 2901.3
NODES_A = "44,45,46,55,56,57,58,60,61,62,63,64,65,82,83,85,88,95,112"          # long_spin.sh (chunks 1-6)
NODES_B = "1,2,3,4,5,6,7,8,9,10,11,12,13,14,16,19,20,21,23,24,25,26,27,30,31,32,33,34,36,37,38"  # long_spin_ext.sh (7-11)
TOL_KPA = 0.05
T7K_SHA = "8051de2894b624e3bc2eb36d6b742d59a52da4acc66dcd516899be3e71de7b51"   # the copy that reproduces records/conversion_log.json
R = lambda *p: os.path.join(ROOT, *p)
report = []
def say(s): print(s, flush=True); report.append(s)

def py(args):
    r = subprocess.run([sys.executable, "-I"] + args, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit("FAILED: " + " ".join(args) + "\n" + (r.stderr or r.stdout)[-1500:])
    return r.stdout

def save_ckpt():
    keep = glob.glob(R("spin", "ic_final.json")) + glob.glob(R("longspin", "chunk*", "ic_final.json")) + \
           glob.glob(R("longspin", "chunk*", "track.json")) + glob.glob(R("longspin", "chunk*", "wall_s.txt"))
    with zipfile.ZipFile(CKPT + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        for f in keep: z.write(f, os.path.relpath(f, ROOT))
    os.replace(CKPT + ".tmp", CKPT)

def restore_ckpt():
    for f in glob.glob(os.path.join(HERE, "ges_checkpoint*.zip")):
        with zipfile.ZipFile(f) as z: z.extractall(ROOT)
        print("restored progress from", os.path.basename(f))

def find_texas7k():
    dst = R("t7k_raw", "Texas7k_Gas.json")
    if os.path.exists(dst): return dst
    os.makedirs(R("t7k_raw"), exist_ok=True)
    for f in glob.glob(os.path.join(HERE, "**", "*"), recursive=True):
        if os.path.basename(f) == "Texas7k_Gas.json":
            shutil.copy(f, dst); return dst
        if f.lower().endswith(".zip") and "checkpoint" not in f and "testbed_state" not in f:
            stack = [zipfile.ZipFile(f)]
            while stack:                      # the dataset zip may contain further zips
                z = stack.pop()
                for n in z.namelist():
                    if n.endswith("Texas7k_Gas.json"):
                        open(dst, "wb").write(z.read(n)); return dst
                    if n.lower().endswith(".zip"):
                        import io; stack.append(zipfile.ZipFile(io.BytesIO(z.read(n))))
    try:                                  # fall back to the copy kept in the repository (checked by SHA-256)
        import urllib.request
        b = urllib.request.urlopen("https://raw.githubusercontent.com/ronbrogdon-del/UCMS-TESTBED/main/data/Texas7k_Gas.json").read()
        if hashlib.sha256(b).hexdigest() == T7K_SHA:
            open(dst, "wb").write(b); print("Texas7k_Gas.json fetched from the repository"); return dst
    except Exception:
        pass
    raise SystemExit("Texas7k_Gas.json not found. Upload it, or the dataset zip from https://electricgrids.engr.tamu.edu/7k-electric-gas/")

def patch(d, hours, out_dt):
    H = hours * 3600   # identical to the inline patch in long_spin.sh / long_spin_ext.sh
    p = json.load(open(d + "/params.json")); sp = p["simulation_params"]
    sp["Final time"] = H; sp["Save final state"] = 1.0; sp["Output dt"] = out_dt
    json.dump(p, open(d + "/params.json", "w"))
    bc = json.load(open(d + "/bc.json"))
    for sec in bc.values():
        for v in sec.values():
            v["time"] = [0, H]
            for key in ("value", "control_type"):
                if key in v: v[key] = [v[key][0], v[key][0]]
    json.dump(bc, open(d + "/bc.json", "w"))

def margins(track):
    t = json.load(open(track)); series = list(t["nodes"].values())
    w = lambda i: min(s[i] for s in series) / 1000 - FLOOR
    return round(w(0), 2), round(w(-1), 2)

def main():
    restore_ckpt()
    src = find_texas7k()
    say(f"Texas7k_Gas.json SHA-256 {hashlib.sha256(open(src,'rb').read()).hexdigest()}")
    # 2. convert and compare the conversion log
    if not os.path.exists(R("gts_t7k_k", "network.json")):
        py(["scripts/t7k_to_gts.py", "t7k_raw/Texas7k_Gas.json", "gts_t7k_k", "1000", "2", "k"])
    mine, rec = json.load(open(R("gts_t7k_k", "conversion_log.json"))), json.load(open(os.path.join(EXP, "records", "conversion_log.json")))
    if mine != rec:
        diff = [k for k in set(mine) | set(rec) if mine.get(k) != rec.get(k)]
        raise SystemExit(f"STOP: conversion differs from the record in {diff}. The dataset is not the version the testbed used.")
    say("Conversion: identical to records/conversion_log.json (2,428 nodes, 2,472 pipes, 32 compressors)")
    # 3. spin-up
    if not os.path.exists(R("spin", "ic_final.json")):
        shutil.rmtree(R("spin"), ignore_errors=True); shutil.copytree(R("gts_t7k_k"), R("spin")); patch(R("spin"), 4, 1800.0)
        t0 = time.time(); julia(["scripts/spin.jl", "spin"], R("spin.log")); save_ckpt()
        print(f"4-hour spin-up done in {(time.time()-t0)/60:.0f} min", flush=True)
    rows = {}
    for f in ("longspin_drift.csv", "longspin_ext_drift.csv"):
        for r in csv.reader(open(os.path.join(EXP, "records", f))):
            if r[0].isdigit(): rows[int(r[0])] = (float(r[3]), float(r[4]))
    worst_b = 0.0
    for k in range(1, 12):
        d = R("longspin", f"chunk{k}"); prev = R("spin", "ic_final.json") if k == 1 else R("longspin", f"chunk{k-1}", "ic_final.json")
        if not (os.path.exists(d + "/ic_final.json") and os.path.exists(d + "/track.json")):
            keep = {}
            for fn in ("ic_final.json", "track.json"): pass
            shutil.rmtree(d, ignore_errors=True); shutil.copytree(R("gts_t7k_k"), d); shutil.copy(prev, d + "/ic.json"); patch(d, 12, 1800.0)
            t0 = time.time(); julia(["scripts/spin_chunk.jl", d, NODES_A if k <= 6 else NODES_B], d + ".log")
            open(d + "/wall_s.txt", "w").write(str(time.time() - t0)); save_ckpt()
        a, b = margins(d + "/track.json"); ra, rb = rows[k]; dev = max(abs(a - ra), abs(b - rb))
        if k >= 7: worst_b = max(worst_b, dev)
        wall = float(open(d + "/wall_s.txt").read()) / 60 if os.path.exists(d + "/wall_s.txt") else float("nan")
        say(f"chunk {k:2d} ({4+12*(k-1)}-{4+12*k} h): margin {a:.2f} -> {b:.2f} kPa; recorded {ra:.2f} -> {rb:.2f}; "
            f"difference {dev:.2f} kPa{' (informational)' if k <= 6 else ''}; {wall:.0f} min")
    if worst_b > TOL_KPA:
        raise SystemExit(f"STOP: settled state differs from the record by {worst_b:.2f} kPa (limit {TOL_KPA}).")
    say(f"Spin-up: chunks 7-11 match the record within {worst_b:.2f} kPa (limit {TOL_KPA})")
    # 5. rerun tuning case T03 and compare minute by minute
    case = "tune1/T03_strain_med"; out = R(case + ".out.json")
    if not os.path.exists(out):
        py(["scripts/make_case.py", "gts_t7k_k", "longspin/chunk11/ic_final.json", "t7k_raw/Texas7k_Gas.json", case,
            "600", "1.0", "7", "9", "24", "60", "cap"])
        t0 = time.time(); julia(["scripts/coupled_run.jl", case, "elec/coupling_data.json", case + ".out.json", "uri", "60"], R(case + ".log"))
        open(R(case + ".wall_s.txt"), "w").write(str(time.time() - t0))
    py(["scripts/export_coupled_record.py", case + ".out.json", case + "_rerun"])
    import pandas as pd
    a = pd.read_csv(R(case + "_rerun_by_minute.csv")); b = pd.read_csv(os.path.join(EXP, "records", "tune1", "T03_strain_med_by_minute.csv"))
    assert len(a) == len(b), f"T03 rows {len(a)} vs recorded {len(b)}"
    dm = (a["weakest_plant_margin_kPa"] - b["weakest_plant_margin_kPa"]).abs().max()
    drb = (a["plants_runback"] - b["plants_runback"]).abs().max()
    ev_a = json.load(open(R(case + "_rerun_events.json")))["events_s"]
    ev_b = json.load(open(os.path.join(EXP, "records", "tune1", "T03_strain_med_events.json")))["events_s"]
    wall = float(open(R(case + ".wall_s.txt")).read()) / 60
    say(f"T03 rerun (24 h): weakest-margin max difference {dm:.3f} kPa over {len(a)} minutes; runback count difference {drb}; "
        f"events {ev_a} vs recorded {ev_b}; run time {wall:.0f} min")
    if dm > TOL_KPA or drb != 0:
        raise SystemExit("STOP: the T03 rerun does not reproduce the recorded run.")
    say(f"Estimated blind build time: 17 runs x 36 h = about {17*wall*1.5/60:.0f} h on one core; divide by the number of cores")
    say("REPLICATION PASSED")
    # 6. package
    rep = "# Gas-electric seam testbed: replication report\n\nRepository tag blind-test-amend-1 (a43b8b6); GasTranSim 4a21da8; Julia 1.13.4.\n\n" + \
          "\n".join("- " + s for s in report) + "\n"
    open(R("REPLICATION_REPORT.md"), "w").write(rep)
    files = glob.glob(R("gts_t7k_k", "*")) + [R("longspin", "chunk11", "ic_final.json"), R("t7k_raw", "Texas7k_Gas.json"), R("REPLICATION_REPORT.md")]
    zp = os.path.join(HERE, "testbed_state.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files: z.write(f, os.path.relpath(f, ROOT))
    shutil.copy(R("REPLICATION_REPORT.md"), os.path.join(HERE, "REPLICATION_REPORT.md"))
    print("testbed_state.zip SHA-256", hashlib.sha256(open(zp, "rb").read()).hexdigest())

if __name__ == "__main__":
    main()

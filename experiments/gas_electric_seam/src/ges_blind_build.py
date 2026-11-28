"""Blind test (protocol Section 2C, Amendment 1): build the sealed scenarios and the 200 coded SCFL inputs (UCMS).
Prints counts and progress only, no scenario details. Run 28 Nov 2026 by the engine operator, unattended, on a rented
machine (decision recorded in records/blind/BUILD_NOTE.md); the scenario details stay in builder_sealed.zip.
Needs nothing uploaded: testbed_state.zip is fetched from the repository and checked against its replication fingerprint.
  1. regenerate the key with the frozen draw script from the published drand randomness; check its SHA-256 against DRAW_RECORD.md
  2. build each distinct physics case with make_case.py / add_failure.py (36 h, capped supply, Uri loop) and run
     coupled_run.jl, several at a time; each finished run is saved to blind_runs_checkpoint.zip (encrypted)
  3. write SCFL_blind1_inputs.zip: 200 folders INPUT_<code> (series.csv, series_manifest.csv, scan_config.json),
     the same series rule, sampling, noise model and config as the tuning packages; noise seed from the key
  4. write builder_sealed.zip: the key and per-run records for scoring, forwarded unopened to the key holder
Usage: python3 ges_blind_build.py [workers]"""
import glob, hashlib, io, json, math, os, shutil, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ges_setup import ROOT, EXP, julia

KEY_SHA = "1fbe54c83b8bae0eaeeff535a89aac64d3368c93868aa08217473c53c70124a1"
COMMIT = "a43b8b6"
PKG = "SCFL_blind1_inputs"
HERE = os.path.abspath(".")
WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else (os.cpu_count() or 2)
DRAND_RANDOMNESS = "e4aa2bb1e615096bd8f1c072612fd37870d819665ffe5c387763db119aea06b5"   # round 6679406, DRAW_RECORD.md
DRAW_SHA = "2860b7b48107c9980066834f06d55db756a64dc4f19215f2076ce6e5f8712dff"          # src/blind_draw.py at the freeze
STATE_URL = "https://raw.githubusercontent.com/ronbrogdon-del/UCMS-TESTBED/main/experiments/gas_electric_seam/records/replication/testbed_state.zip"
STATE_SHA = "770b5a405316b170882735b5989dd36b134d749005416c48496980ea32147401"         # records/replication/README.md
CKPT = os.path.join(HERE, "builder_checkpoint.zip")
R = lambda *p: os.path.join(ROOT, *p)
PREC = "blind pool; precedents in records/compressor_failure/precedents.md"

def py(args):
    r = subprocess.run([sys.executable, "-I"] + args, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit("FAILED: " + args[0] + "\n" + (r.stderr or r.stdout)[-1500:])

def sealed_write(path, members):
    with zipfile.ZipFile(path + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members: z.writestr(name, data)
    os.replace(path + ".tmp", path)

def get_state():
    p = os.path.join(HERE, "testbed_state.zip")
    if not os.path.exists(p):
        import urllib.request
        open(p, "wb").write(urllib.request.urlopen(STATE_URL).read())
    got = hashlib.sha256(open(p, "rb").read()).hexdigest()
    if got != STATE_SHA: raise SystemExit("STOP: testbed_state.zip does not match the replication fingerprint (" + got + ")")
    print("testbed_state.zip matches the replication fingerprint")
    return p

def load_key():
    draw = os.path.join(EXP, "src", "blind_draw.py")
    if hashlib.sha256(open(draw, "rb").read()).hexdigest() != DRAW_SHA: raise SystemExit("STOP: blind_draw.py differs from the freeze.")
    kd = R("blind_key"); os.makedirs(kd, exist_ok=True)
    r = subprocess.run([sys.executable, "-I", draw, DRAND_RANDOMNESS, kd], capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit("FAILED: blind_draw.py\n" + (r.stderr or r.stdout)[-1500:])
    raw = open(os.path.join(kd, "SEALED_answer_key.json"), "rb").read()
    if hashlib.sha256(raw).hexdigest() != KEY_SHA: raise SystemExit("STOP: key does not match the fingerprint in DRAW_RECORD.md.")
    print("answer key regenerated; fingerprint matches DRAW_RECORD.md (not displayed)")
    return json.loads(raw), raw

def physics(s):
    """Distinct physics case for a scenario: (radius, ramp, start, failure) or control."""
    if s["kind"] == "control": return ("control",)
    f = s["failure"]
    return (s["radius_km"], s["ramp_h"], s["strain_start_h"],
            None if f is None else (f["station"], tuple(f["comps"]), f["mode"], f["t_fail_h"]))

def build_case(rid, s, H):
    case = f"blind/{rid}"
    if s["kind"] == "control":
        py(["scripts/make_case.py", "gts_t7k_k", "longspin/chunk11/ic_final.json", "t7k_raw/Texas7k_Gas.json", case,
            "0", "0", "7", "7", str(H), "60", "cap"])
    else:
        st = s["strain_start_h"]
        py(["scripts/make_case.py", "gts_t7k_k", "longspin/chunk11/ic_final.json", "t7k_raw/Texas7k_Gas.json", case,
            str(s["radius_km"]), "1.0", repr(st), repr(st + s["ramp_h"]), str(H), "60", "cap"])
        f = s["failure"]
        if f is not None:
            py(["scripts/add_failure.py", case, f["station"], ",".join(map(str, f["comps"])), f["mode"], repr(f["t_fail_h"]), "300", PREC])
    return case

def main():
    with zipfile.ZipFile(get_state()) as z: z.extractall(ROOT)
    assert "REPLICATION PASSED" in open(R("REPLICATION_REPORT.md")).read(), "testbed_state.zip has no passed replication"
    key, key_raw = load_key(); H = key["pre_h"] + key["window_h"]
    groups = {}
    for s in key["scenarios"]: groups.setdefault(physics(s), []).append(s)
    runs = {f"R{i+1:02d}": v for i, v in enumerate(groups.values())}
    sid2run = {s["scenario_id"]: rid for rid, v in runs.items() for s in v}
    print(f"{len(key['scenarios'])} scenarios -> {len(runs)} distinct simulator runs of {H} h; {len(key['inputs'])} inputs")
    os.makedirs(R("blind"), exist_ok=True)
    done = {}
    if os.path.exists(CKPT):
        with zipfile.ZipFile(CKPT) as z:
            for n in z.namelist(): open(R("blind", n), "wb").write(z.read(n)); done[n.split(".")[0]] = R("blind", n)
        print("restored", len(done), "finished runs from checkpoint")
    todo = [rid for rid in runs if rid not in done]
    def one(rid):
        case = build_case(rid, runs[rid][0], H); t0 = time.time()
        julia(["scripts/coupled_run.jl", case, "elec/coupling_data.json", case + ".out.json", "uri", "60"], R(case + ".log"))
        return rid, R(case + ".out.json"), time.time() - t0
    t_start = time.time()
    with ThreadPoolExecutor(WORKERS) as ex:
        for fut in as_completed([ex.submit(one, r) for r in todo]):
            rid, out, wall = fut.result(); done[rid] = out
            sealed_write(CKPT, [(os.path.basename(p), open(p, "rb").read()) for p in done.values()])
            print(f"run {len(done)}/{len(runs)} finished ({wall/60:.0f} min); elapsed {(time.time()-t_start)/3600:.1f} h; progress saved", flush=True)
    # inputs: same rule, sampling, noise model and config as build_scfl_inputs_tune.py
    NOISE_SD, FLOOR, PRE_H = 1.4, 2901.3, float(key["pre_h"])
    MCOLS = ["Series", "What it measures", "System of record", "Units", "Cadence", "Start", "End", "Time zone", "Role", "Notes",
             "File", "Timestamp column", "Value column"]
    raw = json.load(open(R("t7k_raw", "Texas7k_Gas.json"))); nodes = {n["number"]: n for n in raw["nodes"]}
    cd = json.load(open(R("elec", "coupling_data.json")))
    def km(a, b, c, d):
        p1, p2 = math.radians(a), math.radians(c); dp, dl = p2 - p1, math.radians(d - b)
        return 2 * 6371 * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
    grp = sorted(int(k) for k in cd["plants"] if km(29.7604, -95.3698, nodes[int(k)]["lat"], nodes[int(k)]["lon"]) <= 80)
    cols = [f"P_node{n}" for n in grp]
    START = pd.Timestamp("2030-01-01 00:00")
    SOR = "GasTranSim.jl on Texas7k combined electric-gas test case, coupled loop (ucms-testbed commit %s)" % COMMIT
    series = {}
    for rid, f in done.items():
        r = json.load(open(f)); t = np.array(r["t_s"])
        grid = np.arange(0.0, float(r["scenario"]["horizon_s"]) + 1.0, 300.0)
        keep = np.array([int(np.argmin(np.abs(t - g))) for g in grid]); assert np.max(np.abs(t[keep] - grid)) < 60.0
        df = pd.DataFrame({c: np.array(r["pressure_kPa"][str(n)])[keep] for c, n in zip(cols, grp)})
        df.index = START + pd.to_timedelta(grid, unit="s"); df.index.name = "timestamp"; series[rid] = df
    out = os.path.join(HERE, "blind_out"); shutil.rmtree(out, ignore_errors=True); folders = []
    for x in key["inputs"]:
        df = series[sid2run[x["scenario_id"]]]
        v = df + np.random.default_rng(x["noise_seed"]).normal(0.0, NOISE_SD, size=df.shape)
        assert not v.isna().any().any()
        v["Weakest_plant_pressure"] = v[cols].min(axis=1); v["Min_delivery_pressure"] = FLOOR
        name = f"INPUT_{x['code']}"; d_ = os.path.join(out, "inputs", name); os.makedirs(d_)
        v.round(4).to_csv(os.path.join(d_, "series.csv"))
        base = {"System of record": SOR, "Units": "kPa", "Cadence": "5-min", "Start": "", "End": "", "Time zone": "UTC",
                "File": "series.csv", "Timestamp column": "timestamp"}
        rows = [dict(base, **{"Series": c, "What it measures": f"Gas pressure at plant gas node {n} (substation {nodes[n]['sub']}, {cd['plants'][str(n)]['sub_name']})",
                              "Role": "State series", "Notes": f"blind input {x['code']}; declared sensor noise sd {NOISE_SD} kPa", "Value column": c})
                for c, n in zip(cols, grp)]
        rows.append(dict(base, **{"Series": "Weakest_plant_pressure", "What it measures": f"Lowest gas pressure across the {len(grp)} Houston plant nodes at each step",
                                  "Role": "Load / driver", "Notes": f"derived: row minimum of the {len(grp)} state series", "Value column": "Weakest_plant_pressure"}))
        rows.append(dict(base, **{"Series": "Min_delivery_pressure", "What it measures": "Minimum gas-turbine fuel supply pressure (constant)", "Role": "Load / driver",
                                  "System of record": "OEM natural-gas fuel specification (PSO Comanche RFP, Appendix C Att. 4): 2.8-5 MPag at GT package inlet; low end used",
                                  "Notes": "2.8 MPag + 101.3 kPa = 2901.3 kPa abs", "Value column": "Min_delivery_pressure"}))
        pd.DataFrame(rows)[MCOLS].to_csv(os.path.join(d_, "series_manifest.csv"), index=False)
        cfg = {"state_series": cols, "period": "D", "margin": {"plus": ["Weakest_plant_pressure"], "minus": ["Min_delivery_pressure"]},
               "shift": {"mode": "fixed", "baseline_start": str(START), "baseline_end": str(START + pd.Timedelta(hours=PRE_H) - pd.Timedelta(minutes=5)),
                         "search_from": str(START + pd.Timedelta(hours=PRE_H))}}
        json.dump(cfg, open(os.path.join(d_, "scan_config.json"), "w"), indent=2); folders.append(name)
    prov = {"package": PKG, "commit": COMMIT, "status": "sealed blind test (protocol Section 2C, Amendment 1)",
            "answer_key_sha256": KEY_SHA, "inputs": len(folders), "hours": H, "pre_window_h": PRE_H,
            "operator_settings": "package defaults; no private settings file", "state_series_rule": "plant gas nodes within 80 km of downtown Houston (29.7604, -95.3698)",
            "state_nodes": grp, "noise_sd_kPa": NOISE_SD, "cadence": "5-min"}
    json.dump(prov, open(os.path.join(out, "inputs", "PROVENANCE.json"), "w"), indent=1)
    zp = os.path.join(HERE, PKG + ".zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in ["inputs/PROVENANCE.json"] + [f"inputs/{n}/{fn}" for n in folders for fn in ("series.csv", "series_manifest.csv", "scan_config.json")]:
            zi = zipfile.ZipInfo(p, (2030, 1, 1, 0, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, open(os.path.join(out, p), "rb").read())
    zsha = hashlib.sha256(open(zp, "rb").read()).hexdigest()
    # sealed truth: per-run public-format records + run fingerprints
    mem = []
    for rid, f in sorted(done.items()):
        py(["scripts/export_coupled_record.py", f, R("blind", rid + "_record")])
        for suf in ("_by_minute.csv", "_events.json"):
            mem.append((rid + "_record" + suf, open(R("blind", rid + "_record" + suf), "rb").read()))
    idx = {"runs": {rid: {"scenarios": [s["scenario_id"] for s in v], "out_sha256": hashlib.sha256(open(done[rid], "rb").read()).hexdigest()}
                    for rid, v in runs.items()}, "inputs_zip_sha256": zsha, "answer_key_sha256": KEY_SHA}
    mem.append(("TRUTH_INDEX.json", json.dumps(idx, indent=1).encode()))
    mem.append(("SEALED_answer_key.json", key_raw))
    sealed_write(os.path.join(HERE, "builder_sealed.zip"), mem)
    os.remove(CKPT); shutil.rmtree(R("blind_key"))
    shutil.rmtree(out)
    print(f"\n{len(folders)} inputs written to {PKG}.zip")
    print(f"{PKG}.zip SHA-256 {zsha}")
    print("builder_sealed.zip written: forward it unopened to the key holder")

if __name__ == "__main__":
    main()

"""Score the blind test (protocol Section 2C). Run from experiments/gas_electric_seam: python3 -I src/score_blind.py
Reads records/blind/results/{SEALED_answer_key.json,TRUTH_INDEX.json,sim_records/,baseline_alarms.csv} and records/blind/blind1_gate_times.csv."""
import os
RES = "records/blind/results"
import json, pandas as pd, numpy as np
key = json.load(open(f"{RES}/SEALED_answer_key.json")); idx = json.load(open(f"{RES}/TRUTH_INDEX.json"))
T0 = pd.Timestamp("2030-01-01 00:00")
scen = {s["scenario_id"]: s for s in key["scenarios"]}
sid2run = {sid: rid for rid, v in idx["runs"].items() for sid in v["scenarios"]}
runback = {}; trip = {}
for rid in idx["runs"]:
    r = pd.read_csv(f"{RES}/sim_records/{rid}_record_by_minute.csv")
    rb = r[r.plants_runback > 0]; runback[rid] = None if rb.empty else T0 + pd.Timedelta(seconds=float(rb.t_s.iloc[0]))
    tp = r[r.plants_trip > 0]; trip[rid] = None if tp.empty else T0 + pd.Timedelta(seconds=float(tp.t_s.iloc[0]))
g = pd.read_csv("records/blind/blind1_gate_times.csv").set_index("code")
a = pd.read_csv(f"{RES}/baseline_alarms.csv"); a["code"] = a.input.str[6:]; a = a.set_index("code")
rows = []
for x in key["inputs"]:
    s = scen[x["scenario_id"]]; rid = sid2run[x["scenario_id"]]; c = x["code"]
    gt = g.loc[c, "gate_time"]; gt = None if pd.isna(gt) else pd.Timestamp(gt)
    d = dict(code=c, scenario=x["scenario_id"], kind=s["kind"], run=rid, gate=gt, runback=runback[rid], trip=trip[rid])
    for m in ("B0", "B1", "B2", "B3"):
        v = a.loc[c, m]; d[m] = None if pd.isna(v) or v == "" else pd.Timestamp(v)
    if s["kind"] == "strain":
        d["strain_start"] = T0 + pd.Timedelta(hours=s["strain_start_h"])
        f = s["failure"]; d["failure"] = None if f is None else f"{f['station']} {f['mode']}"
    rows.append(d)
df = pd.DataFrame(rows); S = df[df.kind == "strain"]; C = df[df.kind == "control"]
out = {}
out["c1_gate_opens_strain"] = int(S.gate.notna().sum()); out["c1_pass"] = out["c1_gate_opens_strain"] >= 152
out["c2_control_gates"] = int(C.gate.notna().sum()); out["c2_pass"] = out["c2_control_gates"] <= 1
R = S[S.runback.notna()]
ok3 = R.gate.notna() & (R.gate < R.runback)
out["c3_scenarios_with_runback"] = int(R.scenario.nunique()); out["c3_inputs"] = len(R); out["c3_gate_before_runback"] = int(ok3.sum()); out["c3_pass"] = bool(ok3.all())
lead = (R.runback - R.gate).dt.total_seconds() / 3600
out["c3_lead_h_median"] = round(float(lead.median()), 2); out["c3_lead_h_min"] = round(float(lead.min()), 2); out["c3_lead_h_max"] = round(float(lead.max()), 2)
B = S[S.B0.notna()]; ok4 = B.gate.notna() & (B.gate < B.B0)
out["q1_inputs_B0_sounds"] = len(B); out["q1_gate_before_B0"] = int(ok4.sum()); out["q1_share"] = round(ok4.mean(), 4) if len(B) else None; out["q1_pass"] = bool(len(B) and ok4.mean() >= 0.95)
out["q1_lead_h_median"] = round(float(((B.B0 - B.gate).dt.total_seconds() / 3600).median()), 2)
gate_false = int(C.gate.notna().sum())
for m in ("B1", "B2", "B3"):
    earlier = S.gate.notna() & (S[m].isna() | (S.gate < S[m]))
    both = S.gate.notna() & S[m].notna()
    diff = ((S[m] - S.gate)[both]).dt.total_seconds() / 60
    fm = int(C[m].notna().sum())
    out[f"q2_{m}"] = dict(gate_earlier=int(earlier.sum()), of=len(S), share=round(earlier.mean(), 4),
                          ties=int((both & (S.gate == S[m])).sum()), median_diff_min=float(diff.median()),
                          method_fired_strain=int(S[m].notna().sum()), false_alarms_method=fm, false_gates_gate=gate_false,
                          adds_value=bool(earlier.mean() > 0.5 and gate_false <= fm))
json.dump(out, open(f"{RES}/score_summary.json", "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str))
# per-scenario table
per = df.groupby("scenario").agg(kind=("kind", "first"), run=("run", "first"), failure=("failure", "first"), n=("code", "size"),
      gated=("gate", lambda v: int(v.notna().sum())), gate_h_med=("gate", lambda v: None if v.isna().all() else round(float(((v.dropna() - T0).dt.total_seconds() / 3600).median()), 2)),
      runback_h=("runback", lambda v: None if v.isna().all() else round((v.iloc[0] - T0).total_seconds() / 3600, 2)),
      B0_h_med=("B0", lambda v: None if v.isna().all() else round(float(((v.dropna() - T0).dt.total_seconds() / 3600).median()), 2)))
sc = pd.DataFrame([dict(scenario=k, strain_start_h=v.get("strain_start_h"), ramp_h=v.get("ramp_h"), radius_km=v.get("radius_km")) for k, v in scen.items()]).set_index("scenario")
per = per.join(sc); per.to_csv(f"{RES}/score_by_scenario.csv"); print(per.to_string())
df.to_csv(f"{RES}/score_by_input.csv", index=False)

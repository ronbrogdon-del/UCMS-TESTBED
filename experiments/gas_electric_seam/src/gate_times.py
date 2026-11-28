import zipfile, json, io, sys, re
import pandas as pd, numpy as np
rule = json.load(open(sys.argv[1]))["gate"]; z = zipfile.ZipFile(sys.argv[2])
thr, k, start_h = rule["z_threshold"], rule["consecutive_samples"], rule["search_from_h"]
assert rule["direction"] == "below"
rows = []
for n in sorted(x for x in z.namelist() if x.endswith("measure_output/operators_by_step.csv")):
    code = re.search(r"INPUT_([A-Z0-9]{6})/", n).group(1)
    s = pd.read_csv(io.BytesIO(z.read(n)), index_col=0, parse_dates=True)["SHIFT_z"]
    t0 = s.index[0]; s = s[s.index >= t0 + pd.Timedelta(hours=start_h)]
    hit = (s <= thr).astype(int).values; g = None
    for i in range(len(hit) - k + 1):
        if hit[i:i + k].all(): g = s.index[i]; break
    rows.append(dict(code=code, gate_time=None if g is None else str(g), gate_h=None if g is None else round((g - t0).total_seconds() / 3600, 4), n_steps=len(s)))
df = pd.DataFrame(rows); df.to_csv(sys.argv[3], index=False)
print(len(df), "inputs; gate opened in", df.gate_h.notna().sum(), "; shut in", df.gate_h.isna().sum(), "; steps per input", sorted(set(df.n_steps)))

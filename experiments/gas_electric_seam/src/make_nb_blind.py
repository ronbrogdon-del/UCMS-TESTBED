import json
def md(s): return {"cell_type":"markdown","metadata":{},"source":s}
def code(s): return {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":s}
def nb(cells): return {"cells":cells,"metadata":{"kernelspec":{"name":"python3","display_name":"Python 3"},"language_info":{"name":"python"}},"nbformat":4,"nbformat_minor":5}
src = {n: open(n).read() for n in ("ges_setup.py","ges_blind_build.py")}
HDR = "Upstream Coherence Measurement Stratum (UCMS) | Ronald L. Brogdon | ORCID: https://orcid.org/0009-0009-0507-2971"
# ---------- Notebook 3 template: standard four-cell measurement run (engine operator) ----------
nb3 = nb([
md(f"""# SCFL Gas–Electric Seam: Blind Test (protocol Section 2C, Amendment 1)
{HDR}

Frozen engine v1.1.0, **package-default settings; no private settings file** (protocol Section 2C). 200 inputs labelled by code only; the answer key stays sealed until the readings are returned.

Every input is 36 hours: 00:00–06:00 is the settled baseline, the test window runs 06:00–36:00.

1. **Upload** `scfl_measure.py`, `scfl_ingest_qc.py` and `SCFL_blind1_inputs.zip`.
2. **Check** the engine is the frozen v1.1.0 and the inputs are the sealed package.
3. **Run** ingest QC and the engine on all 200 inputs.
4. **Save:** fingerprint the outputs and download them."""),
code("""# Cell 1: upload the two engine files and the inputs zip
import os, glob, shutil
from google.colab import files
files.upload()
want = {'scfl_measure.py': 'measure', 'scfl_ingest_qc.py': 'ingest', 'SCFL_blind1_inputs.zip': 'blind1'}
for name, key in want.items():
    if os.path.exists(name): continue
    found = [f for f in glob.glob('*') if key in f.lower().replace(' ', '_') and f != name and f.lower().endswith(name.rsplit('.', 1)[1])]
    if found: shutil.copy(sorted(found)[-1], name); print('renamed', sorted(found)[-1], '->', name)
missing = [n for n in want if not os.path.exists(n)]
print('Missing:', missing) if missing else print('All three files present. Run Cell 2.')"""),
code("""# Cell 2: confirm the frozen engine (line endings normalized, as in the freeze) and the sealed inputs package
import hashlib
def h(p): return hashlib.sha256(open(p,'rb').read().replace(b'\\r\\n', b'\\n')).hexdigest()
FROZEN = {'scfl_measure.py': '233d9d9c154639c3e7c4fcc0f57bc2044cfe313e17f89d09bed9610a61e5b020',
          'scfl_ingest_qc.py': '50a9ebc2a860fe0a8b82eb7d716e0dce13432bda89ea0fb5768d535ccb8eaa3b'}
ok = True
for f, want_h in FROZEN.items():
    got = h(f); print(f, 'MATCH' if got == want_h else 'MISMATCH ' + got); ok &= got == want_h
zh = hashlib.sha256(open('SCFL_blind1_inputs.zip','rb').read()).hexdigest()
print('inputs package', 'MATCH' if zh == 'ZIPHASH' else 'MISMATCH ' + zh); ok &= zh == 'ZIPHASH'
print('Frozen engine and sealed inputs confirmed. Run Cell 3.' if ok else 'STOP: does not match the freeze.')"""),
code("""# Cell 3: run ingest QC and the engine on every input (package defaults; no private settings)
import zipfile, subprocess, json, os, glob
zipfile.ZipFile('SCFL_blind1_inputs.zip').extractall('.')
ING, ENG = os.path.abspath('scfl_ingest_qc.py'), os.path.abspath('scfl_measure.py')
for d in sorted(glob.glob('inputs/INPUT_*')):
    q = subprocess.run(['python', ING, 'series_manifest.csv', '--out', 'qc_output'], cwd=d, capture_output=True, text=True)
    try:
        verdict = json.load(open(f'{d}/qc_output/qc_summary.json'))['run']['verdict']
    except Exception:
        print(d, 'INGEST ERROR:', (q.stderr or q.stdout)[-600:]); continue
    print(d, 'ingest:', verdict)
    if verdict != 'READY':
        print((q.stdout or '')[-600:]); continue
    r = subprocess.run(['python', ENG, 'qc_output/aligned_series.csv', 'series_manifest.csv',
                        '--config', 'scan_config.json', '--out', 'measure_output'], cwd=d, capture_output=True, text=True)
    print(d, 'engine:', 'RUN' if r.returncode == 0 else 'ENGINE ERROR: ' + (r.stderr or r.stdout)[-600:])
print('done:', len(glob.glob('inputs/INPUT_*/measure_output/operators_summary.json')), 'of', len(glob.glob('inputs/INPUT_*')), 'inputs measured')"""),
code("""# Cell 4: fingerprint the outputs and download them
import os, glob, zipfile, hashlib
from google.colab import files
out = 'blind1_readings.zip'
lines = []
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob('inputs/INPUT_*/qc_output/*') + glob.glob('inputs/INPUT_*/measure_output/*')):
        if os.path.isfile(f):
            z.write(f); lines.append(f'{hashlib.sha256(open(f,"rb").read()).hexdigest()}  {f}')
open('blind1_fingerprints.txt', 'w').write('\\n'.join(lines) + '\\n')
print(len(lines), 'output files')
files.download(out); files.download('blind1_fingerprints.txt')"""),
])

nb2 = nb([
md(f"""# Blind Test Input Build (protocol Section 2C, Amendment 1)
{HDR}

For a Colab Enterprise runtime with 32 vCPUs (template `ges-blind-32`). **Nothing to upload.** The notebook fetches the replicated testbed state from GitHub and regenerates the sealed key from the published drand value. It checks both against their recorded fingerprints and **never displays scenario details**.

It writes three files:
- `SCFL_blind1_inputs.zip`: 200 inputs named only by code, for measurement
- `SCFL_Blind1_Run.ipynb`: the standard four-cell measurement notebook, with the inputs fingerprint filled in
- `builder_sealed.zip`: the key and simulator records for scoring. **Forward it unopened to the key holder.**

**Time:** about 15 minutes of setup, then about 3–4 hours. Closing the browser does not stop the run. If the runtime restarts, run all cells again and finished simulations are skipped.

**When done:** download the three files, then delete the runtime so billing stops.

Run the cells in order."""),
code("%%writefile ges_setup.py\n" + src["ges_setup.py"]),
code("%%writefile ges_blind_build.py\n" + src["ges_blind_build.py"]),
code("%%writefile nb3_template.json\n" + json.dumps(nb3)),
code("""# Cell 1: install Julia, GasTranSim and the pinned packages (about 10-15 minutes)
import os; print('vCPUs on this machine:', os.cpu_count())
!python3 ges_setup.py"""),
code("""# Cell 2: build the 17 simulations and the 200 coded inputs (about 3-4 hours on 32 vCPUs)
# Prints progress only. Ends with the inputs fingerprint, or a line starting STOP / FAILED.
!python3 -u ges_blind_build.py"""),
code("""# Cell 3: write the measurement notebook, then download the three files
import hashlib, json, os
NB3 = json.loads(open('nb3_template.json').read().replace('ZIPHASH', hashlib.sha256(open('SCFL_blind1_inputs.zip','rb').read()).hexdigest()))
json.dump(NB3, open('SCFL_Blind1_Run.ipynb', 'w'), indent=1)
names = ['SCFL_blind1_inputs.zip', 'SCFL_Blind1_Run.ipynb', 'builder_sealed.zip']
for f in names: print(f, os.path.getsize(f), 'bytes')
try:
    from google.colab import files
    for f in names: files.download(f)
except Exception as e:
    print('Automatic download unavailable here (' + type(e).__name__ + '). Use the Files panel on the left: right-click each file and choose Download.')"""),
])
json.dump(nb2, open("out/GES_Blind1_Build.ipynb", "w"), indent=1)
print("ok")

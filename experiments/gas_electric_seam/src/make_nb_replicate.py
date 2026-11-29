import json, sys
def md(s): return {"cell_type":"markdown","metadata":{},"source":s}
def code(s): return {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":s}
def nb(cells): return {"cells":cells,"metadata":{"kernelspec":{"name":"python3","display_name":"Python 3"},"language_info":{"name":"python"}},"nbformat":4,"nbformat_minor":5}
src = {n: open(n).read() for n in ("ges_setup.py","ges_replicate.py")}
HDR = "Upstream Coherence Measurement Stratum (UCMS) | Ronald L. Brogdon | ORCID: https://orcid.org/0009-0009-0507-2971"
RENAME = """import glob, os, shutil
def fix(name, key):   # browsers rename repeat downloads, e.g. 'testbed_state (1).zip'
    if os.path.exists(name): return True
    f = sorted(x for x in glob.glob('*') if key in x.lower() and x.lower().endswith(name.rsplit('.',1)[1]))
    if f: shutil.copy(f[-1], name); print('renamed', f[-1], '->', name); return True
    return False
"""

# ---------- Notebook 1: replication (anyone may run it) ----------
nb1 = nb([
md(f"""# Gas–Electric Seam Testbed: Replication
{HDR}

Rebuilds the testbed from public sources and checks it against the recorded runs. **Anyone can run this; it contains nothing sealed.**

What it does: installs Julia 1.13.4 and GasTranSim at the pinned commit, takes the repository at tag `blind-test-amend-1`, converts Texas7k, runs the 136-hour spin-up, compares every 12-hour chunk with the recorded drift, and reruns tuning case T03 minute by minute against its record. It stops with a clear message if anything differs.

**Time:** roughly 6–8 hours. Keep the browser tab open. Use Colab Pro or a machine that can stay on.

**Before you start:** download the dataset from https://electricgrids.engr.tamu.edu/7k-electric-gas/ (the "Download Dataset" button). The zip as downloaded is fine.

**If Colab disconnects:** progress is saved to `ges_checkpoint.zip` after every step. Download it from the Files panel (folder icon, left) and upload it in Cell 2 next time, together with the dataset zip. Finished steps are then skipped.

Run the cells in order."""),
code("%%writefile ges_setup.py\n" + src["ges_setup.py"]),
code("%%writefile ges_replicate.py\n" + src["ges_replicate.py"]),
code("""# Cell 2: upload the Texas7k dataset zip (and ges_checkpoint.zip if you are resuming)
from google.colab import files
files.upload()
""" + RENAME + """import zipfile
fix('ges_checkpoint.zip', 'checkpoint')
print('Files here:', [f for f in os.listdir('.') if f.endswith('.zip') or f.endswith('.json')])"""),
code("""# Cell 3: install Julia, GasTranSim and the pinned packages (about 10-15 minutes)
!python3 ges_setup.py"""),
code("""# Cell 4: rebuild and check (several hours). Stops with STOP: ... if anything differs from the record.
!python3 ges_replicate.py ."""),
code("""# Cell 5: download the results
from google.colab import files
files.download('REPLICATION_REPORT.md'); files.download('testbed_state.zip')"""),
])


json.dump(nb1, open("out/GES_Replicate_Testbed.ipynb", "w"), indent=1)
print("ok")

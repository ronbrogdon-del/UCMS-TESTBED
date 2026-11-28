"""Gas-electric seam testbed: rebuild the run environment from public sources (UCMS).
Lays out the same working tree the original runs used (/home/claude), so the repository scripts run unchanged:
  /home/claude/scripts       repository src/ at tag blind-test-amend-1
  /home/claude/tools/jl      Julia 1.13.4 (SHA-256 checked against julialang.org)
  /home/claude/tools/gtsenv  Project.toml + Manifest.toml from the repository (pinned package versions)
  /home/claude/tools/depot   Julia package depot
  /tmp/gts                   GasTranSim.jl at commit 4a21da84e7cb94e3e6ef2b12cbe1d05810d49525
  /home/claude/elec/coupling_data.json   from records/
Safe to run again: finished steps are skipped."""
import hashlib, json, os, shutil, subprocess, sys, tarfile, urllib.request

ROOT = "/home/claude"
REPO_URL = "https://github.com/ronbrogdon-del/UCMS-TESTBED.git"
REPO_TAG, REPO_COMMIT = "blind-test-amend-1", "a43b8b69c59d3df86f8a0c6f85612f0fd7df0a89"
GTS_URL, GTS_COMMIT = "https://github.com/kaarthiksundar/GasTranSim.jl", "4a21da84e7cb94e3e6ef2b12cbe1d05810d49525"
JULIA_VER = "1.13.4"
EXP = os.path.join(ROOT, "repo", "experiments", "gas_electric_seam")
JULIA = os.path.join(ROOT, "tools", "jl", "bin", "julia")
ENV = dict(os.environ, JULIA_DEPOT_PATH=os.path.join(ROOT, "tools", "depot"))

def sh(cmd, **kw):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit(f"FAILED: {cmd}\n{(r.stderr or r.stdout)[-1500:]}")
    return r.stdout

def setup():
    try:
        os.makedirs(os.path.join(ROOT, "tools"), exist_ok=True)
    except PermissionError:                 # some hosted runtimes do not run as root
        sh(f"sudo mkdir -p {ROOT} && sudo chown -R $(id -u):$(id -g) {ROOT}")
        os.makedirs(os.path.join(ROOT, "tools"), exist_ok=True)
    # 1. repository at the pinned tag
    if not os.path.isdir(os.path.join(ROOT, "repo")):
        sh(["git", "clone", "-q", "--depth", "1", "--branch", REPO_TAG, REPO_URL, os.path.join(ROOT, "repo")])
    head = sh(["git", "-C", os.path.join(ROOT, "repo"), "rev-parse", "HEAD"]).strip()
    assert head == REPO_COMMIT, f"repository commit {head} is not {REPO_COMMIT}"
    print("repository:", REPO_TAG, head[:7], "OK")
    if not os.path.isdir(os.path.join(ROOT, "scripts")):
        shutil.copytree(os.path.join(EXP, "src"), os.path.join(ROOT, "scripts"))
    os.makedirs(os.path.join(ROOT, "elec"), exist_ok=True)
    shutil.copy(os.path.join(EXP, "records", "coupling_data.json"), os.path.join(ROOT, "elec", "coupling_data.json"))
    # 2. GasTranSim at the pinned commit
    if not os.path.isdir("/tmp/gts"):
        sh(["git", "clone", "-q", GTS_URL, "/tmp/gts"])
    sh(["git", "-C", "/tmp/gts", "checkout", "-q", GTS_COMMIT])
    print("GasTranSim:", GTS_COMMIT[:7], "OK")
    # 3. Julia, checked against the official SHA-256
    if not os.path.exists(JULIA):
        vj = json.load(urllib.request.urlopen("https://julialang-s3.julialang.org/bin/versions.json"))
        f = [x for x in vj[JULIA_VER]["files"] if x["os"] == "linux" and x["arch"] == "x86_64"
             and x["kind"] == "archive" and x["extension"] == "tar.gz"][0]
        tgz = "/tmp/julia.tar.gz"; urllib.request.urlretrieve(f["url"], tgz)
        got = hashlib.sha256(open(tgz, "rb").read()).hexdigest()
        assert got == f["sha256"], "Julia download failed its SHA-256 check"
        with tarfile.open(tgz) as t: t.extractall("/tmp/jl_unpack")
        shutil.move(os.path.join("/tmp/jl_unpack", os.listdir("/tmp/jl_unpack")[0]), os.path.join(ROOT, "tools", "jl"))
    print("Julia:", sh([JULIA, "--version"]).strip(), "OK")
    # 4. pinned package environment
    envd = os.path.join(ROOT, "tools", "gtsenv"); os.makedirs(envd, exist_ok=True)
    for fn in ("Project.toml", "Manifest.toml"):
        shutil.copy(os.path.join(EXP, "env", fn), os.path.join(envd, fn))
    sh([JULIA, f"--project={envd}", "-e", "using Pkg; Pkg.instantiate(); using GasTranSim, JSON; println(\"ok\")"], env=ENV)
    print("Julia packages: instantiated from the pinned Manifest OK")

def julia(args, log):
    """Run a repository Julia script exactly as the original shell scripts did."""
    env = dict(ENV, JULIA_PKG_SERVER="")
    with open(log, "w") as f:
        r = subprocess.run([JULIA, "--project=" + os.path.join(ROOT, "tools", "gtsenv")] + args, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise SystemExit("Julia run failed; last lines of " + log + ":\n" + open(log).read()[-1500:])

if __name__ == "__main__":
    setup()

"""Decompiles Minecraft server versions and commits each one into src/ (one commit + tag per version).

Usage: python -I decompile.py 1.21.1 1.21.2 ...
       python -I decompile.py --from 1.21.1 [--releases]   (every version from there on, in manifest order)

Pipeline: server.jar (bundler) -> inner jar -> Reconstruct (Mojang mappings, if any) -> Vineflower -> git.
Versions that are already tagged get skipped. Vineflower always runs with the same options so diffs stay clean.
Needs java, git, and tools/vineflower.jar + tools/reconstruct.jar (see docs/rechecking.md).
"""
import json, os, shutil, subprocess, sys, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
CACHE = os.path.join(ROOT, "cache")
SRC = os.path.join(ROOT, "src")
MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
VF_OPTS = ["-dgs=1", "-rsy=1", "-rbr=1", "-ind=    ", "-log=ERROR", "-thr=10"]


def get(url, dest=None):
    with urllib.request.urlopen(url, timeout=120) as r:
        data = r.read()
    if dest:
        with open(dest, "wb") as f:
            f.write(data)
    return data


def git(*args, check=True):
    return subprocess.run(["git", "-C", SRC, *args], check=check, capture_output=True, text=True)


def tagged(vid):
    return git("rev-parse", "-q", "--verify", f"refs/tags/v{vid}", check=False).returncode == 0


def decompile(entry):
    vid = entry["id"]
    if tagged(vid):
        print(f"[{vid}] already there, skipping")
        return
    work = os.path.join(CACHE, vid)
    os.makedirs(work, exist_ok=True)
    meta = json.loads(get(entry["url"]))
    dl = meta["downloads"]
    bundler = os.path.join(work, "server-bundler.jar")
    if not os.path.exists(bundler):
        get(dl["server"]["url"], bundler)
    inner = os.path.join(work, "server.jar")
    with zipfile.ZipFile(bundler) as z:
        names = [n for n in z.namelist() if n.startswith("META-INF/versions/") and n.endswith(".jar")]
        if names:
            with z.open(names[0]) as s, open(inner, "wb") as d:
                shutil.copyfileobj(s, d)
        else:  # pre-1.18: the server jar is not a bundler
            shutil.copyfile(bundler, inner)
    jar = inner
    if "server_mappings" in dl:
        maps = os.path.join(work, "server.txt")
        get(dl["server_mappings"]["url"], maps)
        jar = os.path.join(work, "server-mapped.jar")
        subprocess.run(["java", "-jar", os.path.join(TOOLS, "reconstruct.jar"), "-jar", inner, "-mapping", maps,
                        "-output", jar, "-agree", "-threads", "8", "-exclude", "com.google.,io.netty.,it.unimi.,org.,javax."],
                       check=True, capture_output=True)
    out = os.path.join(work, "decomp")
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run(["java", "-Xmx6G", "-jar", os.path.join(TOOLS, "vineflower.jar"), *VF_OPTS, jar, out],
                   check=True, capture_output=True)
    # replace the src tree (except .git) with the new one
    for n in os.listdir(SRC):
        if n != ".git":
            p = os.path.join(SRC, n)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for n in os.listdir(out):
        if n == "META-INF" or n.endswith((".png", ".ogg")):
            continue
        shutil.move(os.path.join(out, n), os.path.join(SRC, n))
    git("add", "-A")
    git("commit", "-q", "--allow-empty", "-m", f"{vid} ({entry['type']}, {entry['releaseTime'][:10]})")
    git("tag", f"v{vid}")
    shutil.rmtree(out, ignore_errors=True)
    for f in ("server-bundler.jar", "server-mapped.jar"):
        p = os.path.join(work, f)
        if os.path.exists(p):
            os.remove(p)
    print(f"[{vid}] done", flush=True)


def main():
    args = sys.argv[1:]
    os.makedirs(CACHE, exist_ok=True)
    if not os.path.isdir(os.path.join(SRC, ".git")):
        os.makedirs(SRC, exist_ok=True)
        subprocess.run(["git", "init", "-q", SRC], check=True)
        git("config", "core.autocrlf", "false")
    versions = json.loads(get(MANIFEST))["versions"][::-1]
    ids = [v["id"] for v in versions]
    if args and args[0] == "--from":
        sel = versions[ids.index(args[1]):]
        if "--releases" in args:
            sel = [v for v in sel if v["type"] == "release"]
    else:
        sel = [versions[ids.index(a)] for a in args]
    for e in sel:
        try:
            decompile(e)
        except Exception as ex:
            print(f"[{e['id']}] ERROR: {ex}", flush=True)


if __name__ == "__main__":
    main()

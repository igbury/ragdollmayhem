"""Release code to the public: freeze a copy of src/ as live/ (see src/WhichBuild.luau).

  python tools/promote.py            the working tree, everything in it as it is now
  python tools/promote.py <commit>   src/ as it was in that commit
  python tools/promote.py --check    only check that live/ is whole; changes nothing

The next publish of the place then gives it to the players, from WhichBuild.RELEASE on: before that they
get old/, the copy before (guard "Old", SharedOld). Going back: promote an older commit.
"""
import io, re, shutil, subprocess, sys, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE = ROOT / "live"
OLD = ROOT / "old"
PARTS = ("client", "server", "shared")
GUARD = 'if not require(game:GetService("ReplicatedStorage"):WaitForChild("WhichBuild"))("%s") then return end'
ENTRY = ("client/init.client.luau", "server/init.server.luau")
# live code must read ReplicatedStorage.SharedLive, never src/'s Shared
SHARED = re.compile(r'(ReplicatedStorage(?:"\))?)(\.Shared\b|:(?:WaitForChild|FindFirstChild)\("Shared"\))')


def convert(files):
    out = {}
    for name, data in files.items():
        if name.endswith(".luau"):
            text = data.decode("utf-8").replace("\r\n", "\n")
            text = SHARED.sub(lambda m: m[1] + m[2].replace("Shared", "SharedLive"), text)
            if name in ENTRY:
                text = GUARD % "Live" + "\n" + text.removeprefix(GUARD % "Dev" + "\n")
            data = text.encode("utf-8")
        out[name] = data
    return out


def check(files, build="Live"):
    assert all(any(n.startswith(p + "/") for n in files) for p in PARTS), "a part is missing"
    for name in ENTRY:
        text = files[name].decode("utf-8")
        assert text.startswith(GUARD % build + "\n") and text.count("WhichBuild") == 1, f"{name}: no {build} guard"
    for name, data in files.items():
        if name.endswith(".luau"):
            for m in re.finditer(r'ReplicatedStorage[^\n]{0,24}?[.:"](Shared\w*)', data.decode("utf-8")):
                assert m[1] == "Shared" + build, f"{name}: reads another copy's code: {m[0]}"
    strays = [n for n in files if re.search(r"\.(server|client)\.luau$", n) and n not in ENTRY]
    assert not strays, f"scripts with no guard would run for the public: {strays}"


def read(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes()
            for p in PARTS for f in (folder / p).rglob("*") if f.is_file()}


def main(args):
    if args == ["--check"]:
        check(read(LIVE))
        if OLD.exists():
            check(read(OLD), "Old")
        src = read(ROOT / "src") # the other half: src/ must not run for the public
        for name in src:
            if name in ENTRY or re.search(r"\.(server|client)\.luau$", name):
                assert src[name].decode("utf-8").startswith(GUARD % "Dev"), f"src/{name}: no Dev guard, it would run for the public"
        print("ok: the public runs live/ only")
        return
    if args:
        tar = subprocess.run(["git", "archive", args[0], *("src/" + p for p in PARTS)],
                             cwd=ROOT, check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            files = {m.name[4:]: t.extractfile(m).read() for m in t if m.isfile()}
    else:
        files = read(ROOT / "src")
    files = convert(files)
    check(files) # before anything on disk changes
    for part in PARTS:
        shutil.rmtree(LIVE / part, ignore_errors=True)
    for name, data in files.items():
        (LIVE / name).parent.mkdir(parents=True, exist_ok=True)
        (LIVE / name).write_bytes(data)
    print(f"live/ is now {args[0] if args else 'the working tree'} ({len(files)} files); publish the place to release it")


main(sys.argv[1:])

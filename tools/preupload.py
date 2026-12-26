"""The check before anything leaves this computer. Nothing here needs the internet, and nothing is ever uploaded by it.

  python tools/preupload.py open PACKAGE.zip     check an update package and copy it into this library (ADD-PACKAGE does this)
  python tools/preupload.py open FOLDER          the first time only: copy this empty library into the new, empty repository folder
  python tools/preupload.py push REMOTE URL      check everything that Git is about to upload (Git runs this by itself before every push)

A package is copied only when all questions have the answer yes: is this the right repository, the right library and
curriculum, is every file the one that was packed, does it replace exactly the files it was made for, is every textbook
approved in the register, is the permission recorded, and does the library pass all its checks afterwards?
"""
import argparse
import configparser
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import curriculum
from library import ROOT, discover, expected_path, read_json, sha256
from validate import ALLOWED_TOP, BAD_NAME, run

FIXED = curriculum.FIXED                                    # settings of library.json that no package may change
SPARE = {".git", ".gitattributes", ".gitignore", "README.md", "LICENSE", "LICENSE.md", ".DS_Store", "Thumbs.db", "desktop.ini"}   # what a new, empty repository may hold
SKIP = {".git", "_site", "_release", "__pycache__"}
PLAIN = str.maketrans({"“": '"', "”": '"', "’": "'", "‘": "'", "–": "-", "…": "..."})   # for the black window of Windows


class No(Exception):
    """The answer to one of the questions is no."""

    def __init__(self, *reasons):
        super().__init__("\n".join(reasons))
        self.reasons = reasons


# ---------------------------------------------------------------- which repository is this folder?


def repository_of(folder, remote="origin"):
    """owner/name of the GitHub repository that a folder is a copy of. Read from the folder itself, so no Git program is needed."""
    f = Path(folder) / ".git" / "config"
    if not f.is_file():
        raise No(f"{folder} is not the folder of a repository. In GitHub Desktop choose the repository, then Repository and Show in Explorer.")
    c = configparser.RawConfigParser(strict=False, allow_no_value=True)
    c.read_string(re.sub(r"^[ \t]+", "", f.read_text(encoding="utf-8", errors="replace"), flags=re.M))
    url = next((c.get(s, "pushurl", fallback=None) or c.get(s, "url", fallback="") for s in c.sections() if s == f'remote "{remote}"'), "")
    return name_in(url)


def name_in(url):
    m = re.search(r"github\.com[/:]([^/\s]+/[^/\s]+?)(?:\.git)?/?$", url or "")
    return m[1] if m else url or "no address"


def right_repository(folder, lib, remote="origin"):
    have = repository_of(folder, remote)
    if have.lower() != lib["repository"].lower():
        raise No(f"This is the wrong repository. The folder belongs to {have}, but this library belongs to {lib['repository']}.")


def install_hook(root, python=None):
    """Git runs this file before every push. It names the Python that has just worked, so nothing has to be searched later.
    Also remembers on this computer which library this is. -> True, or a sentence that says why it was not put there"""
    target = Path(root) / ".git" / "hooks" / "pre-push"
    program = Path(python or sys.executable).as_posix().replace("'", "'\\''")
    if target.is_file() and b"preupload.py" not in target.read_bytes():
        return "Another program already uses the check before uploading (.git/hooks/pre-push). It was left as it is."
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("#!/bin/sh\n# ADD-PACKAGE put this file here. Git runs it before every push and uploads nothing when the answer is no (tools/preupload.py).\n"
                      "# If Python was moved or updated since, drag the newest package onto ADD-PACKAGE once more.\n"
                      f"exec '{program}' -B tools/preupload.py push \"$@\"\n", encoding="utf-8", newline="\n")
    target.chmod(0o755)
    pin = Path(root) / ".git" / curriculum.PIN
    if not pin.is_file():
        lib = curriculum.here(root)
        pin.write_text(json.dumps({k: lib.get(k) for k in FIXED}), encoding="utf-8")
    return True


def find_git():
    """Git on this computer, or the one inside GitHub Desktop."""
    bundled = sorted(Path(os.environ.get("LOCALAPPDATA", "-")).glob("GitHubDesktop/app-*/resources/app/git/cmd/git.exe"))
    return shutil.which("git") or (str(bundled[-1]) if bundled else None)


def keep(paths):
    """Remember files as they are now. -> a function that puts every one of them back, or removes it if it was not there."""
    was = {p: (p.read_bytes(), p.stat().st_mode) if p.is_file() else None for p in map(Path, paths)}

    def back():
        for p, old in was.items():
            p.with_name(p.name + ".new").unlink(missing_ok=True)
            if old is None:
                p.unlink(missing_ok=True)
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(old[0])
                p.chmod(old[1])
    return back


def switch_on(root, say):
    """Install the check before uploading and make Git run it once. Anything less than proof is a no, and leaves nothing behind."""
    back = keep([Path(root) / ".git" / "hooks" / "pre-push", Path(root) / ".git" / curriculum.PIN])
    try:
        prove(root, say)
    except BaseException:
        back()
        raise


def prove(root, say):
    hook = install_hook(root)
    if hook is not True:
        raise No(hook, "The check before uploading cannot be switched on, so nothing is copied.")
    program = find_git()
    if not program:
        raise No("Git was not found, so it cannot be proved that the check before uploading works. Install GitHub Desktop and try again.")
    r = subprocess.run([program, "-C", str(root), "hook", "run", "pre-push", "--", "selftest", "selftest"], capture_output=True, stdin=subprocess.DEVNULL)
    if r.returncode or b"HOOK-ACTIVE" not in r.stdout + r.stderr:
        raise No("Git does not run the check before uploading on this computer (the setting core.hooksPath, or an old Git). Nothing may be uploaded until it does.")
    say("The check before every upload is switched on and was tried")


# ---------------------------------------------------------------- copying the library for a trial


def link_or_copy(a, b):
    try:
        os.link(a, b)
    except OSError:
        shutil.copyfile(a, b)
    return b


def put(root, name, raw):
    """Write one file without touching the original of a linked copy."""
    p = Path(root).joinpath(*name.split("/"))
    p.parent.mkdir(parents=True, exist_ok=True)
    part = p.with_name(p.name + ".new")
    part.write_bytes(raw)
    part.replace(p)


def tidy(root, name):
    p = Path(root).joinpath(*name.split("/"))
    p.unlink(missing_ok=True)
    for d in p.parents:
        if d == Path(root) or not d.is_dir() or any(d.iterdir()):
            break
        d.rmdir()


# ---------------------------------------------------------------- the package


def safe(name):
    q = PurePosixPath(name)
    return not (name.startswith("/") or "\\" in name or ":" in name or ".." in q.parts or "." in q.parts or not name)


def path_problem(name, lib, approved):
    """Why one file may not be in this repository, or None. “approved” are the identifiers that may have files here."""
    top = name.split("/")[0]
    if not safe(name) or top not in ALLOWED_TOP or top in SKIP:
        return "does not belong into a library"
    if name.lower().endswith(".pdf") and top != "content":
        return "is a PDF outside the textbooks, which must stay private"
    if BAD_NAME.search(name.split("/")[-1]) and not (top == "content" and name.endswith("-figures.zip")):
        return "is a kind of file that must stay private"
    if top == "content":
        q = name.split("/")
        bid = f"{q[1]}-{q[3]}-{q[2]}-{q[4]}" if len(q) == 6 else ""
        why = curriculum.id_problems(bid, curriculum.rules(lib)) if bid else ["is not inside the folder of a textbook"]
        if not why and "content/" + str(expected_path(bid)) != "/".join(q[:5]):
            why = ["is in the wrong folder"]
        if not why and bid not in approved:
            why = [f"belongs to {bid}, which is not an approved textbook of ledger/register.json"]
        return why[0] if why else None
    return None


def approved_in(root):
    """Identifiers that may have files here: the approved ones, or, in a library without a register, all registered ones."""
    if curriculum.rules(curriculum.here(root)).get("register"):
        return {i for i, v in curriculum.register_of(root)["textbooks"].items() if v["status"] == "approved"}
    return set(read_json(Path(root) / "ledger" / "identifiers.json")["identifiers"])


def read_package(path):
    """-> (manifest, {name: bytes}). Every file has to be the one that the package lists."""
    try:
        z = zipfile.ZipFile(path)
        broken = z.testzip()
    except (OSError, zipfile.BadZipFile, RuntimeError) as e:
        raise No(f"This is not a complete ZIP file ({e}). Download the package again.")
    if broken:
        raise No(f"The ZIP file is damaged ({broken}). Download the package again.")
    data = {}
    for i in z.infolist():
        if i.is_dir() or i.filename == "HOW-TO-UPLOAD.txt":
            continue
        name = i.filename.removeprefix("UPLOAD-THESE/")
        if name == i.filename or not safe(name) or (i.external_attr >> 16) & 0o170000 == 0o120000 or name in data:
            raise No(f"This is not an update package of the library: it holds {i.filename}.")
        data[name] = z.read(i)
    found = {}
    for n in data:
        if re.fullmatch(r"updates/[a-z0-9-]+\.json", n):
            try:
                m = json.loads(data[n])
            except ValueError:
                raise No(f"The record of the package ({n}) cannot be read.")
            if m.get("schema") == "ai-textbook-library/update/1" and f"updates/{m.get('name')}.json" == n and n not in {f["path"] for f in m["files"]}:
                found[n] = m
    if len(found) != 1:
        raise No("This is not an update package of the library: its record is missing.")
    (record, m), bad = next(iter(found.items())), []
    listed = {f["path"]: f for f in m["files"]}
    bad += [f"{n} is in the package but not in its record." for n in sorted(set(data) - set(listed) - {record})]
    bad += [f"{n} is missing in the package." for n in sorted(set(listed) - set(data))]
    bad += [f"{n} is not the file that was packed (its checksum is different)." for n, f in listed.items() if n in data and (sha256(data[n]) != f["sha256"] or len(data[n]) != f["bytes"])]
    if bad:
        raise No(*bad, "Download the package again.")
    return m, data


def add(package, root=ROOT, say=print):
    root = Path(root)
    lib = curriculum.here(root)
    right_repository(root, lib)
    say(f"Right repository: {lib['repository']}")
    trust = curriculum.merge(curriculum.pinned(root), curriculum.history(root), curriculum.snapshot(root))
    changed = [k for k in FIXED if trust["identity"] and curriculum.core(lib)[k] != trust["identity"].get(k)]
    if changed:
        raise No(f"What this library is was changed in this folder ({', '.join(changed)} in library.json). In GitHub Desktop discard that change.")
    m, data = read_package(package)
    wrong = curriculum.update_problems(m, lib, m["name"])
    if wrong:
        raise No(*(f"This package {x}." for x in wrong))
    c = curriculum.rules(lib)
    say(f"Right library: {lib['name']}" + (f", curriculum “{c['id']}”" if c else ""))
    say(f"Every one of the {len(data)} files is the one that was packed")

    bad = []
    for f in m["files"]:
        p = root.joinpath(*f["path"].split("/"))
        have = sha256(p.read_bytes()) if p.is_file() else None
        if have not in (f.get("replaces"), f["sha256"]):
            bad.append(f"{f['path']} is not the version that this package was made for.")
    if bad:
        raise No(*bad[:8], "Press Fetch origin and Pull origin in GitHub Desktop and try again. If it still says this, ask for a new package made from the newest library.")
    if "library.json" in data:
        new = json.loads(data["library.json"])
        changed = [k for k in FIXED if curriculum.core(new)[k] != curriculum.core(lib)[k]]
        if changed:
            raise No(f"The package would change what this library is ({', '.join(changed)} in library.json). That is never allowed.")
    say("It replaces only the files it was made for")

    # a trial copy inside .git: Git and GitHub Desktop do not see it
    work = Path(tempfile.mkdtemp(prefix="trial-", dir=root / ".git"))
    try:
        trial = work / "library"
        shutil.copytree(root, trial, copy_function=link_or_copy, ignore=lambda d, names: [n for n in names if n in SKIP])
        for n, raw in data.items():
            put(trial, n, raw)
        for n in m.get("delete_by_hand", []):
            if not safe(n) or n.split("/")[0] not in ("content", "docs", "site", "tools"):
                raise No(f"The package wants to delete {n}. That is never allowed.")
            tidy(trial, n)
        ok = approved_in(trial)
        bad = [f"{n} {why}." for n in data for why in [path_problem(n, lib, ok)] if why]
        if bad:
            raise No(*bad[:8])
        r, books = run(trial, baseline=root, repository=lib["repository"], trust=trust)
        if r.errors:
            raise No(*r.errors)
        now = curriculum.here(trial)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if c.get("register"):
        say("Every textbook is approved in the register")
    if "permission_status" in now:
        say(f"Permission: {'recorded, ' + now['permission_reference'] if now['permission_status'] == 'verified' else 'not recorded yet, so no textbook can be uploaded'}")
    say(f"The library passes all its checks with this package: {len(books)} textbook{'' if len(books) == 1 else 's'}")

    switch_on(root, say)
    for n, raw in data.items():
        put(root, n, raw)
    for n in m.get("delete_by_hand", []):
        tidy(root, n)
    lost = [n for n, raw in data.items() if root.joinpath(*n.split("/")).read_bytes() != raw]
    if lost:
        raise No(f"These files could not be copied: {', '.join(lost[:5])}. In GitHub Desktop choose Branch, then Discard all changes, and try again.")
    return len(data) + len(m.get("delete_by_hand", []))


def first(target, root=ROOT, say=print):
    """Copy this empty library into the folder of the new repository."""
    root, target = Path(root), Path(target)
    if (target / "UPLOAD-THESE").is_dir() or target.name == "UPLOAD-THESE":
        raise No("This is an update package that was already extracted. Drag the ZIP file itself onto ADD-PACKAGE.")
    lib = curriculum.here(root)
    right_repository(target, lib)
    say(f"Right repository: {lib['repository']}")
    if root.resolve() == target.resolve():
        raise No("This is already the folder of the library. To add an update package, drag its ZIP file onto ADD-PACKAGE.")
    extra = sorted(p.name for p in target.iterdir() if p.name not in SPARE)
    if extra:
        raise No(f"The repository is not empty. It holds: {', '.join(extra[:6])}. This step is only for a new repository.")
    r, books = run(root, repository=lib["repository"])
    if r.errors:
        raise No(*r.errors)
    if books:
        raise No("The first upload holds no textbooks. They come later as update packages.")
    say("The library is complete and passes all its checks")
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and not SKIP & set(p.relative_to(root).parts) and p.suffix != ".pyc"]
    names = [p.relative_to(root).as_posix() for p in files]
    back = keep([target / n for n in names])                 # a new repository may already hold a README, .gitignore or licence
    try:
        for p, n in zip(files, names):
            put(target, n, p.read_bytes())
        switch_on(target, say)
    except BaseException:
        back()
        for n in names:
            if not (target / n).exists():
                tidy(target, n)                              # also the folders that are now empty
        raise
    return len(files)


# ---------------------------------------------------------------- before every push


def git(root, *a, data=None):
    r = subprocess.run(["git", "-C", str(root), *a], input=data, capture_output=True)
    if r.returncode:
        raise No(f"Git could not answer ({' '.join(a[:2])}): {r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return r.stdout


def export(root, commit, tree):
    """Write the files of one commit exactly as Git stores them."""
    for entry in git(root, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not entry:
            continue
        head, raw = entry.split(b"\t", 1)
        mode, kind, blob = head.decode().split()
        name = raw.decode("utf-8", "replace")
        if kind != "blob" or mode == "120000" or not safe(name) or name.split("/")[0] == ".git":
            raise No(f"{name} is a link or a part of another repository. That may not be uploaded.")
        put(tree, name, git(root, "cat-file", "blob", blob))


def push(remote, url, lines, root=ROOT, say=print):
    """Look at every commit that is about to be uploaded, each one complete. A file added and deleted again would still be public."""
    root = Path(root)
    if remote == url == "selftest":                          # switch_on asks whether Git really runs this
        say("HOOK-ACTIVE")
        return
    lib = curriculum.here(root)
    pin = curriculum.pinned(root)
    if not pin:
        raise No("This computer has no record of which library this folder is. Drag the newest package onto ADD-PACKAGE first.")
    changed = [k for k in FIXED if curriculum.core(lib)[k] != pin["identity"].get(k)]
    if changed:
        raise No(f"What this library is was changed in this folder ({', '.join(changed)} in library.json).")
    right_repository(root, lib, remote if (remote or "") != url else "origin")
    if remote == url and name_in(url).lower() != lib["repository"].lower():
        raise No(f"This is the wrong repository. The upload goes to {name_in(url)}, but this library belongs to {lib['repository']}.")
    tips = {x.split()[1] for x in lines if len(x.split()) == 4 and set(x.split()[1]) != {"0"}}
    seen, names, books = set(), set(), []
    for tip in sorted(tips):
        git(root, "rev-parse", "--verify", tip + "^{commit}")          # nothing but commits may be uploaded
        known = ["--not", f"--remotes={remote}"] if remote != url else []
        for commit in git(root, "rev-list", "--topo-order", "--reverse", tip, *known).decode().split():
            if commit in seen:
                continue
            seen.add(commit)
            mine = {n.decode("utf-8", "replace") for n in git(root, "diff-tree", "--root", "-r", "-m", "-z", "--name-only", "--no-commit-id", "--diff-filter=ACMRT", commit).split(b"\0") if n}
            names |= mine
            with tempfile.TemporaryDirectory() as tmp:
                tree = Path(tmp) / "library"
                tree.mkdir()
                export(root, commit, tree)
                if not (tree / "library.json").is_file():
                    if {p.name for p in tree.iterdir()} <= SPARE:     # the README that GitHub itself puts into a new repository
                        continue
                    raise No("The commit holds no library.")
                theirs = curriculum.here(tree)
                changed = [k for k in FIXED if curriculum.core(theirs)[k] != pin["identity"].get(k)]
                if changed:
                    raise No(f"The commit changes what this library is ({', '.join(changed)} in library.json).")
                ok = approved_in(tree)
                bad = [f"{n} {why}." for n in sorted(mine) for why in [path_problem(n, theirs, ok)] if why]
                if not bad:
                    r, books = run(tree, repository=lib["repository"], trust=curriculum.merge(pin, curriculum.history(root, commit)))
                    bad = r.errors
                if bad:
                    raise No(*bad[:8], *([f"… and {len(bad) - 8} more problems."] if len(bad) > 8 else []), f"Nothing was uploaded. The problem is in commit {commit[:7]} on this computer, even if a later commit repairs it. In GitHub Desktop open History, right-click the commit before it and choose Reset to commit, then remove the wrong files.")
    if seen:
        say(f"Checked before the upload: {len(seen)} commit{'' if len(seen) == 1 else 's'}, {len(names)} files, {len(books)} textbook{'' if len(books) == 1 else 's'} in the library")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    s.add_parser("open").add_argument("path")
    q = s.add_parser("push")
    q.add_argument("remote")
    q.add_argument("url", nargs="?", default="")
    o = a.parse_args()
    tell = lambda text="", to=sys.stdout: (print(str(text).translate(PLAIN).encode("ascii", "replace").decode(), file=to), to.flush())
    if o.do == "push":
        for k in [k for k in os.environ if k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX")]:
            del os.environ[k]
    try:
        if o.do == "push":
            push(o.remote, o.url, sys.stdin.read().splitlines(), say=lambda t: tell(t, sys.stderr))
            return 0
        path = Path(o.path.strip().strip('"'))
        if not path.exists():
            raise No(f"{path} does not exist.")
        say = lambda t: tell("  yes  " + t)
        tell("Checking. Please wait.\n")
        n = first(path, say=say) if path.is_dir() else add(path, say=say)
        tell(f"\nALL CHECKS PASSED. {n} files are ready in the folder of the repository.\n\nNow in GitHub Desktop: write a short message, press Commit to main, and then Push origin.")
        return 0
    except No as e:
        out = sys.stderr if o.do == "push" else sys.stdout
        tell("\nNOTHING WAS UPLOADED." if o.do == "push" else "\nNOTHING WAS COPIED.", out)
        for x in e.reasons:
            tell("  no   " + x, out)
        return 1


if __name__ == "__main__":
    sys.exit(main())

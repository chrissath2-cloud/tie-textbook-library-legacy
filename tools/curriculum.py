"""Which curriculum this library belongs to, and what may enter it.

All rules are settings in library.json (“repository”, “curriculum”, “permission_status”) and rows in ledger/register.json.
A library without these settings has none of these rules, so the same tools serve every library.

  python tools/curriculum.py gate --repository OWNER/NAME     may this repository publish at all?
  python tools/curriculum.py progress                         what the collection holds, counted from the books
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from library import ID_RE, ROOT, isbn13_ok, read_json

STATUSES = ("candidate", "approved", "excluded")
STATES = {"complete": "Complete", "final": "Finished, not complete", "open": "In progress", "waiting": "Not started"}


def here(root=None):
    """The settings of a library (library.json)."""
    return read_json(Path(root or ROOT) / "library.json")


def rules(lib):
    return lib.get("curriculum") or {}


def label(lib):
    """The curriculum that every page, prompt and file has to name, or None."""
    c = rules(lib)
    return {"id": c["id"], "name": c["en"], "name_sw": c["sw"]} if c.get("label") else None


def both_names(c):
    return f"{c['name']} ({c['name_sw']})"


def register_of(root):
    f = Path(root) / "ledger" / "register.json"
    return read_json(f) if f.is_file() else {"batches": [], "textbooks": {}}


def numbers(level):
    m = re.fullmatch(r"std-(\d\d)(?:-(\d\d))?", level)
    return set(range(int(m[1]), int(m[2] or m[1]) + 1)) if m else {level}


# ---------------------------------------------------------------- what may not change silently

FIXED = ("id", "repository", "curriculum")                  # what a library is. No package, commit or upload changes it
TRUSTED = ("library.json", "taxonomy.json", "ledger/register.json", "ledger/changes.json")
PIN = "library-identity.json"                               # inside .git: written on this computer, never uploaded
WORDING = ("band", "notice_en", "notice_sw")                # text about the curriculum: changes only with an authorised record


def core(lib):
    """The part of FIXED that never changes: everything except the wording."""
    c = lib.get("curriculum")
    return {**{k: lib.get(k) for k in FIXED}, "curriculum": {k: v for k, v in c.items() if k not in WORDING} if c else c}


def wording(lib):
    return {k: rules(lib).get(k) for k in WORDING}


def facts(read):
    """What one state of a library says about itself. “read” gives the bytes of a file, or None."""
    get = lambda n: json.loads(read(n).decode("utf-8-sig")) if read(n) is not None else {}
    lib, reg = get("library.json"), get("ledger/register.json")
    inventory = {f"batch:{b['subject']}/{b['medium']}/{s}" for b in reg.get("batches", []) for s in b["standards"]}
    inventory |= {f"textbook:{i}" for i in reg.get("textbooks", {})} | {f"subject:{s}" for s in get("taxonomy.json").get("subjects", {})}
    named = bool(lib.get("repository"))
    return {"identity": core(lib) if named else None, "wording": wording(lib) if named else None, "inventory": inventory, "changes": get("ledger/changes.json").get("changes", [])}


def snapshot(folder):
    f = Path(folder)
    return facts(lambda n: (f / n).read_bytes() if (f / n).is_file() else None)


def merge(*states):
    """The oldest identity counts. Inventory and authorised changes add up."""
    out = {"identity": None, "wording": None, "inventory": set(), "changes": []}
    for s in filter(None, states):
        out["identity"] = out["identity"] or s["identity"]
        out["wording"] = out["wording"] or s["wording"]
        out["inventory"] |= s["inventory"]
        out["changes"] += [c for c in s["changes"] if c not in out["changes"]]
    return out


def history(root, rev="HEAD"):
    """Everything the commits up to “rev” said, from the first one that names a repository. None without Git history."""
    if not (Path(root) / ".git").exists():
        return None
    def git(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True)
    if git("rev-parse", "-q", "--verify", rev + "^{commit}").returncode:
        return None                                          # nothing was committed yet
    if git("rev-parse", "--is-shallow-repository").stdout.strip() == b"true":
        raise ValueError("this copy holds only part of the history, so changes cannot be checked. Fetch the whole history")
    out, started = [], False
    for c in git("log", "--reverse", "--topo-order", "--format=%H", rev, "--", *TRUSTED).stdout.decode().split():
        def read(n):
            r = git("cat-file", "blob", f"{c}:{n}")
            return None if r.returncode else r.stdout
        s = facts(read)
        started = started or bool(s["identity"])
        if started:
            out.append(s)
    return merge(*out)


def pinned(root):
    """The identity that this computer was set up with, or None."""
    f = Path(root) / ".git" / PIN
    if not f.is_file():
        return None
    pin = read_json(f)
    return {"identity": core(pin), "wording": wording(pin), "inventory": set(), "changes": []}


def check_trust(root, trust, r):
    """Compare a library with the trusted earlier state: identity never changes, and nothing expected disappears unrecorded."""
    lib, now = here(root), snapshot(root)
    if trust["identity"]:
        changed = [k for k in FIXED if core(lib)[k] != trust["identity"].get(k)]
        if changed:
            r.error("library.json", f"what this library is was changed ({', '.join(changed)}). That is never allowed")
    allowed, words, names = set(), dict(trust["wording"] or {}), [rules(lib).get(k, "") for k in ("en", "sw")]

    def fine(k, v):                                          # a notice must go on naming the curriculum in both languages
        return k in WORDING and isinstance(v, str) and v.strip() and (k == "band" or all(n in v for n in names))
    for x in now["changes"]:
        signed = filled(x, "date", "by", "reason") and x["by"] == lib.get("owner") and len(x["reason"]) >= 20
        remove, new = (x.get("remove"), x.get("wording")) if signed else (None, None)
        if isinstance(remove, list) and remove and new is None:
            allowed |= set(remove)
        elif remove is None and isinstance(new, dict) and new and all(fine(k, v) for k, v in new.items()):
            words.update(new)                                # the latest record counts
        else:
            r.error("ledger/changes.json", f"an authorised change needs “date”, “by” (exactly “{lib.get('owner')}”), a “reason” of at least 20 characters and either a list “remove” or new “wording” ({', '.join(WORDING)}; a notice names “{names[0]}” and “{names[1]}”)")
    if trust["identity"]:
        for k in WORDING:
            if wording(lib)[k] != words.get(k):
                r.error("library.json", f"curriculum “{k}” was changed without an authorised record in ledger/changes.json that holds exactly the new text")
    order = [now["changes"].index(x) for x in trust["changes"] if x in now["changes"]]
    if order != sorted(order):
        r.error("ledger/changes.json", "the records of authorised changes were put into another order")
    for x in trust["changes"]:
        if x not in now["changes"]:
            r.error("ledger/changes.json", "a record of an authorised change was removed or altered. These records are permanent")
    for x in sorted(trust["inventory"] - now["inventory"] - allowed):
        r.error("inventory", f"{x} was removed without an authorised record in ledger/changes.json")


# ---------------------------------------------------------------- one identifier


def id_problems(bid, c):
    """Why an identifier does not belong to this library. An empty list means that it does."""
    m = ID_RE.match(bid)
    if not m:
        return ["is not a valid identifier"]
    out, ours = [], f"This library is for: {c['en']} ({c['sw']})."
    if c.get("prefix") and not bid.startswith(c["prefix"]):
        out.append(f"belongs to another curriculum. Every identifier here starts with “{c['prefix']}”. {ours}")
    if any(bid.startswith(x) for x in c.get("foreign_prefixes", [])):
        out.append(f"belongs to another curriculum. {ours}")
    first, last = c.get("years") or (None, None)
    if first or last:
        y = int(m["year"]) if m["year"] != "nd" else None
        if y is None:
            out.append("has no year of edition, so its curriculum cannot be told")
        elif (first and y < first) or (last and y > last):
            out.append(f"is an edition of {y}. This library takes editions {f'from {first}' if first else f'up to {last}'}. {ours}")
    if c.get("levels") and not numbers(m["level"]) <= set().union(*map(numbers, c["levels"])):
        out.append(f"is for “{m['level']}”, which this library does not hold")
    for key, name in (("medium", "mediums"), ("type", "types")):
        if c.get(name) and m[key] not in c[name]:
            out.append(f"has the {key} “{m[key]}”. This library holds only: {', '.join(c[name])}")
    return out


def plain_title(t):
    return " ".join(re.findall(r"\w+", str(t or "").casefold()))


def register_problems(bid, identity, sources, reg):
    """A book may enter only when its row in ledger/register.json is approved and says the same."""
    row, isbn, edition = reg["textbooks"].get(bid), identity.get("isbn"), identity.get("edition")
    if not row:
        same = next((k for k, v in reg["textbooks"].items() if isbn and v.get("isbn") == isbn), None)
        return [f"is not in ledger/register.json{f'. Its ISBN is registered there as {same}' if same else ''}. Only textbooks of the approved register may enter"]
    if row["status"] != "approved":
        return [f"is in ledger/register.json as “{row['status']}”, not as approved"]
    out = [f"has the {k} “{v}”, but ledger/register.json says “{row.get(k)}”" for k, v in (("isbn", isbn), ("edition", edition)) if row.get(k) != v]
    if plain_title(identity.get("title")) != plain_title(row.get("title")):
        out.append(f"has the title “{identity.get('title')}”, but ledger/register.json says “{row.get('title')}”")
    m = ID_RE.match(bid)
    out += [f"has the {k} “{identity[k]}” in its identity, but the identifier says “{m[g]}”" for k, g in (("subject", "subject"), ("medium", "medium"), ("level", "level"), ("resource_type", "type")) if identity.get(k) not in (None, m[g])]
    if sources is not None and (not all(sources) or sorted(sources) != sorted(row.get("source_sha256") or [])):
        out.append("was not made from the source files that ledger/register.json records (“source_sha256”)")
    return out


def identity_problems(book_id, identity, root=None, sources=None):
    """The same questions for a book in the work folder, before any page is read."""
    lib = here(root)
    c = rules(lib)
    if not c:
        return []
    out = id_problems(book_id, c)
    if c.get("register") and not out:
        out = register_problems(book_id, {**identity, "resource_type": identity.get("type")}, sources, register_of(root or ROOT))
    return [f"{book_id} {x}" for x in out]


# ---------------------------------------------------------------- the register and the progress of the collection


def filled(d, *keys):
    return isinstance(d, dict) and all(d.get(k) for k in keys)


def check_register(reg, c, r):
    seen = {}
    for bid, row in reg["textbooks"].items():
        where = f"register, {bid}"
        for x in id_problems(bid, c):
            r.error(where, x)
        if row.get("status") not in STATUSES:
            r.error(where, f"“status” must be one of {', '.join(STATUSES)}")
            continue
        if not row.get("title") or not isbn13_ok(row.get("isbn")):
            r.error(where, "needs a title and an ISBN with a correct check digit")
        elif row["isbn"] in seen:
            r.error(where, f"has the same ISBN as {seen[row['isbn']]}")
        seen[row.get("isbn")] = bid
        sums = row.get("source_sha256") or []
        if (row["status"] == "approved" and not sums) or not all(re.fullmatch(r"[0-9a-f]{64}", str(x)) for x in sums):
            r.error(where, "needs “source_sha256”, the checksum of every original PDF, before it can be approved")
        proof = row.get("evidence") or []
        if not proof or not all(filled(e, "by", "date", "kind", "source") for e in proof):
            r.error(where, "needs evidence. Every line has “by”, “date”, “kind” (page, text or list) and “source”")
        elif row["status"] == "approved" and (len({e["by"] for e in proof}) < 2 or not any(e["kind"] == "page" for e in proof)):
            r.error(where, "cannot be approved yet. Two different reviewers have to confirm it, and at least one has to have seen the page with the ISBN")
        if row["status"] == "excluded" and not (filled(row.get("excluded"), "reason", "evidence", "date", "by") and len(row["excluded"]["reason"]) >= 20):
            r.error(where, "is excluded without a record. “excluded” needs “reason”, “evidence”, “date” and “by”")
    keys = [(b["subject"], b["medium"]) for b in reg["batches"]]
    if len(set(keys)) != len(keys):
        r.error("register", "a subject and medium is listed twice")
    for bid, row in reg["textbooks"].items():
        m = ID_RE.match(bid)
        if m and not any(b["subject"] == m["subject"] and b["medium"] == m["medium"] and m["level"] in b["standards"] for b in reg["batches"]):
            r.error(f"register, {bid}", "belongs to no batch. Add its subject, medium and standard to “batches”")


def progress(reg, books, withdrawn=()):
    """What the library really holds, for every subject and medium. Counted from the books and never typed by hand."""
    out = []
    for b in reg["batches"]:
        rows = []
        for level in b["standards"]:
            fits = lambda i: in_batch(i, b, level)
            have = next((x.id for x in books if fits(x.id) and x.status == "verified"), None)
            known = {i: v for i, v in reg["textbooks"].items() if fits(i)}
            shut = next((v["excluded"] for v in known.values() if v["status"] == "excluded" and filled(v.get("excluded"), "reason")), None)      # without a record it does not count
            state = "in_library" if have else "withdrawn" if any(fits(i) for i in withdrawn) else "waiting" if any(v["status"] != "excluded" for v in known.values()) or not shut else "excluded"
            rows.append({"standard": level, "state": state, **({"book": have} if have else {}), **({"reason": shut["reason"]} if state == "excluded" else {})})
        n = sum(x["state"] == "in_library" for x in rows)
        settled, listed, final = all(x["state"] != "waiting" for x in rows), bool(b.get("list_checked")), bool(b.get("final"))
        state = "complete" if final and listed and n == len(rows) else "final" if final else "open" if n or any(v["status"] == "approved" for i, v in reg["textbooks"].items() if in_batch(i, b)) else "waiting"
        out.append({"subject": b["subject"], "medium": b["medium"], "in_library": n, "textbooks": len(rows), "list_checked": listed, "final": final, "settled": settled, "state": state, "standards": rows})
    return out


def in_batch(bid, b, level=None):
    m = ID_RE.match(bid)
    return bool(m) and (m["subject"], m["medium"]) == (b["subject"], b["medium"]) and level in (None, m["level"])


def check_batches(reg, books, withdrawn, r):
    for b, p in zip(reg["batches"], progress(reg, books, withdrawn)):
        where = f"register, {b['subject']} {b['medium']}"
        if b.get("list_checked") and not (filled(b["list_checked"], "date", "by") and len(set(b["list_checked"]["by"])) >= 2):
            r.error(where, "“list_checked” needs a date and two different reviewers in “by”")
        if b.get("final"):
            if not filled(b["final"], "date", "by"):
                r.error(where, "“final” needs “date” and “by”")
            if not p["list_checked"]:
                r.error(where, "cannot be finished before the list of its textbooks was checked")
            open_ = [x["standard"] for x in p["standards"] if x["state"] == "waiting"]
            if open_:
                r.error(where, f"is marked as finished, but {', '.join(open_)} is neither in the library nor excluded with a record")
    if books and not any(b.get("final") and p["in_library"] for b, p in zip(reg["batches"], progress(reg, books, withdrawn))):
        r.error("register", "The first upload of textbooks waits until one subject is finished: every textbook of it is in the library or excluded with a record. Unfinished work stays private")


# ---------------------------------------------------------------- the whole library


def gated(lib):
    """A curriculum library needs a recorded permission unless its fixed settings say otherwise."""
    return bool(rules(lib)) and rules(lib).get("permission_gate", True)


def unpermitted(lib):
    return (gated(lib) or "permission_status" in lib) and (lib.get("permission_status") != "verified" or not lib.get("permission_reference"))


def check_settings(lib, r, repository=""):
    c, want = rules(lib), lib.get("repository", "")
    if repository and want and repository.lower() != want.lower():
        r.error("repository", f"These files belong to {want}, but this is {repository}. Nothing may be published from here")
    if not c:
        return False
    for k in ("id", "en", "sw"):
        if not c.get(k):
            r.error("library.json", f"curriculum: “{k}” is empty")
            return False
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", want):
        r.error("library.json", "“repository” must name the GitHub repository, for example owner/name")
    if (gated(lib) or "permission_status" in lib) and lib.get("permission_status") not in ("pending", "verified"):
        r.error("library.json", "“permission_status” must be “pending” or “verified”")
    if lib.get("permission_status") == "verified" and not lib.get("permission_reference"):
        r.error("library.json", "“permission_status” is “verified”, but “permission_reference” does not say which permission that is")
    for s in lib.get("shelves", []):
        if s.get("curriculum") != c["id"]:
            r.error("library.json", f"the shelf “{s.get('name')}” is not marked as {c['en']}. Libraries of other curriculums are never linked here")
    return True


def check(root, lib, tax, ledger, books, register, r, repository="", publishing=False):
    """Everything about the curriculum that validate.py asks. “register” holds the withdrawals."""
    if not check_settings(lib, r, repository):
        return
    c, reg, mark = rules(lib), register_of(root), label(lib)
    for s in tax["subjects"]:
        if (c.get("prefix") and not s.startswith(c["prefix"])) or any(s.startswith(x) for x in c.get("foreign_prefixes", [])):
            r.error("taxonomy.json", f"the subject “{s}” belongs to another curriculum")
    for i in ledger:
        for x in id_problems(i, c):
            r.error(f"ledger, {i}", x)
    for b in books:
        for x in id_problems(b.id, c):
            r.error(b.id, x)
        if b.identity["subject"] not in tax["subjects"]:
            r.error(b.id, f"the subject “{b.identity['subject']}” is not a subject of this library (taxonomy.json)")
        got = b.data.get("curriculum")
        if (got or mark) and (got or {}).get("id") != c["id"]:
            r.error(b.id, f"its book.json {'names the curriculum “' + str(got.get('id')) + '”' if got else 'names no curriculum'}, but this library is “{c['id']}”")
        elif mark:
            for p in b.parts:
                f = b.folder / p["files"]["markdown"]["name"]
                if f.is_file() and f'curriculum: "{both_names(mark)}"' not in f.read_text(encoding="utf-8")[:4000]:
                    r.error(p["id"], f"its Markdown does not name the curriculum “{both_names(mark)}”")
    if c.get("register"):
        gone = {i for i in register.open_ids() if ID_RE.match(i)}
        check_register(reg, c, r)
        for b in books:
            for x in register_problems(b.id, b.identity, [f.get("sha256") for f in b.source["files"]], reg):
                r.error(b.id, x)
        check_batches(reg, books, gone, r)
    if books and unpermitted(lib):
        r.error("permission", "The written permission has not been checked and recorded yet (“permission_status” in library.json). No textbook may be uploaded or published before that")
    if publishing and not books:
        r.error("publishing", "The library holds no textbook yet, so there is nothing to publish")


def update_problems(manifest, lib, name=""):
    """Why an update package is not for this library."""
    made, c = manifest.get("library"), rules(lib)
    if made is None:
        return [] if not c or name in lib.get("old_packages", []) else ["does not say which library it was made for. Packages without that line are never accepted here"]
    out = [f"was made for the library “{made.get('id')}”, but this is “{lib['id']}”"] if made.get("id") != lib["id"] else []
    if c and made.get("curriculum") != c["id"]:
        out.append(f"was made for the curriculum “{made.get('curriculum')}”, but this library is “{c['id']}”")
    if lib.get("repository") and str(made.get("repository")).lower() != lib["repository"].lower():
        out.append(f"was made for the repository {made.get('repository')}, but this is {lib['repository']}")
    return out


def site_problems(out, lib):
    """After building: no address of another curriculum anywhere, and the name of this curriculum in every page and file."""
    c, mark, bad = rules(lib), label(lib), []
    for f in sorted(Path(out).rglob("*")) if c else []:
        rel = f.relative_to(out).as_posix()
        if f.suffix not in (".html", ".json", ".txt", ".md", ".xml") or not f.is_file() or rel.startswith("assets/"):
            continue
        t = f.read_text(encoding="utf-8")
        bad += [f"{rel}: holds the address of another curriculum ({x})" for x in c.get("keep_out", []) if x in t]
        if mark and f.suffix != ".xml" and rel != "robots.txt" and not rel.startswith("search/") and mark["name_sw"] not in t:
            bad.append(f"{rel}: does not name the curriculum")
    return bad


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="do", required=True)
    s.add_parser("gate").add_argument("--repository", default="")
    s.add_parser("progress")
    o = a.parse_args()
    from library import discover
    lib, books = here(), discover(ROOT)
    if o.do == "progress":
        for p in progress(register_of(ROOT), books):
            print(f"{p['subject']} {p['medium']}: {p['in_library']} of {p['textbooks']}, {STATES[p['state']].lower()}{'' if p['list_checked'] else ', list not checked yet'}")
        return 0
    from validate import Report
    r = Report()
    try:
        trust = history(ROOT)
        if trust:
            check_trust(ROOT, trust, r)
    except ValueError as e:
        r.error("history", str(e))
    if check_settings(lib, r, o.repository) and unpermitted(lib):
        r.error("permission", "The written permission has not been checked and recorded yet. Nothing may be published")
    for e in r.errors:
        print(f"::error::{e}")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main())

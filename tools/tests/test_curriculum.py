"""Tests for the separation of two curriculums. Every book, library and repository in them is made up.

N… are things that must be refused, P… are things that must work. The same tests run in every library that uses these tools.

  python -m unittest discover -s tools/tests
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_library as base  # noqa: E402
import test_onboarding as onb  # noqa: E402
from test_library import add_book, edit, sha  # noqa: E402
import build  # noqa: E402
import curriculum  # noqa: E402
import library  # noqa: E402
import preupload  # noqa: E402
import update  # noqa: E402
import validate  # noqa: E402
import withdrawals  # noqa: E402
from onboarding import delivery, intake  # noqa: E402

OLD, NEW = "owner/library-legacy", "owner/library"
S7, S6 = "legacy-geology-std-07-em-pb-2021", "legacy-geology-std-06-em-pb-2019"          # made-up books of the old curriculum
N3 = "geology-std-03-em-pb-2023"                                                           # and one of the new one
LEGACY = {"id": "library-legacy", "repository": OLD, "permission_status": "verified", "permission_reference": "TEST/1", "citation_name": "Test Library, Old Curriculum (Mtaala wa Zamani)",
          "curriculum": {"id": "legacy", "en": "Old Curriculum", "sw": "Mtaala wa Zamani", "label": True, "band": "Standards III–VII", "notice_en": "Curriculum: Old Curriculum (Mtaala wa Zamani).", "notice_sw": "Mtaala: Mtaala wa Zamani (Old Curriculum).",
                         "prefix": "legacy-", "years": [None, 2022], "levels": ["std-07", "std-06", "std-05", "std-04", "std-03"], "mediums": ["em", "both"], "types": ["pb"], "register": True,
                         "keep_out": ["owner.github.io/library/", "github.com/owner/library/"]}}
IMPROVED = {"id": "library", "repository": NEW,
            "curriculum": {"id": "improved", "en": "Improved Curriculum", "sw": "Mtaala Ulioboreshwa", "foreign_prefixes": ["legacy-"], "years": [2023, None], "permission_gate": False}}
SITE = "https://owner.github.io/library-legacy/"


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


class Two(base.Base):
    """Two small libraries, each in its own repository folder"""

    def setUp(self):
        super().setUp()
        self.old = self.make("legacy", LEGACY, {"legacy-geology": {"en": "Geology", "sw": "Jiolojia"}}, OLD)
        write(self.old / "ledger/register.json", {"batches": [{"subject": "legacy-geology", "medium": "em", "standards": ["std-07", "std-06"], "list_checked": None, "final": None}], "textbooks": {}})
        self.commit(self.old)
        self.now = self.make("improved", IMPROVED, {"geology": {"en": "Geology", "sw": "Jiolojia"}}, NEW)
        self.commit(self.now)

    def make(self, name, settings, subjects, repository):
        root = self.new(name)
        shutil.rmtree(root / "content")
        (root / "content").mkdir()
        write(root / "ledger/identifiers.json", {"identifiers": {}})
        write(root / "library.json", {**read(root / "library.json"), **settings})
        write(root / "taxonomy.json", {**read(root / "taxonomy.json"), "subjects": subjects})
        shutil.copytree(library.ROOT / "tools", root / "tools", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        self.git(root, "init", "-q", "-b", "main")
        self.git(root, "remote", "add", "origin", f"https://github.com/{repository}.git")
        return root

    def git(self, root, *a, ok=True):
        r = subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.org", *a], capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def commit(self, root, words="work"):
        self.git(root, "add", "-A")
        self.git(root, "commit", "-q", "--allow-empty", "-m", words)

    def legacy(self, root, bid, n, register="approved", **more):
        """A complete made-up book of the old curriculum with its row in the register"""
        f = add_book(root, bid, n, **more)
        for p in f.glob("*.md"):
            p.write_text(p.read_text(encoding="utf-8").replace("---\n", '---\ncurriculum: "Old Curriculum (Mtaala wa Zamani)"\n', 1), encoding="utf-8", newline="\n")

        def fix(d):
            d["curriculum"] = {"id": "legacy", "name": "Old Curriculum", "name_sw": "Mtaala wa Zamani"}
            d["source"]["files"][0]["sha256"] = sha(base.isbn(n).encode())
            for p in d["parts"]:
                raw = (f / p["files"]["markdown"]["name"]).read_bytes()
                p["files"]["markdown"].update(bytes=len(raw), sha256=sha(raw))
        edit(f, fix)
        if register:
            self.row(root, bid, base.isbn(n), register)
        return f

    def row(self, root, bid, isbn, status="approved", **more):
        reg = read(root / "ledger/register.json")
        reg["textbooks"][bid] = {"title": f"Book {bid}", "isbn": isbn, "edition": None, "status": status, "source_sha256": [sha(isbn.encode())], "evidence": [
            {"by": "First reviewer", "date": "2027-01-02", "kind": "page", "source": "original PDF"}, {"by": "Second reviewer", "date": "2027-01-03", "kind": "list", "source": "list of the publisher"}], **more}
        write(root / "ledger/register.json", reg)

    def leave_out(self, root, bid, n):
        self.row(root, bid, base.isbn(n), "excluded", excluded={"reason": "Printed pages 12 and 13 are missing in every copy.", "evidence": "Three copies compared", "date": "2027-01-04", "by": "Owner"})

    def finish(self, root):
        reg = read(root / "ledger/register.json")
        reg["batches"][0].update(list_checked={"date": "2027-01-04", "by": ["First reviewer", "Second reviewer"]}, final={"date": "2027-01-05", "by": "Owner"})
        write(root / "ledger/register.json", reg)

    def filled(self):
        """A copy of the old-curriculum library with two finished books"""
        new = self.tmp / f"new{len(list(self.tmp.glob('new*')))}"
        shutil.copytree(self.old, new)
        self.legacy(new, S7, 71)
        self.legacy(new, S6, 61)
        self.finish(new)
        return new

    def pack(self, old, new, name="2027-01-geology"):
        out = self.tmp / f"{name}-{len(list(self.tmp.glob('*.zip')))}.zip"
        update.make(old, new, name, "Adds books", out, "2027-01-05")
        return out

    def new_curriculum_package(self, label=True):
        new = self.tmp / "improved-new"
        shutil.rmtree(new, True)
        shutil.copytree(self.now, new)
        add_book(new, N3, 31)
        p = self.pack(self.now, new, "2027-01-new-geology")
        return p if label else self.forge(p, lambda d: self.record(d, lambda m: m.pop("library")))

    def record(self, data, fn):
        n = next(k for k in data if k.startswith("UPLOAD-THESE/updates/"))
        m = json.loads(data[n])
        fn(m)
        data[n] = json.dumps(m).encode()

    def forge(self, package, fn):
        """A package that somebody changed after it was made"""
        with zipfile.ZipFile(package) as z:
            data = {n: z.read(n) for n in z.namelist()}
        fn(data)
        out = self.tmp / f"forged-{len(list(self.tmp.glob('*.zip')))}.zip"
        with zipfile.ZipFile(out, "w") as z:
            for n, raw in data.items():
                z.writestr(n, raw)
        return out

    def unpack_by_hand(self, package, root):
        """What the old guide told the owner to do: copy everything without any check"""
        with zipfile.ZipFile(package) as z:
            for n in z.namelist():
                if n.startswith("UPLOAD-THESE/"):
                    p = root / n[13:]
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(z.read(n))

    def refused(self, words, package, root):
        """ADD-PACKAGE says no, gives this reason, and has not changed a single file"""
        before = self.everything(root)
        with self.assertRaises(preupload.No) as e:
            preupload.add(package, root, say=lambda t: None)
        self.assertIn(words, str(e.exception))
        self.assertEqual(self.everything(root), before)
        self.assertEqual(list((root / ".git").glob("trial-*")), [])

    def everything(self, root):
        return {p.relative_to(root).as_posix(): sha(p.read_bytes()) for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts}

    def says(self, words, root, **k):
        e = validate.run(root, **k)[0].errors
        self.assertTrue(any(words in x for x in e), f"expected “{words}” in {e}")

    def server(self, root, repository):
        """A stand-in for GitHub on this computer. The folder still says that it belongs to github.com."""
        bare = self.tmp / f"server-{len(list(self.tmp.glob('server-*')))}.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
        self.git(root, "config", f"url.{bare}.insteadOf", f"https://github.com/{repository}.git")
        return bare

    def on_server(self, bare):
        r = subprocess.run(["git", "-C", str(bare), "ls-tree", "-r", "--name-only", "main"], capture_output=True, text=True)
        return r.stdout.split()


class MustBeRefused(Two):
    def test_N01_new_curriculum_package_into_the_empty_old_library(self):
        self.refused("was made for the library “library”, but this is “library-legacy”", self.new_curriculum_package(), self.old)
        self.refused("does not say which library it was made for", self.new_curriculum_package(label=False), self.old)
        for label in (True, False):                          # and when somebody copies it by hand, the check on GitHub says the same
            root = self.tmp / f"by-hand-{label}"
            shutil.copytree(self.old, root)
            self.unpack_by_hand(self.new_curriculum_package(label), root)
            self.says("was made for the library" if label else "does not say which library", root)
            self.says("belongs to another curriculum", root)

    def test_N02_new_curriculum_package_into_a_filled_old_library(self):
        root = self.filled()
        self.commit(root)
        self.git(root, "tag", "published/1")
        self.refused("was made for the library “library”", self.new_curriculum_package(), root)
        self.unpack_by_hand(self.new_curriculum_package(), root)
        self.says("was made for the library “library”", root, baseline_git=True)

    def test_N03_old_curriculum_package_into_the_new_library(self):
        p = self.pack(self.old, self.filled())
        self.refused("was made for the library “library-legacy”, but this is “library”", p, self.now)
        self.unpack_by_hand(p, self.now)
        self.says("was made for the library “library-legacy”", self.now)
        self.says(f"{S7}: belongs to another curriculum", self.now)

    def test_N04_identifier_without_the_prefix(self):
        root = self.filled()
        self.legacy(root, "geology-std-05-em-pb-2019", 51)
        self.says("geology-std-05-em-pb-2019: belongs to another curriculum. Every identifier here starts with “legacy-”", root)

    def test_N05_identifier_with_the_prefix_in_the_new_library(self):
        add_book(self.now, "legacy-geology-std-07-em-pb-2024", 52)
        self.says("legacy-geology-std-07-em-pb-2024: belongs to another curriculum", self.now)

    def test_N06_editions_of_the_other_curriculum_are_stopped_before_any_page_is_read(self):
        ask = lambda root, bid, n: curriculum.identity_problems(bid, {"isbn": base.isbn(n), "edition": None}, root)
        self.assertIn("is an edition of 2023. This library takes editions up to 2022", ask(self.old, "legacy-geology-std-03-em-pb-2023", 1)[0])
        self.assertIn("is an edition of 2021. This library takes editions from 2023", ask(self.now, "english-std-03-both-pb-2021", 1)[0])
        self.assertIn("has no year of edition", ask(self.now, "english-std-03-both-pb-nd", 1)[0])
        self.assertEqual(ask(self.now, N3, 1), [])

    def test_N07_textbook_that_is_not_approved_in_the_register(self):
        ask = lambda n=71, edition=None: curriculum.identity_problems(S7, {"title": f"Book {S7}", "isbn": base.isbn(n), "edition": edition}, self.old)
        self.assertIn("is not in ledger/register.json", ask()[0])
        self.row(self.old, S7, base.isbn(71), "candidate")
        self.assertIn("“candidate”, not as approved", ask()[0])
        self.row(self.old, S7, base.isbn(71))
        self.assertEqual(ask(), [])
        self.assertIn("has the isbn", ask(72)[0])
        self.assertIn("has the edition “Second Edition 2021”", ask(edition="Second Edition 2021")[0])
        root = self.filled()
        reg = read(root / "ledger/register.json")
        reg["textbooks"].pop(S7)
        write(root / "ledger/register.json", reg)
        self.says(f"{S7}: is not in ledger/register.json", root)

    def test_N07b_a_row_needs_two_reviewers_and_the_page(self):
        def row(**k):
            self.row(self.old, S7, base.isbn(71), **k)
            return validate.run(self.old)[0].errors
        one = {"by": "First reviewer", "date": "2027-01-02", "kind": "page", "source": "original PDF"}
        self.assertTrue(any("Two different reviewers" in e for e in row(evidence=[one])))
        self.assertTrue(any("Two different reviewers" in e for e in row(evidence=[one, {**one, "kind": "list"}])))
        self.assertTrue(any("seen the page with the ISBN" in e for e in row(evidence=[{**one, "kind": "text"}, {**one, "by": "Second reviewer", "kind": "text"}])))
        self.assertTrue(any("needs evidence" in e for e in row(evidence=[])))
        self.row(self.old, S7, "978-9987-09-318-3")
        self.says("correct check digit", self.old)

    def test_N08_subject_standard_medium_and_kind_of_the_other_curriculum(self):
        root = self.filled()
        tax = read(root / "taxonomy.json")
        write(root / "taxonomy.json", {**tax, "subjects": {**tax["subjects"], "arts": {"en": "Arts", "sw": "Sanaa"}}})
        self.says("the subject “arts” belongs to another curriculum", root)
        write(root / "taxonomy.json", tax)
        for bid, words in (("legacy-music-std-05-em-pb-2019", "is not a subject of this library"), ("legacy-geology-std-02-em-pb-2019", "is for “std-02”, which this library does not hold"),
                           ("legacy-geology-std-05-km-pb-2019", "has the medium “km”"), ("legacy-geology-std-05-em-tg-2019", "has the type “tg”")):
            t = self.tmp / bid
            shutil.copytree(root, t)
            self.legacy(t, bid, 81)
            self.says(words, t)

    def test_N09_no_way_from_one_curriculum_to_the_other(self):
        root = self.filled()
        lib = read(root / "library.json")
        write(root / "library.json", {**lib, "shelves": [{"name": "Other", "holds": "Everything", "url": "https://owner.github.io/library/"}]})
        self.says("Libraries of other curriculums are never linked here", root)
        out = self.site(root, SITE)                          # even if the check was not run, the builder finds the address
        bad = curriculum.site_problems(out, lib)
        self.assertTrue({"index.html", "index.json", "llms.txt"} <= {x.split(":")[0] for x in bad}, bad)

    def test_N10_the_whole_library_in_another_repository(self):
        self.says(f"These files belong to {OLD}, but this is {NEW}", self.old, repository=NEW)
        with self.assertRaisesRegex(preupload.No, "wrong repository"):
            preupload.first(self.now, self.old, say=lambda t: None)
        self.git(self.old, "remote", "set-url", "origin", f"https://github.com/{NEW}.git")
        bare = self.server(self.old, NEW)
        preupload.install_hook(self.old)
        self.commit(self.old)
        r = self.git(self.old, "push", "origin", "main", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("This is the wrong repository", r.stderr)
        self.assertEqual(self.on_server(bare), [])
        r = self.git(self.old, "push", str(bare), "main", ok=False)      # an address typed by hand
        self.assertIn("wrong repository", r.stderr)
        self.assertEqual(self.on_server(bare), [])

    def test_N11_permission_that_is_not_recorded(self):
        root = self.filled()
        good = self.pack(self.old, root)
        lib = read(root / "library.json")
        write(root / "library.json", {**lib, "permission_status": "pending", "permission_reference": ""})
        self.says("written permission has not been checked", root)
        with self.assertRaises(SystemExit):                  # no package can be made
            self.pack(self.old, root)
        write(root / "library.json", {**lib, "permission_reference": ""})
        self.says("does not say which permission that is", root)
        write(self.old / "library.json", {**lib, "permission_status": "pending", "permission_reference": ""})
        self.refused("written permission has not been checked", self.forge(good, lambda d: None), self.old)
        r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(library.ROOT / 'tools')!r}); import curriculum, library; from pathlib import Path; curriculum.ROOT = Path({str(self.old)!r}); sys.argv = ['x', 'gate', '--repository', {OLD!r}]; sys.exit(curriculum.main())"], capture_output=True, text=True)
        self.assertEqual((r.returncode, "Nothing may be published" in r.stdout), (1, True), r.stdout + r.stderr)

    def test_N12_first_upload_before_a_subject_is_finished(self):
        root = self.tmp / "half"
        shutil.copytree(self.old, root)
        self.legacy(root, S7, 71)
        self.says("The first upload of textbooks waits until one subject is finished", root)
        self.finish(root)
        self.says("is marked as finished, but std-06 is neither in the library nor excluded with a record", root)
        self.row(root, S6, base.isbn(61), "excluded")
        self.says("is excluded without a record", root)
        self.leave_out(root, S6, 61)
        self.assertEqual(validate.run(root)[0].errors, [])
        reg = read(root / "ledger/register.json")
        reg["batches"][0]["list_checked"] = None
        write(root / "ledger/register.json", reg)
        self.says("cannot be finished before the list of its textbooks was checked", root)
        self.says("there is nothing to publish", self.old, publishing=True)

    def test_N13_files_that_do_not_name_the_curriculum(self):
        root = self.filled()
        f = root / "content" / library.expected_path(S7)
        edit(f, lambda d: d.pop("curriculum"))
        self.says("names no curriculum", root)
        edit(f, lambda d: d.update(curriculum={"id": "improved", "name": "Improved Curriculum", "name_sw": "Mtaala Ulioboreshwa"}))
        self.says("names the curriculum “improved”, but this library is “legacy”", root)
        shutil.rmtree(root)
        root = self.filled()
        add_book(root, S7, 71)
        edit(root / "content" / library.expected_path(S7), lambda d: d.update(curriculum={"id": "legacy", "name": "Old Curriculum", "name_sw": "Mtaala wa Zamani"}))
        self.says("its Markdown does not name the curriculum", root)
        out = self.site(self.filled(), SITE)
        self.assertEqual(curriculum.site_problems(out, LEGACY), [])
        p = out / "legacy-geology/index.html"
        p.write_text(p.read_text(encoding="utf-8").replace("Mtaala wa Zamani", ""), encoding="utf-8")
        self.assertEqual(curriculum.site_problems(out, LEGACY), ["legacy-geology/index.html: does not name the curriculum"])

    def test_N14_git_does_not_offer_books_of_the_other_curriculum(self):
        rule = {self.old: "/content/*\n!/content/legacy-*/\n", self.now: "/content/legacy-*/\n"}
        for root, lines in rule.items():
            (root / ".gitignore").write_text(lines)
            add_book(root, S7, 71)
            add_book(root, N3, 31)
            seen = {x[3:].split("/")[1] for x in self.git(root, "status", "--porcelain", "-uall").stdout.splitlines() if "content/" in x}
            self.assertEqual(seen, {"legacy-geology"} if root == self.old else {"geology"})

    def test_N15_a_package_that_was_changed_after_it_was_made(self):
        p = self.pack(self.old, self.filled())
        book = "UPLOAD-THESE/content/" + str(library.expected_path(S7)) + "/book.json"

        def other_library(d):
            lib = {**read(self.old / "library.json"), "id": "library"}
            raw = json.dumps(lib).encode()
            d["UPLOAD-THESE/library.json"] = raw
            self.record(d, lambda m: m["files"].append({"path": "library.json", "sha256": sha(raw), "bytes": len(raw), "replaces": sha((self.old / "library.json").read_bytes())}))
        for words, fn in (("its checksum is different", lambda d: d.update({book: d[book] + b" "})), ("is missing in the package", lambda d: d.pop(book)),
                          ("is in the package but not in its record", lambda d: d.update({"UPLOAD-THESE/content/x.md": b"x"})), ("This is not an update package", lambda d: d.update({"UPLOAD-THESE/../../evil.txt": b"x"})),
                          ("This is not an update package", lambda d: d.update({"evil.txt": b"x"})), ("its record is missing", lambda d: d.pop(next(k for k in d if "/updates/" in k))),
                          ("would change what this library is (id", other_library)):
            self.refused(words, self.forge(p, fn), self.old)
        broken = self.tmp / "broken.zip"
        broken.write_bytes(p.read_bytes()[:-200])
        self.refused("not a complete ZIP file", broken, self.old)

    def test_N16_a_package_for_an_older_state_of_the_library(self):
        p = self.pack(self.old, self.filled())
        led = read(self.old / "ledger/register.json")
        led["note"] = "somebody worked on this in the meantime"
        write(self.old / "ledger/register.json", led)
        self.refused("ledger/register.json is not the version that this package was made for", p, self.old)

    def ready_to_push(self):
        self.commit(self.old)
        bare = self.server(self.old, OLD)
        preupload.install_hook(self.old)
        r = self.git(self.old, "push", "-q", "origin", "main")
        self.assertIn("Checked before the upload", r.stderr)
        return bare

    def test_N17_wrong_files_in_a_commit_never_leave_the_computer(self):
        bare = self.ready_to_push()
        start = self.git(self.old, "rev-parse", "HEAD").stdout.strip()
        before = self.on_server(bare)

        def stopped(words):
            r = self.git(self.old, "push", "origin", "main", ok=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("NOTHING WAS UPLOADED", r.stderr)
            self.assertIn(words, r.stderr)
            self.assertEqual(self.on_server(bare), before)
        # a book of the new curriculum, added and deleted again: the end state is clean, but the history would be public
        add_book(self.old, N3, 31)
        self.commit(self.old)
        shutil.rmtree(self.old / "content/geology")
        write(self.old / "ledger/identifiers.json", {"identifiers": {}})
        self.commit(self.old)
        self.assertEqual(validate.run(self.old)[0].errors, [])
        stopped("belongs to another curriculum")
        # a book of this curriculum that nobody approved
        self.git(self.old, "reset", "-q", "--hard", start)
        self.legacy(self.old, S7, 71, register="candidate")
        self.commit(self.old)
        stopped("which is not an approved textbook")
        # a private file, also when it is deleted again
        self.git(self.old, "reset", "-q", "--hard", start)
        (self.old / "docs").mkdir(exist_ok=True)
        (self.old / "docs/TIE-letter-PRIVATE.pdf").write_bytes(b"%PDF-1.4")
        self.commit(self.old)
        (self.old / "docs/TIE-letter-PRIVATE.pdf").unlink()
        self.commit(self.old)
        stopped("must stay private")
        # other settings of the library
        self.git(self.old, "reset", "-q", "--hard", start)
        lib = read(self.old / "library.json")
        write(self.old / "library.json", {**lib, "curriculum": {**lib["curriculum"], "prefix": ""}})
        self.commit(self.old)
        write(self.old / "library.json", lib)                # the folder looks right again, the commit does not
        stopped("changes what this library is (curriculum")

    def test_N18_an_incomplete_collection_is_never_called_complete(self):
        root = self.tmp / "one"
        shutil.copytree(self.old, root)
        self.legacy(root, S7, 71)
        self.leave_out(root, S6, 61)
        self.finish(root)
        self.assertEqual(validate.run(root)[0].errors, [])
        out = self.site(root, SITE)
        home, page, data = (out / "index.html").read_text(encoding="utf-8"), (out / "progress/index.html").read_text(encoding="utf-8"), read(out / "progress.json")
        for t in (home, page):
            self.assertIn("<td>1 of 2</td><td>Finished, not complete</td>", t)
            self.assertIn("1 of 2 textbooks are in the library. The collection is not complete.", t)
        self.assertIn("Standard Six: Not included. Printed pages 12 and 13 are missing in every copy.", page)
        self.assertEqual((data["batches"][0]["state"], data["batches"][0]["in_library"], data["batches"][0]["textbooks"]), ("final", 1, 2))

    def test_N19_first_setup_into_a_folder_that_is_not_empty(self):
        t = self.tmp / "clone"
        shutil.copytree(self.old, t)
        with self.assertRaisesRegex(preupload.No, "The repository is not empty"):
            preupload.first(t, self.old, say=lambda t: None)
        with self.assertRaisesRegex(preupload.No, "is not the folder of a repository"):
            preupload.first(self.tmp, self.old, say=lambda t: None)


    def test_N20_private_file_in_an_approved_book_folder_in_an_earlier_commit(self):
        bare = self.ready_to_push()
        root = self.filled()
        for n in ("content", "ledger"):
            shutil.copytree(root / n, self.old / n, dirs_exist_ok=True)
        self.commit(self.old)
        self.git(self.old, "push", "-q", "origin", "main")
        before = self.on_server(bare)
        for name in ("scan.pdf", "notes.txt"):
            f = self.old / "content" / library.expected_path(S7) / name
            f.write_bytes(b"%PDF-1.4 private")
            self.commit(self.old)
            f.unlink()
            self.commit(self.old)
            r = self.git(self.old, "push", "origin", "main", ok=False)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(f"does not list: {name}", r.stderr)
            self.assertEqual(self.on_server(bare), before)
            self.git(self.old, "reset", "-q", "--hard", "origin/main")

    def test_N21_library_id_changed_directly_in_the_empty_repository(self):
        bare = self.ready_to_push()
        before = self.on_server(bare)
        write(self.old / "library.json", {**read(self.old / "library.json"), "id": "another"})
        self.says("what this library is was changed (id)", self.old)            # against the history, as GitHub does it
        self.commit(self.old)
        self.says("what this library is was changed (id)", self.old)
        r = self.git(self.old, "push", "origin", "main", ok=False)
        self.assertIn("What this library is was changed", r.stderr)
        self.assertEqual(self.on_server(bare), before)
        (self.old / ".git" / curriculum.PIN).unlink()
        self.assertIn("no record", self.git(self.old, "push", "origin", "main", ok=False).stderr)

    def test_N22_removed_permission_fields(self):
        root = self.filled()
        lib = read(root / "library.json")
        for gone in (("permission_status",), ("permission_reference",), ("permission_status", "permission_reference")):
            write(root / "library.json", {k: v for k, v in lib.items() if k not in gone})
            self.says("permission", root)
        write(self.old / "library.json", {k: v for k, v in read(self.old / "library.json").items() if not k.startswith("permission_s")})
        self.says("“permission_status” must be", self.old)

    def test_N23_title_identity_and_source_must_match_the_register(self):
        for words, fn in (("has the title", lambda d: d["identity"].update(title="Another Book")), ("was not made from the source files", lambda d: d["source"]["files"][0].update(sha256="1" * 64)),
                          ("was not made from the source files", lambda d: d["source"]["files"][0].pop("sha256")), ("was not made from the source files", lambda d: d["source"]["files"].append({"name": "y.pdf", "sha256": "2" * 64}))):
            root = self.filled()
            edit(root / "content" / library.expected_path(S7), fn)
            self.says(words, root)
        root = self.filled()
        reg = read(root / "ledger/register.json")
        del reg["textbooks"][S7]["source_sha256"]
        write(root / "ledger/register.json", reg)
        self.says("needs “source_sha256”", root)

    def test_N24_inventory_reduced_without_authority(self):
        bare = self.ready_to_push()
        before = self.on_server(bare)
        start = self.git(self.old, "rev-parse", "HEAD").stdout.strip()
        reg = read(self.old / "ledger/register.json")
        reg["batches"][0]["standards"] = ["std-07"]
        write(self.old / "ledger/register.json", reg)
        self.says("batch:legacy-geology/em/std-06 was removed without", self.old)
        self.commit(self.old)
        self.says("was removed without", self.old)
        self.assertIn("was removed without", self.git(self.old, "push", "origin", "main", ok=False).stderr)
        self.assertEqual(self.on_server(bare), before)
        for bad in ({"by": "Somebody"}, {"reason": "short"}):
            self.authorise(self.old, ["batch:legacy-geology/em/std-06"], **bad)
            self.says("an authorised change needs", self.old)
            self.says("was removed without", self.old)
        # authorised: passes, is uploaded, and the record stays
        self.git(self.old, "reset", "-q", "--hard", start)
        write(self.old / "ledger/register.json", reg)
        self.authorise(self.old, ["batch:legacy-geology/em/std-06"])
        self.commit(self.old)
        self.git(self.old, "push", "-q", "origin", "main")
        (self.old / "ledger/changes.json").unlink()
        self.says("permanent", self.old)

    def authorise(self, root, remove, **more):
        write(root / "ledger/changes.json", {"changes": [{"date": "2027-02-01", "by": read(root / "library.json")["owner"], "reason": "The publisher confirms that this book never existed.", "remove": remove, **more}]})

    def test_N25_taxonomy_subject_removed_or_added(self):
        tax = read(self.old / "taxonomy.json")
        more = {**tax, "subjects": {**tax["subjects"], "legacy-art": {"en": "Art", "sw": "Sanaa"}}}
        write(self.old / "taxonomy.json", more)
        self.assertEqual(validate.run(self.old)[0].errors, [])
        self.commit(self.old)
        write(self.old / "taxonomy.json", tax)
        self.says("subject:legacy-art was removed without", self.old)
        self.authorise(self.old, ["subject:legacy-art"])
        self.assertEqual(validate.run(self.old)[0].errors, [])

    def test_N26_a_hook_that_git_does_not_run_is_not_accepted(self):
        new = self.filled()
        p = self.pack(self.old, new)
        self.git(self.old, "config", "core.hooksPath", "elsewhere")
        self.refused("does not run the check before uploading", p, self.old)
        self.git(self.old, "config", "--unset", "core.hooksPath")
        with mock.patch.object(preupload, "find_git", lambda: None):
            self.refused("Git was not found", p, self.old)
        told = []
        preupload.add(p, self.old, say=told.append)
        self.assertIn("The check before every upload is switched on and was tried", told)


    def test_N27_a_failed_first_setup_leaves_the_folder_as_it_was(self):
        t = self.tmp / "clone"
        t.mkdir()
        self.git(t, "init", "-q", "-b", "main")
        self.git(t, "remote", "add", "origin", f"https://github.com/{OLD}.git")
        (t / "README.md").write_bytes(b"# made by GitHub\r\n")
        (t / ".gitignore").write_bytes(b"own\n")
        whole = lambda: {p.relative_to(t).as_posix(): p.read_bytes() if p.is_file() else None for p in t.rglob("*")}
        before = whole()
        real = preupload.put

        def breaks(root, name, raw):
            if name == "library.json":
                raise OSError("disk full")
            real(root, name, raw)
        for change, error in ((mock.patch.object(preupload, "find_git", lambda: None), preupload.No), (mock.patch.object(preupload, "put", breaks), OSError),
                              (mock.patch.object(preupload.subprocess, "run", side_effect=KeyboardInterrupt), KeyboardInterrupt)):
            with change, self.assertRaises(error):
                preupload.first(t, self.old, say=lambda t: None)
            after = whole()
            after.pop(".git/hooks", None)
            self.assertEqual(after, {k: v for k, v in before.items() if k != ".git/hooks"})
        preupload.first(t, self.old, say=lambda t: None)                  # and it works afterwards
        self.assertTrue((t / ".git" / curriculum.PIN).is_file())

    def test_N28_wording_changes_only_with_an_authorised_record_and_identity_never(self):
        bare = self.ready_to_push()
        lib = read(self.old / "library.json")
        new = {"band": "Archive, Standards III–VII", "notice_en": "Archive of the Old Curriculum (Mtaala wa Zamani).", "notice_sw": "Kumbukumbu: Mtaala wa Zamani (Old Curriculum)."}
        change = lambda **k: write(self.old / "library.json", {**lib, "curriculum": {**lib["curriculum"], **k}})

        def record(*records):
            write(self.old / "ledger/changes.json", {"changes": [{"date": "2027-03-01", "by": lib["owner"], "reason": "The collection is now kept as an archive.", **x} for x in records]})
        change(**new)
        self.says("without an authorised record", self.old)
        record({"wording": {**new, "band": "Something else"}})
        self.says("without an authorised record", self.old)
        for bad in ({"wording": {"notice_en": "Archive."}}, {"wording": {"id": "improved"}}, {"wording": new, "by": "Somebody"}):
            record(bad)
            self.says("an authorised change needs", self.old)
        record({"wording": new})
        self.assertEqual(validate.run(self.old)[0].errors, [])
        self.commit(self.old)
        self.git(self.old, "push", "-q", "origin", "main")
        self.assertIn(new["band"], subprocess.run(["git", "-C", str(bare), "show", "main:library.json"], capture_output=True, encoding="utf-8").stdout)
        for k, v in (("id", "other"), ("en", "Archive"), ("sw", "Kumbukumbu"), ("prefix", ""), ("years", [None, 2030]), ("levels", ["std-01"]), ("label", False), ("register", False), ("permission_gate", False)):
            change(**new, **{k: v})
            self.says("what this library is was changed (curriculum)", self.old)
        change(**new)
        (self.old / "ledger/changes.json").unlink()
        self.says("permanent", self.old)


class MustWork(Two):
    def test_P01_the_right_package_from_the_check_to_the_server(self):
        new = self.filled()
        self.commit(self.old)
        bare = self.server(self.old, OLD)
        self.git(self.old, "push", "-q", "origin", "main")
        p, told = self.pack(self.old, new), []
        n = preupload.add(p, self.old, say=told.append)
        self.assertEqual([x for x in told if "not" in x], [])
        self.assertIn("Every textbook is approved in the register", told)
        self.assertIn("Permission: recorded, TEST/1", told)
        self.assertEqual({k: v for k, v in self.everything(self.old).items() if not k.startswith("updates/")}, self.everything(new))
        self.assertEqual(len(self.git(self.old, "status", "--porcelain", "-uall").stdout.splitlines()), n)
        self.assertEqual(preupload.add(p, self.old, say=told.append), n)            # doing it twice does no harm
        self.commit(self.old, "Adds geology")
        r = self.git(self.old, "push", "-q", "origin", "main")
        self.assertIn("2 textbooks in the library", r.stderr)
        self.assertIn(f"content/{library.expected_path(S7)}/book.json", self.on_server(bare))
        self.assertEqual(validate.run(self.old, baseline_git=True, repository=OLD, publishing=True)[0].errors, [])

    def test_P10_the_first_commit_of_a_new_repository_holds_only_a_readme(self):
        self.git(self.old, "update-ref", "-d", "HEAD")
        self.git(self.old, "rm", "-q", "-r", "--cached", ".")
        (self.old / "README.md").write_text("# library-legacy")
        self.git(self.old, "add", "README.md")
        self.git(self.old, "commit", "-q", "-m", "Initial commit")
        self.commit(self.old)
        bare = self.server(self.old, OLD)
        preupload.install_hook(self.old)
        self.git(self.old, "push", "-q", "origin", "main")
        self.assertIn("library.json", self.on_server(bare))

    def test_P02_every_page_prompt_and_file_names_the_curriculum(self):
        s = build.Site(self.filled(), self.tmp / "s", SITE, OLD, "0" * 40, {}, "2027-01-06")
        s.build()
        out = self.tmp / "s"
        self.assertEqual(build.check_links(out, SITE)[1], [])
        self.assertEqual(curriculum.site_problems(out, LEGACY), [])
        b = s.books[0]
        for t in (s.prompt(b), s.prompt(b, b.parts[0]), s.level_prompt("", "All books", s.books)):
            self.assertIn("Curriculum: Old Curriculum (Mtaala wa Zamani).", t.split("\n")[2])
        with mock.patch.dict(b.data["identity"], language="sw"):
            self.assertIn("Mtaala: Mtaala wa Zamani (Old Curriculum).", s.prompt(b))
            self.assertIn("Mtaala: Mtaala wa Zamani (Old Curriculum).", s.prompt(b, b.parts[0]))
        for f in ("index.json", "catalog.json", "progress.json", "state.json", "legacy-geology/index.json", f"{b.rel}/index.json", f"{b.rel}/book.json", f"{b.rel}/topics.json"):
            self.assertEqual(read(out / f)["curriculum"]["id"], "legacy", f)
        self.assertIn('<p class="curriculum"><b lang="sw">Mtaala wa Zamani</b>', (out / b.rel / "ch-01/index.html").read_text(encoding="utf-8"))
        self.assertIn("All 2 textbooks of this collection are in the library.", (out / "index.html").read_text(encoding="utf-8"))

    def test_P03_a_book_can_still_be_withdrawn(self):
        root = self.filled()
        base_ = self.tmp / "before"
        shutil.copytree(root, base_)
        write(root / "ledger/withdrawals.json", {"withdrawals": [{"id": S6, "date": "2027-03-01", "reason": "The publisher asked for it"}]})
        shutil.rmtree(root / "content" / library.expected_path(S6))
        self.assertEqual(validate.run(root, baseline=base_)[0].errors, [])
        p = curriculum.progress(curriculum.register_of(root), library.discover(root), withdrawals.Register.read(root).open_ids())[0]
        self.assertEqual((p["in_library"], p["state"], p["standards"][1]["state"]), (1, "final", "withdrawn"))
        self.assertIn("No longer in the library", (self.site(root, SITE) / "progress/index.html").read_text(encoding="utf-8"))

    def test_P04_a_corrected_book_and_a_later_subject(self):
        one = self.filled()
        self.commit(one)
        two = self.tmp / "later"
        shutil.copytree(one, two)
        self.legacy(two, S7, 71, version="1.0.1", words="corrected", history=[{"version": "1.0.1", "date": "2027-02-01", "summary": "One word was corrected."}, {"version": "1.0.0", "date": "2027-01-05", "summary": "First version."}])
        reg = read(two / "ledger/register.json")
        reg["batches"].append({"subject": "legacy-biology", "medium": "em", "standards": ["std-07", "std-06"], "list_checked": None, "final": None})
        write(two / "ledger/register.json", reg)
        tax = read(two / "taxonomy.json")
        write(two / "taxonomy.json", {**tax, "subjects": {**tax["subjects"], "legacy-biology": {"en": "Biology", "sw": "Biolojia"}}})
        self.legacy(two, "legacy-biology-std-07-em-pb-2020", 77)         # after the first finished subject, single books may follow
        preupload.add(self.pack(one, two, "2027-02-later"), one, say=lambda t: None)
        self.assertEqual({b.id: b.version for b in library.discover(one)}, {S7: "1.0.1", S6: "1.0.0", "legacy-biology-std-07-em-pb-2020": "1.0.0"})
        self.assertIn("The collection is not complete, and its complete list is still being checked", (self.site(one, SITE) / "index.html").read_text(encoding="utf-8"))

    def test_P05_the_next_library_of_the_same_curriculum(self):
        with mock.patch.object(delivery, "ROOT", self.filled()), mock.patch.object(delivery, "main_address", lambda f: SITE):
            shelf = delivery.new_shelf(self.tmp / "library-legacy-km", "Test Library, Kiswahili medium", "English medium", ["km"])
        lib, reg = read(shelf / "library.json"), read(shelf / "ledger/register.json")
        self.assertEqual((lib["id"], lib["repository"], lib["permission_status"], lib["curriculum"]["mediums"]), ("library-legacy-km", "owner/library-legacy-km", "pending", ["km"]))
        self.assertEqual((lib["shelves"][0]["curriculum"], reg["textbooks"], [(b["medium"], b["final"]) for b in reg["batches"]]), ("legacy", {}, [("km", None)]))
        self.assertEqual(validate.run(shelf)[0].errors, [])
        self.assertEqual(curriculum.site_problems(self.site(shelf, "https://owner.github.io/library-legacy-km/"), lib), [])
        self.legacy(shelf, "legacy-geology-std-07-em-pb-2021", 71)
        self.says("has the medium “em”. This library holds only: km", shelf)

    def test_P06_the_new_library_works_as_before(self):
        new = self.tmp / "improved-new"
        p = self.new_curriculum_package()
        preupload.add(p, self.now, say=lambda t: None)
        self.assertEqual({k: v for k, v in self.everything(self.now).items() if not k.startswith("updates/")}, self.everything(new))
        lib = read(self.now / "library.json")
        out = self.site(self.now, "https://owner.github.io/library/")
        self.assertFalse((out / "progress").exists())
        self.assertNotIn('class="curriculum"', (out / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(lib["id"], "library")

    def test_P07_the_first_setup_into_the_empty_repository(self):
        (self.old / "README.md").write_text("# The library")
        t = self.tmp / "clone"
        t.mkdir()
        self.git(t, "init", "-q", "-b", "main")
        self.git(t, "remote", "add", "origin", f"git@github.com:{OLD.upper()}.git")      # other forms of the same address
        (t / "README.md").write_text("# library-legacy")
        n = preupload.first(t, self.old, say=lambda t: None)
        self.assertEqual(self.everything(t), self.everything(self.old))
        self.assertEqual(n, len(self.everything(self.old)))
        hook = (t / ".git/hooks/pre-push").read_bytes()
        self.assertTrue(hook.startswith(b"#!/bin/sh\n") and b"\r" not in hook and Path(sys.executable).as_posix().encode() in hook)
        preupload.install_hook(t, "C:/It's here/python.exe")
        self.assertIn(b"exec 'C:/It'\\''s here/python.exe' -B tools/preupload.py push", (t / ".git/hooks/pre-push").read_bytes())
        (t / ".git/hooks/pre-push").write_text("#!/bin/sh\n# another program\n")
        self.assertIn("Another program already uses", preupload.install_hook(t))

    def test_P08_the_name_of_the_ministry_is_no_subject(self):
        subjects = {"legacy-st": {"en": "Science and Technology", "sw": "Sayansi na Teknolojia"}, "legacy-maths": {"en": "Mathematics", "sw": "Hisabati"}}
        ministry = ["Education, Science and Technology", "Elimu, Sayansi na Teknolojia"]
        text = "Mathematics Pupil’s Book. Ministry of Education,\nScience and Technology. Ministry of Education, Science and Technology"
        self.assertEqual(intake.subject_in(text, subjects), "legacy-st")
        self.assertEqual(intake.subject_in(text, subjects, ministry), "legacy-maths")
        self.assertEqual(intake.subject_in("Science and Technology Standard Seven", subjects, ministry), "legacy-st")
        self.assertEqual(intake.subject_in("nothing", subjects, ministry), "")


class ThisLibrary(unittest.TestCase):
    """The settings of the library in which these files are"""

    def setUp(self):
        self.root = library.ROOT
        self.lib = curriculum.here()
        self.c = curriculum.rules(self.lib)
        if not self.c:
            self.skipTest("this library has no rules about a curriculum")

    def test_settings(self):
        r = validate.Report()
        self.assertTrue(curriculum.check_settings(self.lib, r))
        self.assertEqual(r.errors, [])

    def test_git_hides_the_books_of_other_curriculums(self):
        lines = (self.root / ".gitignore").read_text(encoding="utf-8").split("\n")
        if self.c.get("prefix"):
            self.assertLess(lines.index("/content/*"), lines.index(f"!/content/{self.c['prefix']}*/"))
        for x in self.c.get("foreign_prefixes", []):
            self.assertIn(f"/content/{x}*/", lines)

    def test_the_checks_are_connected(self):
        read_ = lambda p: (self.root / p).read_text(encoding="utf-8")
        self.assertIn('--repository "$GITHUB_REPOSITORY"', read_(".github/workflows/check.yml"))
        self.assertIn('curriculum.py gate --repository "$GITHUB_REPOSITORY"', read_(".github/workflows/publish.yml"))
        self.assertIn('--repository "$GITHUB_REPOSITORY" --publishing', read_(".github/workflows/publish.yml"))
        cmd = (self.root / "ADD-PACKAGE.cmd").read_bytes()
        self.assertIn(b"tools\\preupload.py open", cmd)
        self.assertEqual(cmd.count(b"\n"), cmd.count(b"\r\n"))


@unittest.skipUnless(onb.READY, "Tesseract or the packages of onboard.py setup are not here")
@unittest.skipIf(os.environ.get("ONBOARDING_NESTED"), "already inside a rehearsal")
class LegacyRehearsal(onb.Rehearsal):
    """One made-up book of the old curriculum on the whole way: ZIP, register, reading, accuracy check, package, ADD-PACKAGE, push"""

    test_new_subject_from_zip_to_package = None

    def run_tool(self, *a, ok=True):
        """ok=None: the step may say yes or no, and the test looks at the words"""
        if ok is not None:
            return super().run_tool(*a, ok=ok)
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "ONBOARDING_NESTED": "1"}
        r = subprocess.run([sys.executable, str(self.lib / "tools" / "onboard.py"), *map(str, a)], capture_output=True, text=True, env=env)
        return r.stdout + r.stderr

    def make_library(self):
        lib = {**read(self.lib / "library.json"), **LEGACY, "permission_status": "pending", "permission_reference": ""}
        write(self.lib / "library.json", lib)
        tax = read(self.lib / "taxonomy.json")
        write(self.lib / "taxonomy.json", {**tax, "not_a_subject": ["Education, Science and Technology"], "subjects": {"legacy-earth-technology": {"en": "Earth and Technology", "sw": "Dunia na Teknolojia"}}})
        shutil.rmtree(self.lib / "content")
        (self.lib / "content").mkdir()
        write(self.lib / "ledger/identifiers.json", {"identifiers": {}})
        write(self.lib / "ledger/register.json", {"batches": [{"subject": "legacy-earth-technology", "medium": "em", "standards": ["std-07"], "list_checked": None, "final": None}], "textbooks": {
            "legacy-earth-technology-std-07-em-pb-2021": {"title": "Earth and Technology", "isbn": "978-9900-777-01-4", "edition": "Second Edition 2021", "status": "candidate", "evidence": [{"by": "A", "date": "2027-01-01", "kind": "list", "source": "list"}]}}})
        shutil.copy(library.ROOT / "ADD-PACKAGE.cmd", self.lib)
        with open(self.lib / ".gitignore", "a", encoding="utf-8", newline="\n") as f:
            f.write("/content/*\n!/content/legacy-*/\n")
        self.g("remote", "add", "origin", f"https://github.com/{OLD}.git")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "empty library of the old curriculum")

    def g(self, *a, ok=True, where=None):
        r = subprocess.run(["git", "-C", str(where or self.lib), "-c", "user.name=t", "-c", "user.email=t@example.org", *a], capture_output=True, text=True)
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return r

    def test_P09_from_the_zip_to_the_server(self):
        self.make_library()
        clone = self.tmp / "clone"                           # the owner's folder
        self.g("clone", "-q", str(self.lib), str(clone))
        self.g("remote", "set-url", "origin", f"https://github.com/{OLD}.git", where=clone)
        pages = [(["# Earth and Technology", "Pupil’s Book", "Standard Seven", "Tanzania Institute of Education"], None),
                 (["© Tanzania Institute of Education 2021", "Published 2020, Second Edition 2021", "ISBN 978-9900-777-01-4", "Ministry of Education, Science and Technology", "This book does not exist. It was made to test the library tools."], "ii")] + [(l, n) for n, l in onb.EN.items()]
        pdf = self.made.letters("earth 7.pdf", pages)
        z = self.tmp / "Earth.zip"
        with zipfile.ZipFile(z, "w") as q:
            q.write(pdf, "Std 7/earth 7.pdf")
        out = self.run_tool("start", "--work", self.work, "--zip", z)
        i = json.loads(self.file(1, "identity.json").read_text(encoding="utf-8"))
        self.assertEqual((i["subject"], i["level"], i["medium"], i["type"], i["year"], i["isbn"]), ("legacy-earth-technology", "std-07", "em", "pb", 2021, "978-9900-777-01-4"))
        self.assertTrue(any("The register knows this ISBN as legacy-earth-technology-std-07-em-pb-2021, status “candidate”" in n for n in i["notes"]), i["notes"])
        self.step("pages", 1)
        self.change(1, "identity.json", lambda d: d.update(confirmed=True, title="Earth and Technology Pupil’s Book Standard Seven", publication="Published 2020, Second Edition 2021", edition="Second Edition 2021", publisher="Tanzania Institute of Education",
                                                           copyright="© Tanzania Institute of Education 2021", syllabus="2020", parts=[{"title": "Whole numbers", "from": "1", "to": "3"}, {"title": "Fractions", "from": "4", "to": "6"}]))
        self.change(1, "pages.json", lambda d: d.update(untouched=False))
        self.assertIn("“candidate”, not as approved", self.step("accept-pages", 1, ok=False))       # nothing is read before the row is approved
        reg = read(self.lib / "ledger/register.json")
        row = reg["textbooks"]["legacy-earth-technology-std-07-em-pb-2021"]
        row.update(status="approved", title="Earth and Technology Pupil’s Book Standard Seven", source_sha256=[sha(pdf.read_bytes())])      # both as on the title page and the PDF
        row["evidence"].append({"by": "B", "date": "2027-01-02", "kind": "page", "source": "original PDF"})
        write(self.lib / "ledger/register.json", reg)
        self.step("accept-pages", 1)
        self.step("read", 1)
        front = "=== cover\n## Earth and Technology\nPupil’s Book\nStandard Seven\nTanzania Institute of Education\n=== ii\n" + "\n".join(pages[1][0]) + "\n"
        body = onb.draw_text(None)
        text = front + body[body.index("=== 1\n"):]
        text = re.sub(r"\n(?:@(?:fig|pic)|[~?] ).*", "", text)       # these pages have no pictures
        self.file(1, "text.txt").write_text(text, encoding="utf-8")
        self.step("done", 1, "--pages", "cover,ii,1-6")
        out = self.step("check", 1, ok=None)
        if "Nothing to repair" not in out:                   # words that only the reader could see
            todo = re.findall(r"^\s+(?:page )?(\S+):? .*?“([^”]+)”", out, re.M)
            self.file(1, "accepted.txt").write_text("\n".join(f"{p.rstrip(':')} | {w} | it stands on the page" for p, w in todo), encoding="utf-8")
            self.step("check", 1)
        self.step("figures", 1)
        self.step("accept-figures", 1)
        self.step("sample", 1)
        self.type_again(1)
        self.step("compare", 1, ok=None)
        f = self.file(1, "audit", "differences.txt")
        f.write_text(re.sub(r"^(P\d+-\d+) \| \? \| (.*) \| $", r"\1 | typed | \2 | the page shows “the”", f.read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
        self.assertIn("passed", self.step("compare", 1))
        self.step("make", 1)
        b = library.discover(self.lib)[0]
        self.assertEqual((b.id, b.data["curriculum"]["id"]), ("legacy-earth-technology-std-07-em-pb-2021", "legacy"))
        self.assertIn("Test Library, Old Curriculum (Mtaala wa Zamani), legacy-earth-technology-std-07-em-pb-2021, version 1.0.0", b.citation)
        md = (b.folder / f"{b.id}-ch-01.md").read_text(encoding="utf-8")
        self.assertIn('curriculum: "Old Curriculum (Mtaala wa Zamani)"', md)
        self.assertIn("Curriculum: Old Curriculum (Mtaala wa Zamani).", md)

        # save and go on elsewhere: the approved row is not lost
        self.run_tool("save", "--work", self.work, "--out", self.tmp / "progress.zip")
        fresh, old = self.tmp / "fresh", self.lib
        self.g("clone", "-q", str(self.lib), str(fresh))
        self.g("remote", "set-url", "origin", f"https://github.com/{OLD}.git", where=fresh)
        self.lib = fresh
        self.run_tool("resume", "--work", self.tmp / "work2", "--progress", self.tmp / "progress.zip", "--zip", z)
        self.assertEqual(read(fresh / "ledger/register.json"), read(old / "ledger/register.json"))
        self.work = self.tmp / "work2"

        # no package before the subject is finished and the permission is recorded
        pack = lambda ok: self.run_tool("package", "--work", self.work, "--name", "2027-01-earth-7", "--summary", "Adds Earth and Technology Standard Seven", "--out", self.tmp / "out", ok=ok)
        out = pack(False)
        self.assertIn("waits until one subject is finished", out)
        self.assertIn("written permission has not been checked", out)
        reg = read(fresh / "ledger/register.json")
        reg["batches"][0].update(list_checked={"date": "2027-01-04", "by": ["A", "B"]}, final={"date": "2027-01-05", "by": "Owner"})
        write(fresh / "ledger/register.json", reg)
        write(fresh / "library.json", {**read(fresh / "library.json"), "permission_status": "verified", "permission_reference": "TEST/1"})
        pack(True)
        ready = self.tmp / "out" / "LEGACY_2027-01-earth-7_UPDATE_ONLY.zip"
        with zipfile.ZipFile(ready) as q:
            how = q.read("HOW-TO-UPLOAD.txt").decode()
        self.assertIn("Do not extract this ZIP", how)
        self.assertTrue((self.tmp / "out" / "LEGACY_2027-01-earth-7_REPORT.md").is_file())

        # the owner's folder: with the owner's own copy of the tools
        r = subprocess.run([sys.executable, str(clone / "tools/preupload.py"), "open", str(ready)], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ALL CHECKS PASSED", r.stdout)
        shown = len(self.g("status", "--porcelain", "-uall", where=clone).stdout.splitlines())
        self.assertIn(f"GitHub Desktop now shows {shown} files", how)
        bare = self.tmp / "server.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
        self.g("config", f"url.{bare}.insteadOf", f"https://github.com/{OLD}.git", where=clone)
        self.g("add", "-A", where=clone)
        self.g("commit", "-q", "-m", "Adds Earth and Technology Standard Seven", where=clone)
        r = self.g("push", "origin", "main", where=clone)
        self.assertIn("1 textbook in the library", r.stderr)


if __name__ == "__main__":
    unittest.main()

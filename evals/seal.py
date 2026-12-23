"""Check and seal the held-out fixtures without showing their text (stdlib only).

  check DIR   every assertion and grader must pass a known-good answer and fail a
              known-bad one. Prints counts only; --verbose is for the author agent.
  seal DIR    check, then commit DIR as the root of branch heldout-sealed with git
              plumbing (never checked out here), push it, and write the manifest.
  clean       remove any copy of the sealed branch from this clone. A plain clone or
              fetch brings it in, so this is the first step in a new session.
  fetch DIR   unpack the sealed commit into DIR (outside the repo) and check every
              file against evals/heldout/MANIFEST.sha256.

  remove DIR  delete an unpacked copy, or an eval root that ran on the set, once done

Folders holding held-out text are listed in REGISTRY. run.py won't run model-written
code (the python_tests grader) while any of them exists, since that code could read it.

Each fixture folder also holds refs/:
  good.md      a full skill-style reply that passes every assertion
  good-plain.md  a full reply as an assistant without a skill would write it; it must
               pass every neutral assertion, or the check isn't neutral
  bad.json     {assertion name: a full reply that fails that assertion}
  outputs.json (task fixtures) [{"id", "good", "bad"}], one per input
  degraded.md  (task fixtures) a clearly worse prompt that keeps the slot, for the sanity run

Objects go through a temporary bare repository that is deleted afterwards, never
this clone, so `git log --all` or a search here can't show held-out text. fetch, and
run.py on the sealed set, refuse to work while this clone holds a copy.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import shutil
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assertions  # noqa: E402
import graders  # noqa: E402
import harness  # noqa: E402
import stats  # noqa: E402

REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "heldout")
BRANCH = "heldout-sealed"
REGISTRY = os.path.expanduser("~/.enhance-heldout-folders")
IDS = {"H-T1", "H-T2", "H-R1", "H-R2", "H-R3", "H-R4", "H-R5", "H-R6"}
NEEDED = {"id", "kind", "invocation", "input_file", "turn1", "assertions"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def judge(a, original, reply):
    ex = harness.extract(reply, original)
    return ex.status == "prompt" and assertions.check(a, original, ex.prompt, reply)


def check_fixture(d):
    """Return (checks run, [problems]). Problems name assertions, never their content."""
    fx = json.loads(read(os.path.join(d, "fixture.json")))
    bad = []
    if NEEDED - set(fx):
        return 0, ["missing keys %s" % sorted(NEEDED - set(fx))]
    if fx["invocation"] not in ("slash", "natural", "path"):
        bad.append("invocation must be slash, natural or path, so the baseline can run")
    if fx["invocation"] != "path" and "<<INPUT>>" not in fx["turn1"]:
        bad.append("turn1 must contain <<INPUT>>")
    if fx.get("approve"):
        bad.append("held-out fixtures have no approval turn")
    if len(harness.SLOT.findall(read(os.path.join(d, fx["input_file"])))) != 1 and fx["kind"] == "task":
        bad.append("a task prompt needs exactly one slot")
    original = read(os.path.join(d, fx["input_file"]))
    answers = read(os.path.join(d, "answers.md"))
    if "approve" in answers.lower():
        bad.append("answers.md must not approve anything")
    plain = read(os.path.join(d, "refs", "good-plain.md"))
    good, mutants = read(os.path.join(d, "refs", "good.md")), json.loads(read(os.path.join(d, "refs", "bad.json")))
    n = 0
    if not any(a["tag"] == "neutral" for a in fx["assertions"]):
        bad.append("no neutral assertion")
    for a in fx["assertions"]:
        n += 1
        if a["type"] not in assertions.TYPES or a["tag"] not in ("neutral", "style") or (a["tier"] == "hard" and a["tag"] != "neutral"):
            bad.append("%s: bad type, tag or tier" % a["name"])
            continue
        if not judge(a, original, good):
            bad.append("%s: fails the good reply" % a["name"])
        if a["tag"] == "neutral" and not judge(a, original, plain):
            bad.append("%s: tagged neutral but fails the plain-style good reply" % a["name"])
        if a["name"] not in mutants:
            bad.append("%s: no bad reply" % a["name"])
        elif harness.extract(mutants[a["name"]], original).status != "prompt":
            bad.append("%s: bad reply has no prompt, so it fails for the wrong reason" % a["name"])
        elif judge(a, original, mutants[a["name"]]):
            bad.append("%s: passes its bad reply" % a["name"])
    if fx["kind"] == "task":
        kind, args = graders.load_grader(d)
        rows = [json.loads(l) for l in read(os.path.join(d, fx["inputs_file"])).splitlines() if l.strip()]
        outs = {o["id"]: o for o in json.loads(read(os.path.join(d, "refs", "outputs.json")))}
        if not harness.insert(read(os.path.join(d, "refs", "degraded.md")), original, "x")[0]:
            bad.append("degraded.md lost the input slot, so it would fail without testing anything")
        if len(rows) != 8:
            bad.append("needs 8 inputs")
        for i, row in enumerate(rows, 1):
            n += 1
            o = outs.get(row["id"], {})
            if not graders.grade(kind, o.get("good"), row["expected"], args):
                bad.append("input %d: grader fails the good output" % i)
            if graders.grade(kind, o.get("bad"), row["expected"], args):
                bad.append("input %d: grader passes the bad output" % i)
    return n, bad


def cmd_check(a):
    ids, failed, total = set(os.listdir(a.dir)), 0, 0
    if ids != IDS:
        print("fixture set differs from the 8 expected ids")
        failed += 1
    for fid in sorted(ids & IDS):
        try:
            n, bad = check_fixture(os.path.join(a.dir, fid))
        except Exception as e:  # report the kind of error only: its text could quote a fixture
            n, bad = 0, ["%s%s" % (type(e).__name__, ": %s" % e if a.verbose else "")]
        total, failed = total + n, failed + len(bad)
        print("%s: %d checks, %d problems" % (fid, n, len(bad)))
        if a.verbose:
            print("\n".join("   " + b for b in bad))
    print("TOTAL: %d checks; each passed a good answer and failed a bad one" % total if not failed else "NOT READY: %d problems" % failed)
    return failed == 0


def git(store, *args, **kw):
    """Run git in the private store, never in the working clone."""
    return subprocess.run(["git", "--git-dir", store] + list(args), check=True, capture_output=True, **kw).stdout


def show(*args, check=True):
    """Run git in the working clone."""
    return subprocess.run(["git", "-C", REPO] + list(args), check=check, capture_output=True, text=True).stdout.strip()


@contextlib.contextmanager
def private_store():
    d = tempfile.mkdtemp(prefix="store-")
    try:
        subprocess.run(["git", "init", "-q", "--bare", d], check=True)
        git(d, "remote", "add", "origin", show("remote", "get-url", "origin"))
        for key in ("user.name", "user.email"):
            git(d, "config", key, show("config", key))
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def held_refs():
    return [l for l in show("for-each-ref", "--format=%(refname)").splitlines() if l.endswith("/" + BRANCH)]


def local_copy():
    """Why this clone could show held-out text, or None."""
    if held_refs():
        return "this clone has the %s branch" % BRANCH
    path = os.path.join(OUT, "SEALED_COMMIT")
    if os.path.exists(path) and subprocess.run(["git", "-C", REPO, "cat-file", "-e", read(path).strip()], capture_output=True).returncode == 0:
        return "this clone still holds the sealed commit"
    return None


def refuse_local_copy():
    why = local_copy()
    if why:
        raise SystemExit(why + "; run `python3 -I evals/seal.py clean` first")


def cmd_clean(a):
    before = local_copy()
    skip = "^refs/heads/" + BRANCH  # keeps later fetches away from the branch
    if skip not in show("config", "--get-all", "remote.origin.fetch", check=False).splitlines():
        show("config", "--add", "remote.origin.fetch", skip)
    if before:
        for ref in held_refs():
            show("update-ref", "-d", ref)
        for name in ("FETCH_HEAD", "ORIG_HEAD"):
            path = show("rev-parse", "--path-format=absolute", "--git-path", name)
            if os.path.exists(path):
                os.remove(path)
        show("reflog", "expire", "--expire=now", "--expire-unreachable=now", "--all")
        show("gc", "-q", "--prune=now")
        refuse_local_copy()
    print("removed: %s" % before if before else "clean: no held-out text in this clone")


def tree_of(store, d):
    entries = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isdir(p):
            entries.append("040000 tree %s\t%s" % (tree_of(store, p), name))
        else:
            entries.append("100644 blob %s\t%s" % (git(store, "hash-object", "-w", p, text=True).strip(), name))
    return git(store, "mktree", input="\n".join(entries) + "\n", text=True).strip()


def manifest(d):
    rows = []
    for base, _, files in os.walk(d):
        for f in files:
            p = os.path.join(base, f)
            with open(p, "rb") as h:
                rows.append("%s  %s" % (hashlib.sha256(h.read()).hexdigest(), os.path.relpath(p, d)))
    return "\n".join(sorted(rows, key=lambda r: r[66:])) + "\n"


def manifest_matches(d):
    return manifest(d) == read(os.path.join(OUT, "MANIFEST.sha256"))


def register(folder):
    folder = os.path.realpath(folder)
    if folder not in registered():
        with open(REGISTRY, "a", encoding="utf-8") as f:
            f.write(folder + "\n")


def registered():
    return read(REGISTRY).splitlines() if os.path.exists(REGISTRY) else []


def unpacked():
    """Folders on this machine that still hold held-out text."""
    return [d for d in registered() if os.path.exists(d)]


def cmd_remove(a):
    folder = os.path.realpath(a.dir)
    if folder not in registered():
        raise SystemExit("not a folder this tool or run.py filled with held-out text; nothing removed")
    shutil.rmtree(folder, ignore_errors=False)
    print("removed; %d folder(s) with held-out text left" % len(unpacked()))


def cmd_seal(a):
    if not cmd_check(a):
        raise SystemExit(1)
    parent = ["-p", a.parent] if a.parent else []
    message = "Repair a held-out fixture (category in the manifest commit)" if a.parent else "Seal the held-out fixtures"
    with private_store() as store:
        if a.parent:
            git(store, "fetch", "-q", "origin", BRANCH)
        commit = git(store, "commit-tree", tree_of(store, a.dir), *parent, "-m", message, text=True).strip()
        git(store, "push", "origin", "%s:refs/heads/%s" % (commit, BRANCH))
    os.makedirs(OUT, exist_ok=True)
    text = manifest(a.dir)
    with open(os.path.join(OUT, "MANIFEST.sha256"), "w") as f:
        f.write(text)
    # Counts only. The margin depends on nothing but them, so it is fixed before any run.
    soft = [sum(x["tier"] == "soft" and x["tag"] == "neutral" for x in json.loads(read(os.path.join(a.dir, i, "fixture.json")))["assertions"])
            for i in sorted(IDS)]
    with open(os.path.join(OUT, "SOFT_MARGIN.json"), "w") as f:
        f.write(json.dumps({"m": stats.soft_margin(sorted(soft) * 3, stats.SOFT_RATE), "soft_checks_per_fixture": sorted(soft)}) + "\n")
    with open(os.path.join(OUT, "SEALED_COMMIT"), "w") as f:
        f.write(commit + "\n")
    print("sealed %d files at %s" % (text.count("\n"), commit))


def cmd_fetch(a):
    refuse_local_copy()
    if os.path.abspath(a.dir).startswith(REPO + os.sep):
        raise SystemExit("unpack outside the repo")
    commit = read(os.path.join(OUT, "SEALED_COMMIT")).strip()
    with private_store() as store:
        git(store, "fetch", "-q", "origin", BRANCH)
        os.makedirs(a.dir)
        register(a.dir)
        tarfile.open(fileobj=io.BytesIO(git(store, "archive", commit))).extractall(a.dir, filter="data")
    same = manifest_matches(a.dir)
    print("manifest %s: %d files at %s" % ("matches" if same else "DOES NOT MATCH", manifest(a.dir).count("\n"), commit))
    if not same:
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("seal", cmd_seal), ("clean", cmd_clean), ("fetch", cmd_fetch), ("remove", cmd_remove)):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        if name != "clean":
            s.add_argument("dir")
            s.add_argument("--verbose", action="store_true")
            s.add_argument("--parent", help="previous sealed commit, for a repair")
    args = p.parse_args()
    if args.fn(args) is False:
        raise SystemExit(1)

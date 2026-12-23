"""Check and seal the held-out fixtures without showing their text (stdlib only).

  check DIR   every assertion and grader must pass a known-good answer and fail a
              known-bad one. Prints counts only; --verbose is for the author agent.
  seal DIR    check, then commit DIR as the root of branch heldout-sealed with git
              plumbing (never checked out here), push it, and write the manifest.
  fetch DIR   unpack the sealed commit into DIR (outside the repo) and check every
              file against evals/heldout/MANIFEST.sha256.

Each fixture folder also holds refs/:
  good.md      a full assistant reply that passes every assertion
  bad.json     {assertion name: a full reply that fails that assertion}
  outputs.json (task fixtures) [{"id", "good", "bad"}], one per input
  degraded.md  (task fixtures) a clearly worse prompt, for the sanity run
"""
import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assertions  # noqa: E402
import graders  # noqa: E402
import harness  # noqa: E402

REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "heldout")
BRANCH = "heldout-sealed"
IDS = {"H-T1", "H-T2", "H-R1", "H-R2", "H-R3", "H-R4", "H-R5", "H-R6"}
NEEDED = {"id", "kind", "invocation", "input_file", "turn1", "assertions"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def judge(a, original, reply):
    ex = harness.extract(reply, "old")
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
        if a["name"] not in mutants:
            bad.append("%s: no bad reply" % a["name"])
        elif harness.extract(mutants[a["name"]], "old").status != "prompt":
            bad.append("%s: bad reply has no prompt, so it fails for the wrong reason" % a["name"])
        elif judge(a, original, mutants[a["name"]]):
            bad.append("%s: passes its bad reply" % a["name"])
    if fx["kind"] == "task":
        kind, args = graders.load_grader(d)
        rows = [json.loads(l) for l in read(os.path.join(d, fx["inputs_file"])).splitlines() if l.strip()]
        outs = {o["id"]: o for o in json.loads(read(os.path.join(d, "refs", "outputs.json")))}
        read(os.path.join(d, "refs", "degraded.md"))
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


def git(*args, **kw):
    return subprocess.run(["git", "-C", REPO] + list(args), check=True, capture_output=True, **kw).stdout


def tree_of(d):
    entries = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isdir(p):
            entries.append("040000 tree %s\t%s" % (tree_of(p), name))
        else:
            entries.append("100644 blob %s\t%s" % (git("hash-object", "-w", p, text=True).strip(), name))
    return git("mktree", input="\n".join(entries) + "\n", text=True).strip()


def manifest(d):
    rows = []
    for base, _, files in os.walk(d):
        for f in files:
            p = os.path.join(base, f)
            with open(p, "rb") as h:
                rows.append("%s  %s" % (hashlib.sha256(h.read()).hexdigest(), os.path.relpath(p, d)))
    return "\n".join(sorted(rows, key=lambda r: r[66:])) + "\n"


def cmd_seal(a):
    if not cmd_check(a):
        raise SystemExit(1)
    parent = ["-p", a.parent] if a.parent else []
    message = "Repair a held-out fixture (category in the manifest commit)" if a.parent else "Seal the held-out fixtures"
    commit = git("commit-tree", tree_of(a.dir), *parent, "-m", message, text=True).strip()
    git("push", "origin", "%s:refs/heads/%s" % (commit, BRANCH))
    os.makedirs(OUT, exist_ok=True)
    text = manifest(a.dir)
    with open(os.path.join(OUT, "MANIFEST.sha256"), "w") as f:
        f.write(text)
    with open(os.path.join(OUT, "SEALED_COMMIT"), "w") as f:
        f.write(commit + "\n")
    print("sealed %d files at %s" % (text.count("\n"), commit))


def cmd_fetch(a):
    if os.path.abspath(a.dir).startswith(REPO + os.sep):
        raise SystemExit("unpack outside the repo")
    commit = read(os.path.join(OUT, "SEALED_COMMIT")).strip()
    git("fetch", "origin", "%s:refs/remotes/origin/%s" % (BRANCH, BRANCH))
    os.makedirs(a.dir)
    tarfile.open(fileobj=io.BytesIO(git("archive", commit))).extractall(a.dir, filter="data")
    same = manifest(a.dir) == read(os.path.join(OUT, "MANIFEST.sha256"))
    print("manifest %s: %d files at %s" % ("matches" if same else "DOES NOT MATCH", manifest(a.dir).count("\n"), commit))
    if not same:
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("seal", cmd_seal), ("fetch", cmd_fetch)):
        s = sub.add_parser(name)
        s.add_argument("dir")
        s.add_argument("--verbose", action="store_true")
        s.add_argument("--parent", help="previous sealed commit, for a repair")
        s.set_defaults(fn=fn)
    args = p.parse_args()
    if args.fn(args) is False:
        raise SystemExit(1)

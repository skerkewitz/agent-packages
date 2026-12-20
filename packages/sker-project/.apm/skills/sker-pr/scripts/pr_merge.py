#!/usr/bin/env python3
"""Merge a pull request the sker-pr way, or turn on GitHub's auto-merge where that is safe.

    pr_merge.py <number> [-R owner/repo] [--reviewer LOGIN] [--no-auto]
                [--mainline LIST] [--user-approved] [--dry-run]

Run it through the wrapper the instructions name (`gh-as-bot pr_merge.py ...`), so that every
`gh` call in it acts as that account. It is safe to run again and again: at `open`, at `merge`
and in a sweep.

Merge method: a merge commit when base and head are both main-line branches (a release from
develop into main, a back-merge from main into develop), a squash otherwise. Main-line branches
are the repository's default branch, `main` and `develop`; `--mainline "main,develop,release/*"`
replaces the last two (shell patterns allowed).

Auto-merge is turned on only if GitHub itself enforces what sker-pr requires, all confirmed:

- the repository allows auto-merge;
- the rules of the base branch require an approving review,
- and approval of the last push, or dismiss approvals when new commits are pushed;
- if the repository has CI (a workflow on pull_request, or checks on the pull request), they
  require status checks. A repository without CI needs none.

Rulesets are read through the rules API, which any reader can use. Classic branch protection
needs admin rights to read; where it cannot be read, it counts as not confirmed. Anything not
confirmed means no auto-merge (`--no-auto` forces that).

Without auto-merge the script checks sker-pr's own rule and merges only if it holds: an approving
review on the head commit (by `--reviewer` if given; `--user-approved` when the user approved in
the session instead), every check passed, and GitHub reports the pull request mergeable.

Prints one line and exits with
  0  merged, or auto-merge is on;
  3  waiting: the line says for what;
  1  error: the line says what, nothing was changed;
  2  usage.

Python 3.9 or later, standard library only, and the GitHub CLI `gh`.
"""

import argparse
import base64
import fnmatch
import json
import re
import subprocess
import sys
import time
from urllib.parse import quote

PASSING = {"SUCCESS", "NEUTRAL", "SKIPPED"}
PENDING = {"QUEUED", "IN_PROGRESS", "PENDING", "WAITING", "REQUESTED", "EXPECTED"}
MERGEABLE = {"CLEAN", "HAS_HOOKS"}


class Stop(Exception):
    """Ends the run with one line of output and an exit code."""

    def __init__(self, code, line):
        super().__init__(line)
        self.code = code
        self.line = line


# --- GitHub access ---------------------------------------------------------------------------


def gh(*args, allow_fail=False):
    """Run gh and return its standard output; None on failure if allow_fail."""
    p = subprocess.run(["gh", *args], capture_output=True, text=True)
    if p.returncode != 0:
        if allow_fail:
            return None
        last = (p.stderr.strip().splitlines() or ["failed"])[-1]
        raise Stop(1, f"error: gh {' '.join(args[:3])}: {last}")
    return p.stdout


def api(path, allow_fail=False):
    out = gh("api", path, allow_fail=allow_fail)
    return None if out is None else json.loads(out or "null")


def api_items(path, allow_fail=False):
    """All items of a paginated list endpoint, or None on failure if allow_fail."""
    out = gh("api", "--paginate", path, "--jq", ".[]", allow_fail=allow_fail)
    if out is None:
        return None
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def branch_path(name):
    return quote(name, safe="")


# --- decisions (no GitHub access, so they can be tested alone) --------------------------------


def is_mainline(branch, default_branch, patterns):
    return branch == default_branch or any(fnmatch.fnmatchcase(branch, p) for p in patterns)


def merge_method(base, head, default_branch, patterns):
    """'merge' between two main-line branches, 'squash' for everything else."""
    both = is_mainline(base, default_branch, patterns) and is_mainline(head, default_branch, patterns)
    return "merge" if both else "squash"


def protection_facts(rules, classic):
    """What the base branch's rulesets and classic protection enforce, as far as readable."""
    facts = {"review": False, "last_push": False, "checks": False, "merge_queue": False}
    for rule in rules or []:
        kind, params = rule.get("type"), rule.get("parameters") or {}
        if kind == "pull_request":
            if params.get("required_approving_review_count", 0) >= 1:
                facts["review"] = True
            if params.get("require_last_push_approval") or params.get("dismiss_stale_reviews_on_push"):
                facts["last_push"] = True
        elif kind == "required_status_checks" and params.get("required_status_checks"):
            facts["checks"] = True
        elif kind == "merge_queue":
            facts["merge_queue"] = True
    if classic:
        reviews = classic.get("required_pull_request_reviews") or {}
        if reviews.get("required_approving_review_count", 0) >= 1:
            facts["review"] = True
        if reviews.get("require_last_push_approval") or reviews.get("dismiss_stale_reviews"):
            facts["last_push"] = True
        checks = classic.get("required_status_checks") or {}
        if checks.get("contexts") or checks.get("checks"):
            facts["checks"] = True
    return facts


def auto_merge_blockers(allow_auto_merge, facts, has_ci, base):
    """Why auto-merge is not safe; an empty list means it is."""
    why = []
    if allow_auto_merge is None:
        why.append("repository settings not readable")
    elif not allow_auto_merge:
        why.append("auto-merge is off in the repository")
    missing = [name for name, needed in (("required review", not facts["review"]),
                                         ("last-push approval", not facts["last_push"]),
                                         ("required CI checks", has_ci and not facts["checks"])) if needed]
    if missing:
        why.append(f"no confirmed rule on {base} for " + ", ".join(missing))
    return why


def check_state(rollup):
    """'passed', 'pending', 'none' or 'failed: <names>' for a statusCheckRollup."""
    if not rollup:
        return "none"
    latest = {}  # a re-run lists the check again; only its newest run counts
    for c in rollup:
        name = c.get("name") or c.get("context") or "?"
        when = c.get("completedAt") or c.get("startedAt") or c.get("createdAt") or ""
        if name not in latest or when >= latest[name][0]:
            latest[name] = (when, c)
    failed, pending = [], False
    for name, (_, c) in latest.items():
        if c.get("__typename") == "StatusContext" or "state" in c and "conclusion" not in c:
            state = c.get("state", "")
            if state in PENDING:
                pending = True
            elif state not in PASSING:
                failed.append(name)
        else:
            if c.get("status") != "COMPLETED":
                pending = True
            elif c.get("conclusion") not in PASSING:
                failed.append(name)
    if failed:
        return "failed: " + ", ".join(sorted(set(failed)))
    return "pending" if pending else "passed"


def approval(reviews, head_sha, author, reviewer):
    """'ok', 'stale <login>' or 'none' from the review list of the REST API."""
    latest = {}
    for r in reviews:
        login = (r.get("user") or {}).get("login", "")
        if r.get("state") not in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            continue
        if login == author or login.endswith("[bot]"):
            continue
        if reviewer and login != reviewer:
            continue
        latest[login] = r  # the API lists reviews oldest first
    stale = None
    for login, r in latest.items():
        if r["state"] == "APPROVED":
            if r.get("commit_id") == head_sha:
                return "ok"
            stale = login
    return f"stale {stale}" if stale else "none"


def workflow_runs_on_pr(text):
    return re.search(r"\bpull_request(_target)?\b", text) is not None


# --- the run ---------------------------------------------------------------------------------


def has_ci(repo, base, rollup):
    if rollup:
        return True
    files = api(f"repos/{repo}/contents/.github/workflows?ref={branch_path(base)}", allow_fail=True)
    for f in files or []:
        if not f.get("name", "").endswith((".yml", ".yaml")):
            continue
        content = api(f"repos/{repo}/contents/{f['path']}?ref={branch_path(base)}", allow_fail=True)
        if content and workflow_runs_on_pr(base64.b64decode(content.get("content", "")).decode("utf-8", "replace")):
            return True
    return False


def head_survives(repo, head, delete_on_merge):
    """True unless GitHub would delete a main-line head branch after the merge."""
    if not delete_on_merge:
        return True
    branch = api(f"repos/{repo}/branches/{branch_path(head)}", allow_fail=True) or {}
    if branch.get("protected"):
        return True
    rules = api_items(f"repos/{repo}/rules/branches/{branch_path(head)}", allow_fail=True) or []
    return any(r.get("type") == "deletion" for r in rules)


def pr_view(n, repo):
    fields = "number,state,isDraft,baseRefName,headRefName,headRefOid,mergeStateStatus,autoMergeRequest,author,statusCheckRollup"
    pr = json.loads(gh("pr", "view", str(n), "-R", repo, "--json", fields))
    for _ in range(5):  # GitHub says UNKNOWN for a few seconds after a push or a merge
        if pr["mergeStateStatus"] != "UNKNOWN":
            break
        time.sleep(3)
        pr = json.loads(gh("pr", "view", str(n), "-R", repo, "--json", fields))
    return pr


def run(args):
    repo = args.repo or json.loads(gh("repo", "view", "--json", "nameWithOwner"))["nameWithOwner"]
    pr = pr_view(args.number, repo)
    n = pr["number"]

    if pr["state"] == "MERGED":
        raise Stop(0, f"merged already: #{n}")
    if pr["state"] != "OPEN":
        raise Stop(1, f"error: #{n} is {pr['state'].lower()}")
    if pr["isDraft"]:
        raise Stop(3, f"waiting: #{n} is a draft")

    info = api(f"repos/{repo}")
    base, head = pr["baseRefName"], pr["headRefName"]
    patterns = [p.strip() for p in args.mainline.split(",") if p.strip()]
    method = merge_method(base, head, info["default_branch"], patterns)
    # GitHub shows the merge settings only to accounts that can push; a missing one is unknown.
    allowed = info.get("allow_squash_merge" if method == "squash" else "allow_merge_commit")
    if allowed is False:
        raise Stop(1, f"error: #{n} needs a {method} merge, which {repo} does not allow")
    if method == "merge" and not head_survives(repo, head, info.get("delete_branch_on_merge", True)):
        raise Stop(1, f"error: merging #{n} would delete {head} (\"Automatically delete head branches\" "
                      f"is on and {head} has no deletion protection); protect {head} first")

    rules = api_items(f"repos/{repo}/rules/branches/{branch_path(base)}", allow_fail=True)
    classic = api(f"repos/{repo}/branches/{branch_path(base)}/protection", allow_fail=True)
    facts = protection_facts(rules, classic)
    if facts["merge_queue"]:
        raise Stop(1, f"error: {base} uses a merge queue, which pr_merge.py does not handle")

    rollup = pr.get("statusCheckRollup") or []
    ci = has_ci(repo, base, rollup)
    blockers = ["--no-auto"] if args.no_auto else auto_merge_blockers(
        info.get("allow_auto_merge"), facts, ci, base)

    state = pr["mergeStateStatus"]
    if state == "DIRTY":
        raise Stop(3, f"waiting: #{n} ({method}) has conflicts with {base} to be resolved")
    if state == "BEHIND":
        raise Stop(3, f"waiting: #{n} ({method}) needs {base} merged into the branch")

    auto = pr.get("autoMergeRequest")
    if auto:
        if auto.get("mergeMethod", "").lower() != method:
            raise Stop(1, f"error: auto-merge on #{n} is set to {auto.get('mergeMethod')}, sker-pr wants {method}; "
                          f"turn it off (--disable-auto) and run again")
        raise Stop(0, f"auto-merge on: #{n} ({method}), GitHub merges after approval and checks")

    if not blockers:
        if state in MERGEABLE:  # requirements already met: auto-merge cannot be enabled, merge now
            return merge_now(n, repo, method, pr["headRefOid"], args.dry_run)
        if args.dry_run:
            raise Stop(0, f"dry run: would turn on auto-merge for #{n} ({method})")
        gh("pr", "merge", str(n), "-R", repo, f"--{method}", "--auto")
        raise Stop(0, f"auto-merge on: #{n} ({method}), GitHub merges after approval and checks")

    # Manual: sker-pr's own rule.
    why = "; ".join(blockers)
    waiting = []
    if not args.user_approved:
        reviews = api_items(f"repos/{repo}/pulls/{n}/reviews")
        a = approval(reviews, pr["headRefOid"], pr["author"]["login"], args.reviewer)
        who = args.reviewer or "the reviewer"
        if a == "none":
            waiting.append(f"approval by {who}")
        elif a.startswith("stale"):
            waiting.append(f"a new approval by {a.split()[1]} (commits came after the last one), or the user's word")
    checks = check_state(rollup)
    if checks == "pending":
        waiting.append("CI to finish")
    elif checks.startswith("failed"):
        waiting.append(f"a fix: CI {checks}")
    elif checks == "none" and ci:
        waiting.append("CI to report")
    if state not in MERGEABLE and not waiting:
        waiting.append(f"GitHub to report it mergeable (now {state})")
    if waiting:
        raise Stop(3, f"waiting: #{n} ({method}, manual merge: {why}) needs " + ", ".join(waiting))
    return merge_now(n, repo, method, pr["headRefOid"], args.dry_run)


def merge_now(n, repo, method, head_sha, dry_run):
    if dry_run:
        raise Stop(0, f"dry run: would merge #{n} now ({method})")
    gh("pr", "merge", str(n), "-R", repo, f"--{method}", "--match-head-commit", head_sha)
    raise Stop(0, f"merged: #{n} ({method})")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("number", type=int)
    p.add_argument("-R", "--repo", help="owner/repo (default: the current repository)")
    p.add_argument("--reviewer", help="only this account's approval counts")
    p.add_argument("--no-auto", action="store_true", help="never turn on auto-merge")
    p.add_argument("--mainline", default="main,develop", help="main-line branches besides the default branch")
    p.add_argument("--user-approved", action="store_true", help="the user approved in the session")
    p.add_argument("--dry-run", action="store_true", help="say what would happen, change nothing")
    args = p.parse_args(argv)
    try:
        run(args)
    except Stop as s:
        print(s.line)
        return s.code
    return 0


if __name__ == "__main__":
    sys.exit(main())

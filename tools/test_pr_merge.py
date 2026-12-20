#!/usr/bin/env python3
"""Tests for the decisions in sker-pr's pr_merge.py: merge method, auto-merge safety, checks
and approvals. No GitHub access. Usage: python3 tools/test_pr_merge.py"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__
SCRIPT = Path(__file__).resolve().parent.parent / "packages/sker-project/.apm/skills/sker-pr/scripts/pr_merge.py"
spec = importlib.util.spec_from_file_location("pm", SCRIPT); pm = importlib.util.module_from_spec(spec); spec.loader.exec_module(pm)
P = ["main", "develop"]
assert pm.merge_method("develop", "feature-x", "main", P) == "squash"
assert pm.merge_method("main", "feature-x", "main", P) == "squash"
assert pm.merge_method("main", "develop", "main", P) == "merge"
assert pm.merge_method("develop", "main", "main", P) == "merge"
assert pm.merge_method("trunk", "develop", "trunk", P) == "merge"      # default branch counts
assert pm.merge_method("main", "release/1.0", "main", P) == "squash"
assert pm.merge_method("main", "release/1.0", "main", P + ["release/*"]) == "merge"
assert pm.merge_method("feature-a", "feature-b", "main", P) == "squash"
# this repo's real ruleset on main
real = [{"type":"deletion","parameters":None},{"type":"pull_request","parameters":{"required_approving_review_count":1,"dismiss_stale_reviews_on_push":False,"require_last_push_approval":False}}]
f = pm.protection_facts(real, None)
assert f == {"review":True,"last_push":False,"checks":False,"merge_queue":False}, f
assert pm.auto_merge_blockers(True, f, True, "main") == ["no confirmed rule on main for last-push approval, required CI checks"]
good = real + [{"type":"pull_request","parameters":{"require_last_push_approval":True}},{"type":"required_status_checks","parameters":{"required_status_checks":[{"context":"skills"}]}}]
assert pm.auto_merge_blockers(True, pm.protection_facts(good, None), True, "main") == []
nocheck = real + [{"type":"pull_request","parameters":{"dismiss_stale_reviews_on_push":True}}]
assert pm.auto_merge_blockers(True, pm.protection_facts(nocheck, None), False, "main") == []          # no CI: safe
assert pm.auto_merge_blockers(False, pm.protection_facts(good, None), True, "main") == ["auto-merge is off in the repository"]
classic = {"required_pull_request_reviews":{"required_approving_review_count":1,"dismiss_stale_reviews":True},"required_status_checks":{"contexts":["build"]}}
assert pm.auto_merge_blockers(True, pm.protection_facts(None, classic), True, "main") == []
assert pm.auto_merge_blockers(True, pm.protection_facts(None, None), False, "main") == ["no confirmed rule on main for required review, last-push approval"]
# checks
assert pm.check_state([]) == "none"
assert pm.check_state([{"__typename":"CheckRun","name":"skills","status":"COMPLETED","conclusion":"SUCCESS"}]) == "passed"
assert pm.check_state([{"__typename":"CheckRun","name":"skills","status":"IN_PROGRESS","conclusion":""}]) == "pending"
assert pm.check_state([{"__typename":"CheckRun","name":"skills","status":"COMPLETED","conclusion":"FAILURE"}]) == "failed: skills"
assert pm.check_state([{"__typename":"StatusContext","context":"ci/x","state":"PENDING"}]) == "pending"
assert pm.check_state([{"__typename":"StatusContext","context":"ci/x","state":"ERROR"}]) == "failed: ci/x"
rerun = [{"__typename":"CheckRun","name":"skills","status":"COMPLETED","conclusion":"FAILURE","startedAt":"2026-12-20T10:00:00Z","completedAt":"2026-12-20T10:01:00Z"},
         {"__typename":"CheckRun","name":"skills","status":"COMPLETED","conclusion":"SUCCESS","startedAt":"2026-12-20T10:05:00Z","completedAt":"2026-12-20T10:06:00Z"}]
assert pm.check_state(rerun) == "passed"
# approvals
R = lambda login, state, sha: {"user":{"login":login},"state":state,"commit_id":sha}
assert pm.approval([R("stefan","APPROVED","h2")], "h2", "app/bot", None) == "ok"
assert pm.approval([R("stefan","APPROVED","h1")], "h2", "app/bot", None) == "stale stefan"
assert pm.approval([R("stefan","APPROVED","h2"), R("stefan","CHANGES_REQUESTED","h2")], "h2", "app/bot", None) == "none"
assert pm.approval([R("stefan","CHANGES_REQUESTED","h1"), R("stefan","APPROVED","h2")], "h2", "app/bot", None) == "ok"
assert pm.approval([R("stefan","APPROVED","h2"), R("stefan","COMMENTED","h2")], "h2", "app/bot", None) == "ok"
assert pm.approval([R("other","APPROVED","h2")], "h2", "app/bot", "stefan") == "none"
assert pm.approval([R("x-agent[bot]","APPROVED","h2")], "h2", "app/bot", None) == "none"
assert pm.approval([R("stefan","APPROVED","h2"), R("stefan","DISMISSED","h2")], "h2", "app/bot", None) == "none"
assert pm.workflow_runs_on_pr("on:\n  pull_request:\n  push:") and pm.workflow_runs_on_pr("on: [push, pull_request]") and not pm.workflow_runs_on_pr("on: push")
assert pm.auto_merge_blockers(None, pm.protection_facts(good, None), True, "main") == ["repository settings not readable"]
print("all decision tests passed")

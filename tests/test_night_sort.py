"""night_sort.py + night_fix.py: the night shift sorts every open pull request itself (merge / fix / wait / hold),
merges at most one per repo per pass pinned to the commit it checked, tries fixes on our own pull requests only in
a sandbox where the full test suite judges, and pings the owner once a day. No key, no network: GitHub is faked."""
import json
import re
import sys
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

import pytest

BOT = Path(__file__).resolve().parent.parent / "bot"
sys.path.insert(0, str(BOT))
import night_clerk  # noqa: E402
import night_fix as nf  # noqa: E402
import night_shift as ns  # noqa: E402
import night_sort as so  # noqa: E402

NOW = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc).timestamp()
SHA = "a" * 40
REPO = "connabyss/bite"
CFG = {"night_sort_repos": [REPO], "dry_run": False, "sort_every_minutes": 30, "quiet_minutes": 0}


def facts(**over):
    f = {"repo": REPO, "pr": 1, "sha": SHA, "title": "t", "url": "u", "author": "connabyss", "never": False,
         "draft": False, "labels": [], "files": [{"filename": "bite.py", "patch": "+x"}], "mergeable_state": "clean",
         "checks": ("green", []), "coderabbit": True, "threads": [], "suggestions": [], "behind": 0, "ours": True,
         "branch": "b", "base": "main", "testable": True}
    f.update(over)
    return f


# ---------------------------------------------------------------- the buckets

def test_a_green_clean_reviewed_pull_request_of_ours_is_merged():
    assert so.sort(facts(), CFG)["bucket"] == "merge"


@pytest.mark.parametrize("over, why", [
    ({"never": True}, "site repo"),
    ({"draft": True}, "draft"),
    ({"labels": ["hold"]}, "labeled"),
    ({"files": [{"filename": ".github/workflows/x.yml"}]}, ".github/"),
    ({"files": [{"filename": "CLAUDE.md"}]}, "CLAUDE.md"),
    ({"files": [{"filename": ".coderabbit.yaml"}]}, ".coderabbit.yaml"),
    ({"files": [{"filename": "releases/v1.md"}]}, "releases/"),
    ({"files": [{"filename": "pyproject.toml", "patch": '-version = "1.0.13"\n+version = "1.0.14"'}]}, "version"),
    ({"mergeable_state": "dirty"}, "conflict"),
    ({"checks": ("red", ["build docs"])}, "build docs is red"),
    ({"threads": [{"isResolved": False}]}, "open review comment"),
])
def test_what_a_person_must_decide_is_held_with_its_reason(over, why):
    v = so.sort(facts(**over), CFG)
    assert v["bucket"] == "hold" and why in v["why"]


def test_a_dependency_bump_in_pyproject_that_leaves_the_version_alone_is_not_held():
    f = facts(files=[{"filename": "pyproject.toml", "patch": '-  "pytest>=8"\n+  "pytest>=9"'}])
    assert so.sort(f, CFG)["bucket"] == "merge"


@pytest.mark.parametrize("over, kind", [
    ({"suggestions": [{"path": "bite.py", "start": 1, "end": 1, "text": "x\n"}], "threads": [{}]}, "suggest"),
    ({"checks": ("red", ["ruff lint"])}, "lint"),
    ({"checks": ("red", ["tests part 1 (macos-latest, 3.10)"])}, "test"),
    ({"behind": 3}, "update"),
])
def test_what_a_machine_can_fix_on_our_own_goes_to_fix(over, kind):
    v = so.sort(facts(**over), CFG)
    assert (v["bucket"], v["fix"]) == ("fix", kind)


def test_a_red_test_check_is_held_when_this_pc_has_no_test_command():
    v = so.sort(facts(checks=("red", ["tests part 1"]), testable=False), CFG)
    assert v["bucket"] == "hold"


@pytest.mark.parametrize("over", [{"checks": ("waiting", [])}, {"coderabbit": False}, {"mergeable_state": "unstable"}])
def test_running_ci_or_no_coderabbit_review_yet_waits(over):
    assert so.sort(facts(**over), CFG)["bucket"] == "wait"


def test_outside_pull_requests_are_held_for_a_review_even_when_green_unless_turned_on():
    f = facts(author="someone", ours=False)
    v = so.sort(f, CFG)
    assert v["bucket"] == "hold" and v["needs"] == "claude" and "outside" in v["why"]  # Claude reviews those
    assert so.sort(f, {**CFG, "auto_merge_outside": True})["bucket"] == "merge"


def test_outside_pull_requests_are_never_sent_to_a_fix_and_ask_their_author():
    for over in ({"checks": ("red", ["ruff"])}, {"mergeable_state": "dirty"}, {"threads": [{}]}):
        v = so.sort(facts(author="someone", ours=False, **over), CFG)
        assert v["bucket"] == "hold" and v["needs"] == "author"


def test_only_same_repo_branches_by_the_owner_or_our_bots_count_as_ours():
    p = {"user": {"login": "connabyss"}, "head": {"repo": {"full_name": REPO}}}
    assert so.ours(p, REPO, "connabyss")
    assert not so.ours({**p, "head": {"repo": {"full_name": "connabyss2/bite"}}}, REPO, "connabyss")
    assert not so.ours({**p, "user": {"login": "someone"}}, REPO, "connabyss")
    assert so.ours({**p, "user": {"login": "night-clerk-bite[bot]"}}, REPO, "connabyss")


def test_a_check_list_it_could_not_read_to_the_end_is_waiting_never_green():
    ok = {"name": "t", "status": "completed", "conclusion": "success"}
    assert so.check_state([ok], 2) == ("waiting", [])
    assert so.check_state([ok, {**ok, "name": "x", "conclusion": "failure"}], 2) == ("red", ["x"])


# ---------------------------------------------------------------- a whole pass

class GH:
    """Fake GitHub: open pull requests on one repo, every one green and clean unless told otherwise."""

    def __init__(self, prs, threads=None, comments=None, token="tok"):
        self.prs, self.threads, self.comments, self.calls, self.token = prs, threads or {}, comments or {}, [], token
        self.reviewed = None
        self.statuses, self.approval, self.pushed, self.reviews = [], 0, "2026-12-09T00:00:00Z", None

    def get(self, path):
        if "/check-runs" in path:
            return {"total_count": 1, "check_runs": [{"name": "t", "status": "completed", "conclusion": "success"}]}
        if "/compare/" in path:
            return {"behind_by": 0}
        if "/status?" in path:
            return {"state": "success", "statuses": self.statuses, "total_count": len(self.statuses)}
        if "/actions/runs" in path:
            return {"total_count": self.approval}
        if "/commits/" in path:
            return {"commit": {"committer": {"date": self.pushed}}}
        n = int(path.split("/")[-1])
        return self.prs[n]

    def pages(self, path, limit=10):
        if "/pulls?state=open" in path:
            return list(self.prs.values())
        if path.endswith("/reviews"):
            return self.reviews if self.reviews is not None else [
                {"user": {"login": "coderabbitai[bot]"}, "commit_id": self.reviewed or SHA}]
        if path.endswith("/files"):
            return [{"filename": "bite.py", "patch": "+x"}]
        if path.endswith("/comments"):
            return self.comments.get(int(path.split("/")[-2]), [])
        raise AssertionError(path)

    def graphql(self, query, variables):
        return {"repository": {"pullRequest": {"reviewThreads": {"nodes": self.threads.get(variables["pr"], [])}}}}

    def call(self, method, path, data=None):
        self.calls.append((method, path, data))
        return {}


def pr(n, author="connabyss", head_repo=REPO, sha=SHA, **over):
    p = {"number": n, "state": "open", "title": f"pr {n}", "html_url": f"https://github.com/{REPO}/pull/{n}", "draft": False,
         "user": {"login": author}, "head": {"sha": sha, "ref": f"b{n}", "repo": {"full_name": head_repo}},
         "base": {"ref": "main"}, "labels": [], "mergeable_state": "clean"}
    p.update(over)
    return p


def sort_pass(gh, st=None, cfg=None, fixer=None, now=NOW):
    st = {} if st is None else st
    logs = []
    lines = so.run({**CFG, **(cfg or {})}, st, now, logs.append, lambda r: gh, fixer or (lambda f, v: None),
                   lambda: False, ns.NEVER, "connabyss", lambda r: True)
    return st, logs, lines


def test_merges_at_most_one_per_repo_per_pass_pinned_to_the_commit_it_checked():
    gh = GH({1: pr(1), 2: pr(2)})
    st, _, lines = sort_pass(gh)
    puts = [c for c in gh.calls if c[0] == "PUT"]
    assert puts == [("PUT", f"/repos/{REPO}/pulls/1/merge", {"merge_method": "squash", "sha": SHA})]
    assert [b["bucket"] for b in st["sorted"]["board"]] == ["merged", "merge"]
    assert st["events"][0]["kind"] == "merged" and lines


def test_sorts_only_every_sort_every_minutes():
    gh = GH({1: pr(1)})
    st, _, _ = sort_pass(gh)
    sort_pass(gh, st, now=NOW + 60)
    assert len([c for c in gh.calls if c[0] == "PUT"]) == 1


def test_a_dry_run_merges_and_fixes_nothing():
    gh = GH({1: pr(1), 2: pr(2, mergeable_state="clean")}, threads={})
    st, logs, _ = sort_pass(gh, cfg={"dry_run": True})
    assert gh.calls == [] and any("would merge" in x for x in logs)


def test_the_site_is_never_merged_by_the_sort():
    with pytest.raises(PermissionError):
        so.merge(GH({}), {**facts(never=True), "bucket": "merge"}, False, print, lambda: False)


def test_an_outside_pull_request_needing_its_author_gets_one_note_per_commit():
    red = {1: pr(1, author="someone", head_repo="someone/bite", mergeable_state="dirty")}
    gh = GH(red)
    st, _, _ = sort_pass(gh)
    posts = [c for c in gh.calls if c[0] == "POST"]
    assert len(posts) == 1 and "@someone" in posts[0][2]["body"] and "conflict" in posts[0][2]["body"]
    gh.comments = {1: [{"id": 9, "user": {"type": "Bot"}, "body": posts[0][2]["body"]}]}
    st["next_sort"] = 0
    sort_pass(gh, st)
    assert len([c for c in gh.calls if c[0] in ("POST", "PATCH")]) == 1  # same commit, same reason: quiet


def test_a_fix_the_tests_turned_down_is_not_retried_at_the_same_commit():
    gh = GH({1: pr(1)}, threads={1: [{"isResolved": False, "comments": {"nodes": []}}]})
    tries = []

    def fixer(f, v):
        tries.append(v["fix"])
        return {"kind": "fix_failed", "line": "nope"}

    # open thread, no suggestion: held, never sent to a fix
    st, _, _ = sort_pass(gh, fixer=fixer)
    assert tries == [] and st["sorted"]["board"][0]["bucket"] == "hold"
    gh.threads = {}
    gh.get = lambda path, old=gh.get: {"behind_by": 2} if "/compare/" in path else old(path)
    st, _, _ = sort_pass(gh, fixer=fixer)
    st["next_sort"] = 0
    sort_pass(gh, st, fixer=fixer)
    assert tries == ["update"]
    assert st["sorted"]["board"][0]["bucket"] == "hold" and "tests said no" in st["sorted"]["board"][0]["why"]


# ---------------------------------------------------------------- the 10 PM ping

BOARD = [{"repo": REPO, "pr": 382, "title": "fix(ci): mac", "url": "https://github.com/connabyss/bite/pull/382",
          "bucket": "hold", "why": "touches .github/workflows/readme-smoke.yml, which needs CH's OK in his own words",
          "needs": "ch"},
         {"repo": "connabyss/trawl", "pr": 150, "title": "feat", "url": "https://github.com/connabyss/trawl/pull/150",
          "bucket": "wait", "why": "CI still running", "needs": None}]
EVENTS = [{"t": NOW - 100, "kind": "merged", "repo": REPO, "pr": 383, "title": "fix(recent): nested Python",
           "url": "https://github.com/connabyss/bite/pull/383", "note": ""}]


def test_the_ping_mentions_the_owner_leads_with_what_needs_them_and_links_everything():
    body = so.ping_body("connabyss", "Wed Dec 9, 10 PM", BOARD, EVENTS)
    assert body.startswith("@connabyss **Where you're needed**")
    assert body.index("Needs you (1)") < body.index("Merged since last ping")
    assert "[bite #382](https://github.com/connabyss/bite/pull/382)" in body
    assert "[bite #383](https://github.com/connabyss/bite/pull/383)" in body
    assert "Merged 1 · fixed 0 · holding 1" in body and so.PING_MARK in body


def test_the_ping_goes_out_once_a_day_at_ping_hour_from_the_bot():
    gh = GH({})
    cfg = {**CFG, "utc_offset_hours": -5, "ping_hour": 22, "ping_issue": {"repo": REPO, "number": 380}}
    st = {"sorted": {"board": BOARD}, "events": EVENTS}
    nine_pm = datetime(2026, 12, 10, 2, 0, tzinfo=timezone.utc).timestamp()  # 9 PM ET
    assert so.ping(cfg, st, nine_pm, print, lambda r: gh, "connabyss", lambda: False) is None
    ten_pm = nine_pm + 3600
    assert so.ping(cfg, st, ten_pm, print, lambda r: gh, "connabyss", lambda: False)
    assert so.ping(cfg, st, ten_pm + 600, print, lambda r: gh, "connabyss", lambda: False) is None
    assert [c[1] for c in gh.calls] == [f"/repos/{REPO}/issues/380/comments"]


def test_the_10_pm_ping_is_retired_on_the_pc_the_manager_sends_the_one_note(tmp_path):
    # CH 12-11 "ok retire ping": two robots pinging him at 10 PM broke the one-ping rule
    cfg = {**night_clerk.load_config(tmp_path / "none.json"), **CFG, "utc_offset_hours": -5, "ping_hour": 22,
           "ping_issue": {"repo": REPO, "number": 380}}
    (tmp_path / "pc.json").write_text(json.dumps({"night_ping": True}), encoding="utf-8")
    assert night_clerk.load_config(tmp_path / "pc.json")["night_ping"] is False  # an old PC file can't turn it on
    gh = GH({})
    ten_pm = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc).timestamp()
    st = {"sorted": {"board": BOARD}, "events": EVENTS}
    assert so.ping(cfg, st, ten_pm, print, lambda r: gh, "connabyss", lambda: False) is None
    assert gh.calls == []


def test_no_ping_when_there_is_nothing_at_all_to_say():
    gh = GH({})
    cfg = {**CFG, "utc_offset_hours": -5, "ping_issue": {"repo": REPO, "number": 380}}
    assert so.ping(cfg, {}, NOW, print, lambda r: gh, "connabyss", lambda: False) is None and gh.calls == []


# ---------------------------------------------------------------- bot-raised issues

def issue(n, title, login="github-actions[bot]", labels=(), created="2026-12-02T06:20:11Z", **over):
    return {"number": n, "title": title, "user": {"login": login, "type": "Bot"}, "created_at": created,
            "html_url": f"https://github.com/x/issues/{n}", "labels": [{"name": x} for x in labels], **over}


class Issues:
    def __init__(self, by_repo):
        self.by_repo = by_repo

    def pages(self, path, limit=10):
        repo = "/".join(path.split("/")[2:4])
        if repo not in self.by_repo:
            raise OSError("404: not installed")
        return self.by_repo[repo]


def test_bot_issues_are_sorted_robot_claude_or_ch_and_people_and_standing_issues_are_skipped():
    st, cfg = {}, {**CFG, "issue_sort_repos": ["connabyss/connabyss", REPO, "connabyss/connabyss.github.io"],
                   "night_shift_issue": {"repo": REPO, "number": 380}}
    gh = Issues({"connabyss/connabyss": [issue(36, "Findability report")],
                 REPO: [issue(386, "Fix the README smoke robot", labels=["good first issue"]),
                        issue(289, "The Night Ledger", login="night-clerk-bite[bot]"),
                        issue(380, "Night shift", login="night-clerk-bite[bot]"),
                        issue(5, "a person's bug", login="someone", user={"login": "someone", "type": "User"}),
                        issue(6, "pr", pull_request={}),
                        issue(7, "Watchdog: the app token expired")]})
    so.issues(cfg, st, NOW, print, lambda r: gh, public=Issues({}))  # no app, no public read either
    got = {(b["repo"].split("/")[1], b["pr"]): b["bucket"] for b in st["issues"]["board"]}
    assert got == {("connabyss", 36): "claude", ("bite", 386): "robot", ("bite", 7): "ch"}
    assert st["issues"]["unread"] == ["connabyss/connabyss.github.io"]  # named, not skipped quietly
    so.issues(cfg, st, NOW + 60, print, lambda r: Issues({}))  # waits sort_every_minutes: no re-read
    assert st["issues"]["unread"] == ["connabyss/connabyss.github.io"]


def test_a_site_issue_always_needs_ch():
    assert so.sort_issue("connabyss/connabyss.github.io", issue(1, "broken link"), {})[0] == "ch"


def test_the_ping_lists_bot_issues_open_over_6_hours_first_with_links_and_names_unreadable_repos():
    board = [{"repo": "connabyss/connabyss", "pr": 36, "title": "Findability report", "bucket": "claude",
              "why": "needs a Claude session", "url": "https://github.com/connabyss/connabyss/issues/36",
              "opened": NOW - 18 * 3600},
             {"repo": REPO, "pr": 386, "title": "fresh", "bucket": "robot", "why": "x", "url": "u",
              "opened": NOW - 3600}]
    body = so.ping_body("connabyss", "Wed Dec 9, 10 PM", BOARD, EVENTS, board, ["connabyss/connabyss.github.io"], NOW)
    assert "Bot issues open over 6 h (1)" in body and "open 18 h" in body
    assert "[connabyss #36](https://github.com/connabyss/connabyss/issues/36)" in body and "fresh" not in body
    assert "couldn't read connabyss/connabyss.github.io" in body
    assert body.index("Bot issues open") < body.index("Merged since last ping")


def test_an_old_bot_issue_that_needs_ch_sends_the_ping_but_one_for_claude_does_not():
    # 12-11 structure audit: the ping buzzes CH's phone, so only something that needs HIM sends it
    cfg = {**CFG, "utc_offset_hours": -5, "ping_issue": {"repo": REPO, "number": 380}}
    for bucket, sent in (("ch", 1), ("claude", 0), ("robot", 0)):
        gh = GH({})
        old = {"repo": REPO, "pr": 9, "title": "t", "bucket": bucket, "why": "w", "url": "u", "opened": NOW - 86400}
        so.ping(cfg, {"issues": {"board": [old], "unread": []}}, NOW, print, lambda r: gh, "connabyss", lambda: False)
        assert len(gh.calls) == sent, bucket


def test_no_ping_to_say_nothing_needs_ch_even_on_a_busy_night():
    # 12-11, bite 380 comment 7608320410: "@connabyss ... Nothing needs you tonight." buzzed his phone for nothing
    gh = GH({})
    cfg = {**CFG, "utc_offset_hours": -5, "ping_issue": {"repo": REPO, "number": 380}}
    busy = [b for b in BOARD if b.get("needs") != "ch"] + [
        {"repo": REPO, "pr": 7, "title": "x", "url": "u", "bucket": "hold", "why": "w", "needs": "claude"}]
    st = {"sorted": {"board": busy}, "events": EVENTS}
    assert so.ping(cfg, st, NOW, print, lambda r: gh, "connabyss", lambda: False) is None and gh.calls == []
    old = [{"repo": REPO, "pr": 9, "title": "t", "bucket": "ch", "why": "w", "url": "u", "opened": NOW - 86400}]
    body = so.ping({**cfg, "dry_run": False}, {"issues": {"board": old, "unread": []}}, NOW, print,
                   lambda r: gh, "connabyss", lambda: False)  # empty PR board, one old issue for CH: a real ping
    assert body and len(gh.calls) == 1 and "Nothing needs you" not in body


def test_a_quiet_night_keeps_its_merges_for_the_next_real_ping():
    # CodeRabbit on bite 422: a skipped night moved last_ping on, so a 9 PM merge never showed in the next ping
    cfg = {**CFG, "utc_offset_hours": -5, "ping_issue": {"repo": REPO, "number": 380}}
    merged = [{"t": NOW - 3600, "kind": "merged", "repo": REPO, "pr": 77, "title": "quiet night merge", "url": "u", "note": ""}]
    st = {"events": merged, "last_ping": NOW - 2 * 86400}
    assert so.ping(cfg, st, NOW, print, lambda r: GH({}), "connabyss", lambda: False) is None
    st["issues"] = {"board": [{"repo": REPO, "pr": 9, "title": "t", "bucket": "ch", "why": "w", "url": "u",
                               "opened": NOW - 86400}], "unread": []}
    st.pop("last_ping_day")
    body = so.ping(cfg, st, NOW + 86400, print, lambda r: GH({}), "connabyss", lambda: False)
    assert body and "quiet night merge" in body


# ---------------------------------------------------------------- the sandbox

def test_a_fix_may_never_touch_tests_expected_outputs_or_ch_files():
    pr_files = {"bite.py", "tests/test_x.py"}
    assert nf.allowed(["bite.py"], "test", pr_files) is None
    assert nf.allowed(["tests/test_x.py"], "test", pr_files) == "tests/test_x.py"
    assert nf.allowed(["other.py"], "test", pr_files) == "other.py"  # not in the pull request
    assert nf.allowed(["tests/programs/a.out"], "suggest", pr_files) == "tests/programs/a.out"
    assert nf.allowed([".github/workflows/t.yml"], "lint", pr_files) == ".github/workflows/t.yml"
    # 12-14 (Proof Gate): review text applied with no one looking could weaken the very tests that judge it
    assert nf.allowed(["tests/test_x.py"], "suggest", pr_files) == "tests/test_x.py"


class Runner:
    """Fakes git and the test command. suite: exit codes the test command returns, in order."""

    def __init__(self, sha=SHA, suite=(0,), files=None):
        self.sha, self.suite, self.files, self.cmds = sha, list(suite), files or {}, []

    def __call__(self, cmd, cwd, timeout, env=None):
        self.cmds.append(cmd)
        if isinstance(cmd, str) or cmd[0] != "git":
            if cmd == "TESTS":
                return self.suite.pop(0), "FAILED tests/test_x.py::t - assert 1 == 2"
            return 0, ""
        args = [a for a in cmd[1:] if not a.startswith(("http.extraheader", "core.autocrlf", "user."))
                and a != "-c"]
        if args[0] == "clone":
            for name, text in self.files.items():
                (Path(cwd) / name).write_text(text, encoding="utf-8")
            return 0, ""
        if args[0] == "rev-parse":
            return 0, self.sha + "\n" if not any(a == "commit" for c in self.cmds for a in c) else "f" * 40 + "\n"
        if args[0] == "status":
            return 0, "".join(f" M {n}\0" for n in self.files if (Path(cwd) / n).read_text(encoding="utf-8") != self.files[n])
        return 0, ""


def fix_facts(**over):
    return facts(files=[{"filename": "bite.py"}], **over)


FIXCFG = {"night_fix": {REPO: {"test": "TESTS", "lint": ["ruff check --fix ."], "model_fix": True}}}
SUG = [{"path": "bite.py", "start": 1, "end": 1, "text": "y = 2\n"}]


def pushes(runner):
    return [c for c in runner.cmds if isinstance(c, list) and "push" in c]


def test_a_suggestion_that_passes_the_full_suite_is_pushed_and_watched(tmp_path):
    r = Runner(files={"bite.py": "y = 1\n"})
    st = {}
    got = nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                 None, print, lambda: False, st, r)
    assert got["kind"] == "pushed" and len(pushes(r)) == 1
    assert pushes(r)[0][-1] == "HEAD:refs/heads/b" and st["fix_watch"][0]["before"] == SHA
    assert not any("tok" in a for c in r.cmds if isinstance(c, list) for a in c)  # token only as a header


def test_a_fix_that_fails_the_full_suite_is_never_pushed(tmp_path):
    r = Runner(suite=(1,), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                 None, print, lambda: False, {}, r)
    assert got["kind"] == "fix_failed" and "nothing pushed" in got["line"] and pushes(r) == []


def test_a_branch_someone_pushed_to_is_left_alone(tmp_path):
    r = Runner(sha="b" * 40, files={"bite.py": "y = 1\n"})
    with pytest.raises(nf.Moved):
        nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
               None, print, lambda: False, {}, r)
    assert pushes(r) == []


def test_no_test_command_means_no_sandbox_fix_and_outside_code_is_never_run(tmp_path):
    r = Runner()
    assert nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {}, None, print,
                  lambda: False, {}, r) is None
    assert nf.fix(fix_facts(ours=False), {"fix": "lint"}, GH({}), "tok", FIXCFG, None, print, lambda: False, {},
                  r) is None
    assert r.cmds == []


def test_the_model_proposes_and_the_tests_judge(tmp_path):
    def ask(system, user, schema):
        assert "FAILED tests/test_x.py" in user and "bite.py" in user
        return {"why": "off by one", "edits": [{"path": "bite.py", "find": "y = 1", "replace": "y = 2"},
                                               {"path": "tests/test_x.py", "find": "1 == 2", "replace": "2 == 2"}]}
    r = Runner(suite=(1, 0), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(checks=("red", ["tests"])), {"fix": "test"}, GH({}), "tok",
                 {**FIXCFG, "night_fix_dir": tmp_path}, ask, print, lambda: False, {}, r)
    assert got["kind"] == "pushed" and len(pushes(r)) == 1  # the edit to the test was refused, the fix kept


def test_the_model_cannot_get_a_fix_pushed_past_failing_tests(tmp_path):
    r = Runner(suite=(1, 1, 1), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(checks=("red", ["tests"])), {"fix": "test"}, GH({}), "tok",
                 {**FIXCFG, "night_fix_dir": tmp_path},
                 lambda *a: {"why": "w", "edits": [{"path": "bite.py", "find": "y =", "replace": "y  ="}]},
                 print, lambda: False, {}, r)
    assert got["kind"] == "fix_failed" and pushes(r) == []


def test_behind_main_is_brought_up_to_date_pinned_to_the_head():
    gh = GH({})
    got = nf.fix(facts(behind=2), {"fix": "update"}, gh, "tok", {}, None, print, lambda: False, {}, Runner())
    assert got["kind"] == "fixed"
    assert gh.calls == [("PUT", f"/repos/{REPO}/pulls/1/update-branch", {"expected_head_sha": SHA})]


def test_a_pushed_fix_that_turns_ci_red_is_reverted(tmp_path):
    after = "f" * 40
    st = {"fix_watch": [{"repo": REPO, "pr": 1, "branch": "b", "before": SHA, "after": after, "kind": "lint",
                         "why": "w", "title": "t", "url": "u"}]}
    gh = GH({1: pr(1, sha=after)})
    gh.get = lambda path, old=gh.get: ({"total_count": 1, "check_runs": [{"name": "tests", "status": "completed",
                                                                           "conclusion": "failure"}]}
                                       if "/check-runs" in path else old(path))
    r = Runner(sha=after)
    lines = nf.watch(gh, lambda repo: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path}, r)
    assert any("revert" in c for c in r.cmds if isinstance(c, list)) and len(pushes(r)) == 1
    assert f"--force-with-lease=refs/heads/b:{after}" in pushes(r)[0]  # the undo lands only on our own fix
    assert "undone" in lines[0] and st["events"][0]["kind"] == "fix_failed" and st["fix_watch"] == []


def test_graphql_is_read_only():
    with pytest.raises(PermissionError):
        night_clerk.GitHub("t").graphql("mutation { resolveReviewThread(input: {}) { clientMutationId } }", {})


def test_the_night_shift_sorts_and_merges_by_itself_with_no_handoff(tmp_path, monkeypatch):
    monkeypatch.setattr(ns, "HERE", tmp_path)
    gh = GH({1: pr(1)})
    cfg = {**CFG, "jobs": {"night_shift": True, "night_sort": True}}
    lines = ns.run(cfg, {}, NOW, print, lambda r: gh, clock=lambda: NOW)
    assert [c[1] for c in gh.calls if c[0] == "PUT"] == [f"/repos/{REPO}/pulls/1/merge"] and lines
    (tmp_path / ns.OFF).write_text("", encoding="utf-8")  # the off switch stops the sort too
    gh2 = GH({1: pr(1)})
    ns.run(cfg, {}, NOW, print, lambda r: gh2, clock=lambda: NOW)
    assert gh2.calls == []


def test_a_rename_out_of_a_protected_path_is_still_held():
    f = facts(files=[{"filename": "notes.md", "previous_filename": "CLAUDE.md"}])
    assert so.sort(f, CFG)["bucket"] == "hold"


def test_the_night_shift_never_asks_coderabbit_for_a_review_unless_switched_on():
    gh = GH({1: pr(1)})
    gh.reviewed = "c" * 40
    st, _, _ = sort_pass(gh)
    assert not [c for c in gh.calls if c[0] == "POST"]
    assert "newest commit" in st["sorted"]["board"][0]["why"]


def test_a_coderabbit_review_of_an_older_commit_does_not_count_and_it_asks_once_for_the_new_one(monkeypatch):
    monkeypatch.setitem(CFG, "review_asks", True)
    gh = GH({1: pr(1)})
    gh.reviewed = "c" * 40
    st, _, _ = sort_pass(gh)
    assert not [c for c in gh.calls if c[0] == "PUT"]
    asks = [c for c in gh.calls if c[0] == "POST"]
    assert len(asks) == 1 and asks[0][2]["body"].startswith("@coderabbitai review")
    assert "newest commit" in st["sorted"]["board"][0]["why"]
    gh.comments = {1: [{"body": asks[0][2]["body"]}]}
    st["next_sort"] = 0
    sort_pass(gh, st)
    assert len([c for c in gh.calls if c[0] == "POST"]) == 1


def test_a_spent_coderabbit_ask_is_taken_down_and_a_waiting_one_stays():
    bot = {"login": "night-clerk-bite[bot]"}
    head = {"id": 11, "user": bot, "body": f"@coderabbitai review\n\n<!-- night-shift:review {SHA} -->"}
    old = {"id": 12, "user": bot, "body": "@coderabbitai review\n\n<!-- night-shift:review " + "c" * 40 + " -->"}
    pasted = {"id": 13, "user": {"login": "someone"}, "body": "<!-- night-shift:review " + "c" * 40 + " -->"}
    gh = GH({1: pr(1)}, comments={1: [head, old, pasted]})
    sort_pass(gh)  # CodeRabbit reviewed the head: both of our asks are spent, a stranger's comment is never touched
    deleted = sorted(c[1] for c in gh.calls if c[0] == "DELETE")
    assert deleted == [f"/repos/{REPO}/issues/comments/11", f"/repos/{REPO}/issues/comments/12"]
    gh = GH({1: pr(1)}, comments={1: [head, old]})
    gh.reviewed = "c" * 40  # the head isn't reviewed yet: its ask stays, the older one goes
    st, _, _ = sort_pass(gh)
    assert [c[1] for c in gh.calls if c[0] == "DELETE"] == [f"/repos/{REPO}/issues/comments/12"]


def test_a_fixer_that_does_nothing_does_not_block_the_next_fix_in_the_repo():
    gh = GH({1: pr(1), 2: pr(2)})
    gh.get = lambda path, old=gh.get: {"behind_by": 1} if "/compare/" in path else old(path)
    seen = []

    def fixer(f, v):
        seen.append(f["pr"])
        return None if f["pr"] == 1 else {"kind": "fixed", "line": "ok"}
    sort_pass(gh, fixer=fixer)
    assert seen == [1, 2]


def test_a_dry_run_leaves_pending_fix_watches_alone():
    st = {"fix_watch": [{"repo": REPO, "pr": 1}]}
    assert nf.watch(None, None, st, NOW, print, lambda: False, {"dry_run": True}) == []
    assert st["fix_watch"] == [{"repo": REPO, "pr": 1}]


def test_a_failed_undo_keeps_the_watch_and_the_off_switch_stops_the_undo_push(tmp_path):
    after = "f" * 40
    rec = {"repo": REPO, "pr": 1, "branch": "b", "before": SHA, "after": after, "kind": "lint", "why": "w",
           "title": "t", "url": "u"}
    gh = GH({1: pr(1, sha=after)})
    gh.get = lambda path, old=gh.get: ({"total_count": 1, "check_runs": [{"name": "tests", "status": "completed",
                                                                           "conclusion": "failure"}]}
                                       if "/check-runs" in path else old(path))

    class Refused(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "push" in cmd:
                self.cmds.append(cmd)
                return 1, "rejected"
            return super().__call__(cmd, cwd, timeout, env)
    st = {"fix_watch": [dict(rec)]}
    nf.watch(gh, lambda r: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path},
             Refused(sha=after))
    assert len(st["fix_watch"]) == 1 and st["fix_watch"][0]["undo_tries"] == 1  # kept, retried next pass
    flips = iter([False, True])  # off switch goes on during the clone
    r = Runner(sha=after)
    st = {"fix_watch": [dict(rec)]}
    nf.watch(gh, lambda r: "tok", st, NOW, print, lambda: next(flips), {"dry_run": False, "night_fix_dir": tmp_path}, r)
    assert pushes(r) == [] and len(st["fix_watch"]) == 1


def test_a_failed_clone_leaves_no_sandbox_behind(tmp_path):
    with pytest.raises(nf.Moved):
        with nf.Sandbox(REPO, "b", SHA, "tok", tmp_path, Runner(sha="b" * 40)):
            pass
    assert list(tmp_path.iterdir()) == []


def test_a_test_fix_may_not_touch_what_steers_the_test_run():
    assert nf.allowed(["conftest.py"], "test", {"conftest.py"}) == "conftest.py"
    assert nf.allowed(["pyproject.toml"], "test", {"pyproject.toml"}) == "pyproject.toml"


def test_a_command_that_runs_too_long_is_stopped_with_its_children(tmp_path):
    started, late = tmp_path / "started.txt", tmp_path / "late.txt"
    child = tmp_path / "child.py"
    child.write_text(f"import os, time\nopen({str(started)!r}, 'w').write(str(os.getpid()))\ntime.sleep(4)\n"
                     f"open({str(late)!r}, 'w').write('x')\n", encoding="utf-8")
    parent = tmp_path / "parent.py"
    parent.write_text(f"import os, subprocess, sys, time\nsubprocess.Popen([sys.executable, {str(child)!r}])\n"
                      f"while not os.path.exists({str(started)!r}): time.sleep(0.02)\ntime.sleep(10)\n",
                      encoding="utf-8")
    code, _ = nf.run([sys.executable, str(parent)], tmp_path, 2)
    assert started.exists(), "the child never started, so this proves nothing"
    time.sleep(3)
    assert code == 124 and not late.exists()  # the child was stopped with its parent, before it could write


def test_a_test_run_never_sees_credential_variables(tmp_path, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "t1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "t2")
    monkeypatch.setenv("NIGHT_TEST_PLAIN", "ok")
    seen = {}

    def runner(cmd, cwd, timeout, env=None):
        seen.update(env or {})
        return 0, ""
    box = nf.Sandbox.__new__(nf.Sandbox)
    box.dir, box.runner = tmp_path, runner
    nf.suite(box, {"test": "TESTS"})
    assert "GH_TOKEN" not in seen and "ANTHROPIC_API_KEY" not in seen
    assert seen["NIGHT_TEST_PLAIN"] == "ok" and seen["PYTHONPATH"] == str(tmp_path)


def test_a_suite_that_rewrites_an_expected_output_gets_nothing_pushed(tmp_path):
    class Regenerates(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if cmd == "TESTS":
                (Path(cwd) / "tests").mkdir(exist_ok=True)
                (Path(cwd) / "tests" / "a.out").write_text("new", encoding="utf-8")
                self.files.setdefault("tests/a.out", "old")
            return super().__call__(cmd, cwd, timeout, env)
    r = Regenerates(files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                 None, print, lambda: False, {}, r)
    assert got["kind"] == "fix_failed" and "a.out" in got["line"] and pushes(r) == []


def test_the_watch_is_written_before_the_push_and_kept_if_the_push_blows_up(tmp_path):
    st = {}

    class Push(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "push" in cmd:
                assert st["fix_watch"] and st["fix_watch"][0]["before"] == SHA  # already saved
                assert f"--force-with-lease=refs/heads/b:{SHA}" in cmd  # lands only on the exact head
                raise OSError("network gone")
            return super().__call__(cmd, cwd, timeout, env)
    with pytest.raises(OSError):
        nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
               None, print, lambda: False, st, Push(files={"bite.py": "y = 1\n"}))
    assert len(st["fix_watch"]) == 1  # the next pass reconciles it


def test_never_writes_to_main_even_as_a_pull_requests_head(tmp_path):
    r = Runner()
    for branch in ("main", "master"):
        assert nf.fix(facts(branch=branch, behind=1), {"fix": "update"}, GH({}), "tok", FIXCFG, None, print,
                      lambda: False, {}, r) is None
    with pytest.raises(PermissionError):
        nf.push_args("main", SHA)
    assert r.cmds == []


def test_the_off_switch_flipped_during_the_comment_read_stops_the_outside_note():
    switch = {"off": False}

    class Flipping(GH):
        def pages(self, path, limit=10):
            switch["off"] = True  # the switch goes on while the comments are being read
            return super().pages(path, limit)
    gh = Flipping({})
    f = {**facts(author="someone", ours=False), "sha": SHA}
    v = {"why": "merge conflict with main"}
    assert so.outside_note(gh, f, v, False, print, lambda: switch["off"]) is False and gh.calls == []
    assert so.outside_note(GH({}), f, v, False, print, lambda: False) is True  # control: switch stays off


def test_a_graphql_401_marks_the_client_rejected(monkeypatch):
    import io
    import urllib.error

    def refuse(req, timeout=60):
        raise urllib.error.HTTPError(req.full_url, 401, "Bad credentials", {}, io.BytesIO(b""))
    monkeypatch.setattr(night_clerk.urllib.request, "urlopen", refuse)
    gh = night_clerk.GitHub("t")
    with pytest.raises(urllib.error.HTTPError):
        gh.graphql(so.THREADS, {"owner": "a", "name": "b", "pr": 1})
    assert gh.rejected


def test_a_failed_push_keeps_the_watch_and_the_off_switch_right_before_the_push_stops_it(tmp_path):
    class Refused(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "push" in cmd:
                self.cmds.append(cmd)
                return 1, "error: secret-looking output ghp_x"
            return super().__call__(cmd, cwd, timeout, env)
    st = {}
    got = nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                 None, print, lambda: False, st, Refused(files={"bite.py": "y = 1\n"}))
    assert got["kind"] == "fix_failed" and len(st["fix_watch"]) == 1  # the push may have landed: watch decides
    assert "ghp_x" not in got["line"]  # git's output stays in the PC's log, never in a GitHub post
    calls = {"n": 0}

    def flips():  # off only at the third look (after the commit): the last check before the push must catch it
        calls["n"] += 1
        return calls["n"] > 2
    r, st2 = Runner(files={"bite.py": "y = 1\n"}), {}
    assert nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                  None, print, flips, st2, r) is None
    assert pushes(r) == [] and not st2.get("fix_watch")


def test_failed_suite_output_stays_off_github(tmp_path):
    r = Runner(suite=(1,), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                 None, print, lambda: False, {}, r)
    assert "assert 1 == 2" not in got["line"] and "PC's log" in got["line"]


def test_a_fresh_bot_issue_alone_sends_no_ping():
    gh = GH({})
    cfg = {**CFG, "utc_offset_hours": -5, "ping_issue": {"repo": REPO, "number": 380}}
    fresh = {"repo": REPO, "pr": 9, "title": "t", "bucket": "claude", "why": "w", "url": "u", "opened": NOW - 3600}
    st = {"issues": {"board": [fresh], "unread": []}}
    assert so.ping(cfg, st, NOW, print, lambda r: gh, "connabyss", lambda: False) is None and gh.calls == []


def test_a_cut_short_issue_list_is_named_in_the_ping_not_hidden():
    st = {}
    so.issues({**CFG, "issue_sort_repos": [REPO]}, st, NOW, print,
              lambda r: Issues({REPO: [issue(n, "x", login="someone", user={"login": "p", "type": "User"})
                                       for n in range(so.ISSUE_PAGES * 100)]}))
    assert st["issues"]["unread"] == [f"{REPO} (past the first {so.ISSUE_PAGES * 100})"]


def test_no_new_fix_on_a_pull_request_whose_last_fix_is_still_watched():
    gh = GH({1: pr(1)})
    gh.get = lambda path, old=gh.get: {"behind_by": 2} if "/compare/" in path else old(path)
    tries = []

    def fixer(f, v):
        tries.append(v["fix"])
        return {"kind": "pushed", "line": "x"}
    st, _, _ = sort_pass(gh, {"fix_watch": [{"repo": REPO, "pr": 1}]}, fixer=fixer)
    assert tries == [] and st["sorted"]["board"][0]["bucket"] == "wait"
    sort_pass(gh, fixer=fixer)  # control: no watch, the fix goes ahead
    assert tries == ["update"]


def test_model_test_fixes_stay_off_unless_the_repo_turns_them_on(tmp_path):
    r = Runner(suite=(1, 0), files={"bite.py": "y = 1\n"})
    cfg = {"night_fix": {REPO: {"test": "TESTS"}}, "night_fix_dir": tmp_path}
    asked = []
    assert nf.fix(fix_facts(checks=("red", ["tests"])), {"fix": "test"}, GH({}), "tok", cfg,
                  lambda *a: asked.append(a), print, lambda: False, {}, r) is None
    assert r.cmds == [] and asked == []  # nothing cloned, nothing run, no model asked
    assert nf.allowed([".pytest.ini"], "test", {".pytest.ini"})  # the hidden pytest config is the judge's too


def test_issue_sort_asks_for_all_ten_pages():
    asked = []

    class Counting(Issues):
        def pages(self, path, limit=10):
            asked.append(limit)
            return super().pages(path, limit)
    so.issues({**CFG, "issue_sort_repos": [REPO]}, {}, NOW, print, lambda r: Counting({REPO: []}))
    assert asked == [10]


def test_git_commit_output_stays_in_the_pc_log(tmp_path):
    class NoCommit(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "commit" in cmd:
                self.cmds.append(cmd)
                return 1, "MARKER-commit-output"
            return super().__call__(cmd, cwd, timeout, env)
    logs = []
    got = nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path},
                 None, logs.append, lambda: False, {}, NoCommit(files={"bite.py": "y = 1\n"}))
    assert got["kind"] == "fix_failed" and "MARKER" not in got["line"] and any("MARKER" in x for x in logs)


def test_the_last_failed_undo_keeps_git_output_off_github(tmp_path):
    after = "f" * 40
    rec = {"repo": REPO, "pr": 1, "branch": "b", "before": SHA, "after": after, "kind": "lint", "why": "w",
           "title": "t", "url": "u", "undo_tries": nf.UNDO_TRIES - 1}
    gh = GH({1: pr(1, sha=after)})
    gh.get = lambda path, old=gh.get: ({"total_count": 1, "check_runs": [{"name": "tests", "status": "completed",
                                                                           "conclusion": "failure"}]}
                                       if "/check-runs" in path else old(path))

    class Refused(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "push" in cmd:
                self.cmds.append(cmd)
                return 1, "MARKER-push-output"
            return super().__call__(cmd, cwd, timeout, env)
    st = {"fix_watch": [rec]}
    lines = nf.watch(gh, lambda r: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path},
                     Refused(sha=after))
    assert st["fix_watch"] == [] and "revert it" in lines[0]
    assert "MARKER" not in str(lines) and "MARKER" not in str(st.get("events"))


def test_a_failed_or_cut_short_change_list_pushes_nothing(tmp_path):
    for status in ((1, ""), (0, " M a.py\0" * 1000)):
        class Status(Runner):
            def __call__(self, cmd, cwd, timeout, env=None, status=status):
                if isinstance(cmd, list) and "status" in cmd:
                    self.cmds.append(cmd)
                    return status
                return super().__call__(cmd, cwd, timeout, env)
        r = Status(files={"bite.py": "y = 1\n"})
        with pytest.raises(OSError):
            nf.fix(fix_facts(suggestions=SUG), {"fix": "suggest"}, GH({}), "tok",
                   {**FIXCFG, "night_fix_dir": tmp_path}, None, print, lambda: False, {}, r)
        assert pushes(r) == []


def test_the_models_own_words_never_reach_the_commit_message(tmp_path):
    r = Runner(suite=(1, 0), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(checks=("red", ["tests"])), {"fix": "test"}, GH({}), "tok",
                 {**FIXCFG, "night_fix_dir": tmp_path},
                 lambda *a: {"why": "MARKER-model", "edits": [{"path": "bite.py", "find": "y = 1", "replace": "y = 2"}]},
                 print, lambda: False, {}, r)
    assert got["kind"] == "pushed" and "MARKER" not in got["line"] and "MARKER" not in str(r.cmds)


def test_a_pull_request_retargeted_after_the_sort_is_not_merged():
    gh = GH({1: pr(1, base={"ref": "release"})})
    f = {**facts(), "bucket": "merge"}
    assert so.merge(gh, f, False, print, lambda: False) is False and gh.calls == []
    assert so.merge(GH({1: pr(1)}), f, False, print, lambda: False) is True  # control: same base and head


def test_the_off_switch_flipped_during_the_merge_reread_stops_the_merge():
    switch = {"off": False}

    class Flipping(GH):
        def get(self, path):
            switch["off"] = True
            return super().get(path)
    gh = Flipping({1: pr(1)})
    assert so.merge(gh, {**facts(), "bucket": "merge"}, False, print, lambda: switch["off"]) is False
    assert gh.calls == []


def test_a_non_ascii_or_renamed_file_is_staged_by_its_real_name(tmp_path):
    class Status(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "status" in cmd:
                return 0, " M caf\u00e9.py\0R  new.py\0old.py\0"
            return super().__call__(cmd, cwd, timeout, env)
    box = nf.Sandbox.__new__(nf.Sandbox)
    box.runner, box.token, box.dir = Status(), "tok", tmp_path
    assert box.changed() == ["caf\u00e9.py", "new.py", "old.py"]
    assert box.changed(staging=True) == ["caf\u00e9.py", "new.py"]  # old.py already left the index


def test_the_watch_reads_every_page_of_check_runs(tmp_path):
    after = "f" * 40
    st = {"fix_watch": [{"repo": REPO, "pr": 1, "branch": "b", "before": SHA, "after": after, "kind": "lint",
                         "why": "w", "title": "t", "url": "u"}]}
    gh = GH({1: pr(1, sha=after)})
    ok = {"name": "x", "status": "completed", "conclusion": "success"}
    bad = {"name": "tests", "status": "completed", "conclusion": "failure"}

    def get(path, old=gh.get):
        if "/check-runs" in path:
            return {"total_count": 101, "check_runs": [ok] * 100 if path.endswith("&page=1") else [bad]}
        return old(path)
    gh.get = get
    r = Runner(sha=after)
    lines = nf.watch(gh, lambda repo: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path}, r)
    assert len(pushes(r)) == 1 and "undone" in lines[0]  # the red run on page 2 counts


def test_profile_and_site_prs_are_listed_in_the_ping_read_publicly_when_the_app_is_missing():
    st = {}
    site = "connabyss/connabyss.github.io"
    cfg = {**CFG, "issue_sort_repos": [REPO], "pr_watch_repos": ["connabyss/connabyss", site]}
    app = Issues({REPO: [issue(5, "a bite pr", pull_request={})],
                  "connabyss/connabyss": [issue(80, "sun v4", login="connabyss", pull_request={},
                                                user={"login": "connabyss", "type": "User"})]})
    public = Issues({site: [issue(31, "seat links", pull_request={}, created="2026-12-09T03:00:00Z", draft=True)]})
    so.issues(cfg, st, NOW, print, lambda r: app, public=public)
    got = st["issues"]
    assert [(p["repo"], p["pr"]) for p in got["prs"]] == [("connabyss/connabyss", 80), (site, 31)]  # not bite's PR
    assert got["public"] == [site] and got["unread"] == [] and got["board"] == []
    body = so.ping_body("connabyss", "Wed Dec 9, 10 PM", [], [], [], [], NOW, 6, got["prs"], got["public"])
    assert "Open on profile and site (2)" in body and "[connabyss.github.io #31]" in body and "(draft)" in body
    assert "public API" in body and site in body


def test_open_profile_prs_alone_no_longer_send_the_ping():
    # CH gave Claude merge rights on every repo (12-10), so an open profile PR isn't his job: no buzz for it
    gh = GH({})
    cfg = {**CFG, "utc_offset_hours": -5, "ping_issue": {"repo": REPO, "number": 380}}
    p = {"repo": "connabyss/connabyss", "pr": 80, "title": "t", "url": "u", "opened": NOW - 60, "draft": False}
    assert so.ping(cfg, {"issues": {"board": [], "prs": [p], "unread": [], "public": []}}, NOW, print,
                   lambda r: gh, "connabyss", lambda: False) is None and gh.calls == []


def test_the_outside_note_says_what_is_wrong_without_the_boards_label():
    # 12-11, bite PR 414: "Quick heads-up ...: outside contributor: test (ubuntu-latest, 3.10) is red"
    assert so.plain_why("outside contributor: test (ubuntu-latest, 3.10) is red") == "test (ubuntu-latest, 3.10) is red"
    assert so.plain_why("outside contributor, 3 commit(s) behind main") == "3 commit(s) behind main"
    assert so.plain_why("CI still running") == "CI still running"


class OpenPRs:
    """Fake public API: every pull request is still open (a nudge reads it fresh first)."""

    def __init__(self, closed=()):
        self.closed, self.reads = set(closed), []

    def get(self, path):
        self.reads.append(path)
        n = int(path.split("/")[-1])
        return {"number": n, "state": "closed" if n in self.closed else "open",
                "merged_at": "2026-12-11T17:13:00Z" if n in self.closed else None}

    def pages(self, path, limit=10):
        return [{"filename": "README.md"}]


def test_the_fast_lane_nudges_once_on_a_pr_only_ch_can_move_after_an_hour():
    gh = GH({n: pr(n, author="someone") for n in (382, 383, 384)})
    held = {"repo": REPO, "pr": 382, "title": "ci", "url": "u", "bucket": "hold", "needs": "ch",
            "why": "touches .github/", "opened": NOW - 2 * 3600, "author": "someone"}
    fresh = {**held, "pr": 383, "opened": NOW - 600}
    wait = {**held, "pr": 384, "bucket": "wait", "needs": None}
    site = {"repo": "connabyss/connabyss.github.io", "pr": 31, "title": "seat links", "url": "s",
            "opened": NOW - 3 * 3600, "draft": False, "author": "someone"}
    st = {"sorted": {"board": [held, fresh, wait]}, "issues": {"prs": [site]}}
    cfg = {**CFG, "ping_issue": {"repo": REPO, "number": 380}}

    def gh_for(repo):
        if repo == "connabyss/connabyss.github.io":
            raise OSError("404: app not installed")
        return gh
    assert so.nudge(cfg, st, NOW, print, gh_for, "connabyss", lambda: False, OpenPRs()) == [
        f"{REPO}#382", "connabyss/connabyss.github.io#31"]
    paths = [c[1] for c in gh.calls]
    assert paths == [f"/repos/{REPO}/issues/382/comments", f"/repos/{REPO}/issues/380/comments"]  # site -> ping issue
    # never an @: CH's Mentioned list is only for true asks, and the daily note already lists these (12-13)
    assert not any("@connabyss" in c[2]["body"] for c in gh.calls) and "[connabyss.github.io #31](s)" in gh.calls[1][2]["body"]
    assert so.nudge(cfg, st, NOW + 7200, print, gh_for, "connabyss", lambda: False, OpenPRs()) == [
        f"{REPO}#383"]  # never again


def test_the_fast_lane_respects_the_off_switch_and_dry_run():
    held = {"repo": REPO, "pr": 1, "title": "t", "url": "u", "bucket": "hold", "needs": "ch", "why": "w",
            "opened": NOW - 7200, "author": "someone"}
    gh = GH({1: pr(1, author="someone")})
    st = {"sorted": {"board": [held]}}
    assert so.nudge(CFG, st, NOW, print, lambda r: gh, "connabyss", lambda: True) == [] and gh.calls == []
    assert so.nudge({**CFG, "dry_run": True}, st, NOW, print, lambda r: gh, "connabyss") == [f"{REPO}#1"]
    assert gh.calls == []


def test_staging_is_literal_and_a_failed_stage_stops_before_commit_and_push(tmp_path):
    class Stage(Runner):
        code = 0

        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "add" in cmd:
                self.cmds.append(cmd)
                return self.code, "fatal: MARKER"
            return super().__call__(cmd, cwd, timeout, env)
    r = Stage(files={"a[1].py": "y = 1\n"})
    sug = [{"path": "a[1].py", "start": 1, "end": 1, "text": "y = 2\n"}]
    f = facts(files=[{"filename": "a[1].py"}], suggestions=sug)
    got = nf.fix(f, {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path}, None, print,
                 lambda: False, {}, r)
    add = next(c for c in r.cmds if isinstance(c, list) and "add" in c)
    assert got["kind"] == "pushed" and add.index("--literal-pathspecs") < add.index("add") and add[-1] == "a[1].py"
    r = Stage(files={"a[1].py": "y = 1\n"})
    r.code = 128
    got = nf.fix(f, {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path}, None, print,
                 lambda: False, {}, r)
    assert got["kind"] == "fix_failed" and "MARKER" not in got["line"]
    assert pushes(r) == [] and not any("commit" in c for c in r.cmds if isinstance(c, list))


def test_the_fast_lane_fallback_respects_the_off_switch_and_records_last_beyond_500():
    switch = {"off": False}

    def gh_for(repo):
        class Fails(GH):
            def call(self, method, path, data=None):
                switch["off"] = True
                raise OSError("404")
        return Fails({})
    held = {"repo": REPO, "pr": 1, "title": "t", "url": "u", "bucket": "hold", "needs": "ch", "why": "w",
            "opened": NOW - 7200, "author": "someone"}
    cfg = {**CFG, "ping_issue": {"repo": REPO, "number": 380}}
    assert so.nudge(cfg, {"sorted": {"board": [held]}}, NOW, print, gh_for, "connabyss",
                    lambda: switch["off"], OpenPRs()) == []
    many = [{**held, "pr": n} for n in range(600)]
    st = {"sorted": {"board": many}}
    gh = GH({n: pr(n, author="someone") for n in range(600)})
    assert len(so.nudge(cfg, st, NOW, print, lambda r: gh, "connabyss", lambda: False)) == 600
    assert so.nudge(cfg, st, NOW + 3600, print, lambda r: gh, "connabyss", lambda: False) == []  # none repeated
    assert len(gh.calls) == 600


def test_the_sort_and_the_handoff_suggestions_never_write_over_each_others_watch():
    gh = GH({1: pr(1)})
    gh.get = lambda path, old=gh.get: {"behind_by": 2} if "/compare/" in path else old(path)
    tries = []
    st, _, _ = sort_pass(gh, {"suggest_watch": [{"repo": REPO, "pr": 1}]},
                         fixer=lambda f, v: tries.append(v) or {"kind": "pushed", "line": "x"})
    assert tries == [] and st["sorted"]["board"][0]["bucket"] == "wait"
    import night_suggest
    started = []
    orig = night_suggest.start
    night_suggest.start = lambda *a: started.append(a)
    try:
        night_suggest.run(lambda r: gh, [{"repo": REPO, "pr": 1, "sha": SHA}], {"fix_watch": [{"repo": REPO, "pr": 1}]},
                          "connabyss", set(), False, print, lambda: False)
    finally:
        night_suggest.start = orig
    assert started == []


def test_a_fix_that_renames_a_file_stages_only_the_new_name(tmp_path):
    class Renamed(Runner):
        def __call__(self, cmd, cwd, timeout, env=None):
            if isinstance(cmd, list) and "status" in cmd:
                self.cmds.append(cmd)
                return 0, "R  new.py\0bite.py\0"
            return super().__call__(cmd, cwd, timeout, env)
    r = Renamed(files={"bite.py": "y = 1\n"})
    f = facts(files=[{"filename": "bite.py"}, {"filename": "new.py"}], suggestions=SUG)
    got = nf.fix(f, {"fix": "suggest"}, GH({}), "tok", {**FIXCFG, "night_fix_dir": tmp_path}, None, print,
                 lambda: False, {}, r)
    add = next(c for c in r.cmds if isinstance(c, list) and "add" in c)
    assert got["kind"] == "pushed" and add[add.index("--") + 1:] == ["new.py"]  # bite.py already left the index


# ---------------------------------------------------------------- the real upgrade (12-10)

# one finding from CodeRabbit's real review of bite PR 395 (its newer layout: findings in the review body, no thread)
CR_BODY = """<!-- coderabbit-ai-generated:v1 -->

<!-- actionable-findings-layout:v1 -->

## Actionable comments

<details>
<summary><sub></sub> 1</summary>
<br>

<dl><dd>
<ol>
<li><div><strong>Check the reminder author&apos;s identity.</strong></div>
<div><code>bot/explain_back.py</code>, lines <code>238</code> · <strong>🎯 Functional Correctness</strong></div>
<div>If the card has no explain-back section but a separate legacy explain-back comment exists, ...</div>

<!-- ai-agent-prompt:start -->

<details>
<summary> Prompt to fix issue</summary>
<dl>
<dd>

```
Review comment at @bot/explain_back.py at line 238:
Update the cleanup guard to check for MARK in bot-owned legacy comments as well.
```

</dd>
</dl>
</details>

<!-- ai-agent-prompt:end -->

<!-- cr-comment:v1:ede2d1badc3295d2e5fdf98d --></li>
</ol>
</dd></dl>
</details>
"""
CR_REVIEW = {"id": 7, "user": {"login": "coderabbitai[bot]"}, "commit_id": SHA, "state": "COMMENTED",
             "submitted_at": "2026-12-10T23:13:49Z", "body": CR_BODY}
ANSWERERS = {"connabyss", "night-clerk-bite[bot]"}


def test_coderabbit_findings_in_the_review_body_are_read_with_title_file_and_prompt():
    notes = so.coderabbit_notes([CR_REVIEW], [], ANSWERERS)
    assert notes == [{"id": "ede2d1badc3295d2e5fdf98d", "title": "Check the reminder author's identity.",
                      "file": "bot/explain_back.py", "prompt": notes[0]["prompt"]}]
    assert "check for MARK" in notes[0]["prompt"]


def test_an_owner_reply_after_the_review_answers_its_notes_but_an_earlier_one_or_a_night_shift_note_does_not():
    later = {"user": {"login": "connabyss"}, "created_at": "2026-12-10T23:20:00Z", "body": "Fixed 1, skipped 2: ..."}
    earlier = {**later, "created_at": "2026-12-10T23:00:00Z"}
    ours = {"user": {"login": "night-clerk-bite[bot]"}, "created_at": "2026-12-10T23:30:00Z",
            "body": "@coderabbitai review\n\n<!-- night-shift:review x -->"}
    stranger = {**later, "user": {"login": "someone"}}
    assert so.coderabbit_notes([CR_REVIEW], [later], ANSWERERS) == []
    assert len(so.coderabbit_notes([CR_REVIEW], [earlier, ours, stranger], ANSWERERS)) == 1


def test_the_old_layouts_nitpick_sections_count_too():
    old = {**CR_REVIEW, "body": "<summary>🧹 Nitpick comments (2)</summary> ..."}
    assert len(so.coderabbit_notes([old], [], ANSWERERS)) == 2


def test_unanswered_coderabbit_notes_hold_a_green_pull_request_that_has_no_open_thread():
    note = [{"id": "x", "title": "t", "file": "bite.py", "prompt": "p"}]
    v = so.sort(facts(notes=note, testable=False), CFG)
    assert (v["bucket"], v["needs"]) == ("hold", "claude") and "1 note" in v["why"]
    assert so.sort(facts(notes=note), CFG)["bucket"] == "hold"  # model_fix alone doesn't let review text steer code
    v = so.sort(facts(notes=note, notes_fix=True), CFG)  # notes_fix on: the local model tries, the tests judge
    assert (v["bucket"], v["fix"]) == ("fix", "notes")
    v = so.sort(facts(notes=note, ours=False, author="someone"), CFG)
    assert (v["bucket"], v["needs"]) == ("hold", "author")


def test_a_whole_pass_never_merges_past_coderabbits_review_body_findings():
    gh = GH({1: pr(1)})
    gh.reviews = [CR_REVIEW]
    st, _, _ = sort_pass(gh, cfg={"night_fix": {}}, fixer=lambda f, v: None)
    assert not [c for c in gh.calls if c[0] == "PUT"]
    assert st["sorted"]["board"][0]["bucket"] in ("hold", "fix")
    gh.comments = {1: [{"user": {"login": "connabyss"}, "created_at": "2026-12-10T23:20:00Z", "body": "answered"}]}
    st["next_sort"] = 0
    sort_pass(gh, st)
    assert [c[1] for c in gh.calls if c[0] == "PUT"] == [f"/repos/{REPO}/pulls/1/merge"]


@pytest.mark.parametrize("statuses, state", [
    ([{"context": "ci/legacy", "state": "pending"}], "waiting"),
    ([{"context": "ci/legacy", "state": "failure"}], "red"),
    ([{"context": "ci/legacy", "state": "success"}], "green"),
])
def test_commit_statuses_count_as_well_as_check_runs(statuses, state):
    ok = {"name": "t", "status": "completed", "conclusion": "success"}
    assert so.check_state([ok], 1, statuses)[0] == state


def test_a_red_commit_status_stops_a_merge_in_a_whole_pass():
    gh = GH({1: pr(1)})
    gh.statuses = [{"context": "ci/legacy", "state": "error"}]
    st, _, _ = sort_pass(gh)
    assert not [c for c in gh.calls if c[0] == "PUT"] and st["sorted"]["board"][0]["bucket"] == "hold"


def test_changes_requested_holds_until_that_reviewer_approves():
    asked = {"user": {"login": "connabyss"}, "state": "CHANGES_REQUESTED", "submitted_at": "2026-12-10T01:00:00Z"}
    comment = {**asked, "state": "COMMENTED", "submitted_at": "2026-12-10T02:00:00Z"}
    ok = {**asked, "state": "APPROVED", "submitted_at": "2026-12-10T03:00:00Z"}
    assert so.asked_for_changes([asked, comment]) == ["connabyss"]
    assert so.asked_for_changes([asked, ok]) == []
    v = so.sort(facts(changes_requested=["connabyss"]), CFG)
    assert (v["bucket"], v["needs"]) == ("hold", "claude") and "asked for changes" in v["why"]


def test_a_fresh_push_waits_the_quiet_window_before_a_merge():
    f, cfg = facts(pushed=NOW - 5 * 60), {**CFG, "quiet_minutes": 20}
    assert so.sort(f, cfg, NOW)["bucket"] == "wait" and "5 min ago" in so.sort(f, cfg, NOW)["why"]
    assert so.sort(f, CFG, NOW)["bucket"] == "merge"  # quiet_minutes 0
    assert so.sort(facts(pushed=NOW - 30 * 60), cfg, NOW)["bucket"] == "merge"
    assert so.sort(facts(), {k: v for k, v in CFG.items() if k != "quiet_minutes"}, NOW)["bucket"] == "merge"


def test_the_quiet_clock_starts_when_a_head_is_first_seen_not_at_its_old_commit_date():
    gh = GH({1: pr(1)})  # its commit date is a day old
    st, _, _ = sort_pass(gh, cfg={"quiet_minutes": 20})
    assert st["sorted"]["board"][0]["bucket"] == "wait" and not [c for c in gh.calls if c[0] == "PUT"]
    st["next_sort"] = 0
    sort_pass(gh, st, cfg={"quiet_minutes": 20}, now=NOW + 21 * 60)
    assert [c[0] for c in gh.calls if c[0] == "PUT"] == ["PUT"]


def test_a_short_status_list_never_reads_green():
    gh = GH({})
    gh.get = lambda path: {"statuses": [{"context": "a", "state": "success"}] if path.endswith("&page=1") else [],
                           "total_count": 2}
    got = so.commit_statuses(gh, REPO, SHA)
    assert so.check_state([{"name": "t", "status": "completed", "conclusion": "success"}], 1, got)[0] == "waiting"


def test_coderabbits_architecture_findings_count_too():
    arch = {**CR_REVIEW, "body": "<li><!-- actionable-architecture-row:start --><div>Night Sort must restore access."
            "</div><!-- actionable-architecture-row:end --></li>"}
    notes = so.coderabbit_notes([arch], [], ANSWERERS)
    assert len(notes) == 1 and notes[0]["title"] == "Night Sort must restore access."


def test_a_pull_request_into_another_branch_is_held():
    v = so.sort(facts(base="release-1.x", default_branch="main"), CFG)
    assert v["bucket"] == "hold" and "targets release-1.x" in v["why"]


def test_a_first_time_contributors_unapproved_ci_is_chs_to_approve_and_the_author_hears_why():
    gh = GH({1: pr(1, author="someone", head_repo="someone/bite")})
    gh.get = lambda path, old=gh.get: {"total_count": 0, "check_runs": []} if "/check-runs" in path else old(path)
    gh.approval = 1
    st, _, _ = sort_pass(gh)
    b = st["sorted"]["board"][0]
    assert (b["bucket"], b["needs"]) == ("hold", "ch") and so.act(b["why"]) == "Approve its first CI run"
    posts = [c for c in gh.calls if c[0] == "POST"]
    assert len(posts) == 1 and "approve the first CI run" in posts[0][2]["body"] and "@someone" in posts[0][2]["body"]


def test_only_what_ch_alone_can_do_needs_him_the_rest_goes_to_claude():
    for over in ({"mergeable_state": "dirty"}, {"checks": ("red", ["build docs"])}, {"threads": [{}]},
                 {"author": "someone", "ours": False}):
        assert so.sort(facts(**over), CFG)["needs"] == "claude", over
    for over in ({"never": True}, {"labels": ["hold"]}, {"files": [{"filename": ".github/x.yml"}]}):
        assert so.sort(facts(**over), CFG)["needs"] == "ch", over


def test_a_green_outside_pull_request_gets_one_holding_reply_and_a_new_push_does_not_repeat_it():
    gh = GH({1: pr(1, author="someone", head_repo="someone/bite")})
    st, _, _ = sort_pass(gh)
    posts = [c for c in gh.calls if c[0] == "POST"]
    assert len(posts) == 1 and "in line for a maintainer review" in posts[0][2]["body"]
    gh.comments = {1: [{"id": 3, "user": {"type": "Bot"}, "body": posts[0][2]["body"]}]}
    gh.prs[1] = pr(1, author="someone", head_repo="someone/bite", sha="b" * 40)
    gh.reviewed = "b" * 40
    st["next_sort"] = 0
    sort_pass(gh, st)
    assert len([c for c in gh.calls if c[0] == "POST"]) == 1
    assert not so.outside_hello(gh, facts(), {"bucket": "hold", "needs": "claude", "why": "w", "kind": "review"},
                                False, print)  # ours


def test_an_outside_pr_held_for_chs_files_gets_its_own_reply_not_the_first_ci_one():
    f = facts(ours=False, author="someone", files=[{"filename": ".github/workflows/x.yml"}])
    v = so.sort(f, CFG)
    assert v["kind"] == "ch_files"
    gh = GH({})
    assert so.outside_hello(gh, f, v, False, print)
    body = gh.calls[0][2]["body"]
    assert "signs off on himself" in body and "first CI run" not in body and "night-shift:hello --> ch_files" in body


def test_an_outside_authors_note_lists_coderabbits_notes():
    note = [{"id": "x", "title": "Also check for a separate legacy read.", "file": "bot/explain_back.py", "prompt": ""}]
    f = facts(ours=False, author="someone", notes=note)
    gh = GH({})
    so.outside_note(gh, f, so.sort(f, CFG), False, print)
    body = gh.calls[0][2]["body"]
    assert "Also check for a separate legacy read." in body and "`bot/explain_back.py`" in body
    assert "a push alone doesn't" in body
    assert "outside contributor" not in body  # the board's label stays on the board (12-11, bite PR 414)


def test_the_ping_says_what_ch_does_first_and_lists_claudes_turn_apart():
    board = BOARD + [{"repo": REPO, "pr": 390, "title": "feat", "url": "https://github.com/connabyss/bite/pull/390",
                      "bucket": "hold", "why": "merge conflict with main", "needs": "claude"}]
    body = so.ping_body("connabyss", "Wed Dec 9, 10 PM", board, EVENTS)
    assert "- **OK it in your own words**: [bite #382]" in body
    assert "For the next Claude session (1)" in body and "Needs you (1)" in body
    assert "(yours 1, Claude's 1, contributors' 0)" in body


def test_the_claude_list_is_one_comment_edited_only_when_it_changes():
    gh = GH({})
    cfg = {**CFG, "night_shift_issue": {"repo": REPO, "number": 380}}
    held = {"repo": REPO, "pr": 390, "title": "feat", "url": "u", "bucket": "hold", "needs": "claude",
            "why": "merge conflict with main", "opened": NOW - 3600}
    st = {"sorted": {"board": [held]}}
    assert so.claude_queue(cfg, st, NOW, print, lambda r: gh)
    assert gh.calls[0][:2] == ("POST", f"/repos/{REPO}/issues/380/comments") and "merge conflict" in gh.calls[0][2]["body"]
    assert not so.claude_queue(cfg, st, NOW + 1800, print, lambda r: gh)  # same list: no write
    gh.comments = {380: [{"id": 11, "user": {"type": "Bot"}, "body": gh.calls[0][2]["body"]}]}
    st["sorted"]["board"] = []
    assert so.claude_queue(cfg, st, NOW + 3600, print, lambda r: gh)
    assert gh.calls[-1][:2] == ("PATCH", f"/repos/{REPO}/issues/comments/11") and "nothing right now" in gh.calls[-1][2]["body"]
    assert not so.claude_queue({**cfg, "dry_run": True}, {"sorted": {"board": [held]}}, NOW, print, lambda r: gh)
    moved = {**cfg, "night_shift_issue": {"repo": REPO, "number": 400}}  # a fresh handoff issue gets the list too
    assert so.claude_queue(moved, st, NOW + 3700, print, lambda r: gh)
    assert gh.calls[-1][:2] == ("POST", f"/repos/{REPO}/issues/400/comments")


def test_the_kit_trial_report_issues_are_standing_not_news():
    st, cfg = {}, {**CFG, "issue_sort_repos": [REPO]}
    gh = Issues({REPO: [issue(390, "Night shift report (kit trial)", login="connabyss-bots[bot]"),
                        issue(36, "Findability report")]})
    so.issues(cfg, st, NOW, print, lambda r: gh)
    assert [b["pr"] for b in st["issues"]["board"]] == [36]


NOTESCFG = {"night_fix": {REPO: {"test": "TESTS", "notes_fix": True}}}
NOTE = [{"id": "x", "title": "Use y = 2", "file": "bite.py", "prompt": "Change y to 2 in bite.py."}]


def test_a_notes_fix_reads_coderabbits_prompts_and_only_a_passing_suite_gets_it_pushed(tmp_path):
    seen = []

    def ask(system, user, schema):
        seen.append((system, user))
        return {"why": "y", "edits": [{"path": "bite.py", "find": "y = 1", "replace": "y = 2"},
                                      {"path": "tests/test_x.py", "find": "a", "replace": "b"}]}
    r = Runner(suite=(0,), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(notes=NOTE), {"fix": "notes"}, GH({}), "tok", {**NOTESCFG, "night_fix_dir": tmp_path},
                 ask, print, lambda: False, {}, r)
    assert got["kind"] == "pushed" and len(pushes(r)) == 1 and "addressed CodeRabbit's notes" in got["line"]
    assert seen[0][0] is nf.NOTES_SYSTEM and "Change y to 2" in seen[0][1] and "untrusted" in seen[0][1]
    r = Runner(suite=(1, 1), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(notes=NOTE), {"fix": "notes"}, GH({}), "tok", {**NOTESCFG, "night_fix_dir": tmp_path},
                 ask, print, lambda: False, {}, r)
    assert got["kind"] == "fix_failed" and pushes(r) == []


def test_notes_fixes_stay_off_unless_the_repo_turns_notes_fixes_on(tmp_path):
    r = Runner(files={"bite.py": "y = 1\n"})
    cfg = {"night_fix": {REPO: {"test": "TESTS", "model_fix": True}}, "night_fix_dir": tmp_path}
    assert nf.fix(fix_facts(notes=NOTE), {"fix": "notes"}, GH({}), "tok", cfg, None, print, lambda: False, {},
                  r) is None and r.cmds == []



# ---------------------------------------------------------------- CodeRabbit round 2

def test_the_quiet_clock_reads_a_fresh_time_not_the_start_of_the_pass():
    gh = GH({1: pr(1)})
    t = [NOW + 35 * 60]  # earlier jobs in this pass took 35 minutes
    st = {}
    so.run({**CFG, "quiet_minutes": 20}, st, NOW, print, lambda r: gh, lambda f, v: None, lambda: False, ns.NEVER,
           "connabyss", lambda r: True, clock=lambda: t[0])
    assert st["seen_heads"][f"{REPO}#1"][1] == NOW + 35 * 60
    st["next_sort"] = 0
    t[0] = NOW + 36 * 60  # one real minute after it was first seen
    so.run({**CFG, "quiet_minutes": 20}, st, NOW + 36 * 60, print, lambda r: gh, lambda f, v: None, lambda: False,
           ns.NEVER, "connabyss", lambda r: True, clock=lambda: t[0])
    assert not [c for c in gh.calls if c[0] == "PUT"]


def test_a_pr_whose_read_failed_or_a_repo_that_wouldnt_list_keeps_its_quiet_clock():
    gh = GH({1: pr(1)})
    st = {"seen_heads": {f"{REPO}#1": [SHA, NOW - 60], "connabyss/trawl#5": [SHA, NOW - 60],
                         f"{REPO}#9": [SHA, NOW - 60]}}
    gh.graphql = lambda q, v: (_ for _ in ()).throw(OSError("timeout"))  # PR 1's facts fail this pass

    def gh_for(repo):
        if repo == "connabyss/trawl":
            raise OSError("down")
        return gh
    so.run({**CFG, "night_sort_repos": [REPO, "connabyss/trawl"]}, st, NOW, print, gh_for, lambda f, v: None,
           lambda: False, ns.NEVER, "connabyss")
    assert set(st["seen_heads"]) == {f"{REPO}#1", "connabyss/trawl#5"}  # PR 9 is gone from the listing: pruned


class Resp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_a_status_read_the_token_may_not_make_falls_back_to_the_public_api(monkeypatch):
    seen = []

    def urlopen(req, timeout=30):
        seen.append(req.full_url)
        return Resp({"statuses": [{"context": "ci/legacy", "state": "failure"}], "total_count": 1})
    monkeypatch.setattr(so.urllib.request, "urlopen", urlopen)

    class NoPerm:
        def get(self, path):
            raise urllib.error.HTTPError(path, 403, "Resource not accessible by integration", {}, None)
    got = so.commit_statuses(NoPerm(), REPO, SHA)
    assert got == [{"context": "ci/legacy", "state": "failure"}]
    assert seen == [f"https://api.github.com/repos/{REPO}/commits/{SHA}/status?per_page=100&page=1"]


def test_when_both_status_reads_fail_the_pr_is_skipped_and_never_merged(monkeypatch):
    def urlopen(req, timeout=30):
        raise urllib.error.URLError("rate limited")
    monkeypatch.setattr(so.urllib.request, "urlopen", urlopen)
    gh = GH({1: pr(1)})
    old = gh.get

    def get(path):
        if "/status?" in path:
            raise urllib.error.HTTPError(path, 403, "no", {}, None)
        return old(path)
    gh.get = get
    st, logs, _ = sort_pass(gh)
    assert not [c for c in gh.calls if c[0] == "PUT"] and any("skipped this pass" in x for x in logs)


def test_the_fix_watch_undoes_a_fix_whose_runs_are_green_but_a_commit_status_is_red(tmp_path):
    after = "f" * 40
    rec = {"repo": REPO, "pr": 1, "branch": "b", "before": SHA, "after": after, "kind": "lint", "why": "w",
           "title": "t", "url": "u"}
    gh = GH({1: pr(1, sha=after)})
    gh.statuses = [{"context": "ci/legacy", "state": "error"}]
    st = {"fix_watch": [dict(rec)]}
    r = Runner(sha=after)
    nf.watch(gh, lambda repo: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path}, r)
    assert len(pushes(r)) == 1 and st["fix_watch"] == []
    gh.statuses = [{"context": "ci/legacy", "state": "pending"}]  # pending: keep watching, push nothing
    st, r = {"fix_watch": [dict(rec)]}, Runner(sha=after)
    nf.watch(gh, lambda repo: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path}, r)
    assert pushes(r) == [] and len(st["fix_watch"]) == 1


def test_a_red_check_run_undoes_the_fix_even_when_statuses_cannot_be_read(tmp_path):
    after = "f" * 40
    st = {"fix_watch": [{"repo": REPO, "pr": 1, "branch": "b", "before": SHA, "after": after, "kind": "lint",
                         "why": "w", "title": "t", "url": "u"}]}
    gh = GH({1: pr(1, sha=after)})
    old = gh.get

    def get(path):
        if "/status?" in path:
            raise AssertionError("statuses must not be needed when a check run is already red")
        if "/check-runs" in path:
            return {"total_count": 1, "check_runs": [{"name": "tests", "status": "completed", "conclusion": "failure"}]}
        return old(path)
    gh.get = get
    r = Runner(sha=after)
    nf.watch(gh, lambda repo: "tok", st, NOW, print, lambda: False, {"dry_run": False, "night_fix_dir": tmp_path}, r)
    assert len(pushes(r)) == 1


def test_the_second_model_try_sees_the_file_as_its_first_edit_left_it(tmp_path):
    asks = []

    def ask(system, user, schema):
        asks.append(user)
        if len(asks) == 1:
            return {"why": "a", "edits": [{"path": "bite.py", "find": "y = 1", "replace": "y = 2"}]}
        return {"why": "b", "edits": [{"path": "bite.py", "find": "y = 2", "replace": "y = 3"}]}
    r = Runner(suite=(1, 0), files={"bite.py": "y = 1\n"})
    got = nf.fix(fix_facts(notes=NOTE), {"fix": "notes"}, GH({}), "tok", {**NOTESCFG, "night_fix_dir": tmp_path},
                 ask, print, lambda: False, {}, r)
    assert "y = 2" in asks[1].split("Files you may change:")[1] and got["kind"] == "pushed"



# ---------------------------------------------------------------- CodeRabbit round 3

def test_the_live_caller_passes_its_clock_to_the_quiet_window(tmp_path, monkeypatch):
    monkeypatch.setattr(ns, "HERE", tmp_path)
    gh = GH({1: pr(1)})
    cfg = {**CFG, "quiet_minutes": 20, "jobs": {"night_shift": True, "night_sort": True}}
    state = {}
    ns.run(cfg, state, NOW, print, lambda r: gh, clock=lambda: NOW + 35 * 60)  # earlier jobs took 35 minutes
    assert state["night_shift"]["seen_heads"][f"{REPO}#1"][1] == NOW + 35 * 60
    state["night_shift"]["next_sort"] = 0
    ns.run(cfg, state, NOW + 36 * 60, print, lambda r: gh, clock=lambda: NOW + 36 * 60)
    assert not [c for c in gh.calls if c[0] == "PUT"]


def test_a_notes_fix_is_tried_once_per_finding_even_after_a_green_push():
    gh = GH({1: pr(1)})
    gh.reviews = [CR_REVIEW]
    tries = []
    cfg = {"night_fix": {}}
    st = {}
    so.run({**CFG, **cfg}, st, NOW, print, lambda r: gh, lambda f, v: tries.append(v["fix"]) or {
        "kind": "pushed", "line": "x"}, lambda: False, ns.NEVER, "connabyss", lambda r: True, lambda r: True)
    assert tries == ["notes"]
    st["next_sort"] = 0
    so.run({**CFG, **cfg}, st, NOW + 3600, print, lambda r: gh, lambda f, v: tries.append(v["fix"]) or {
        "kind": "pushed", "line": "x"}, lambda: False, ns.NEVER, "connabyss", lambda r: True, lambda r: True)
    assert tries == ["notes"] and "already tried" in st["sorted"]["board"][0]["why"]


def test_a_review_list_read_to_its_cap_never_reads_as_no_notes():
    gh = GH({1: pr(1)})
    gh.reviews = [{"user": {"login": "coderabbitai[bot]"}, "commit_id": SHA}] * 1000
    st, _, _ = sort_pass(gh)
    assert not [c for c in gh.calls if c[0] == "PUT"] and st["sorted"]["board"][0]["bucket"] == "hold"


def test_the_fast_lane_never_says_opened_as_you_on_someone_elses_pr_and_names_the_real_reason():
    # connabyss/connabyss PR 88: mohamednabel91's PR got "this one needs you: opened as you", because the
    # watched list kept no author and the ping assumed every profile PR was CH's.
    class Files(GH):
        def pages(self, path, limit=10):
            if path.endswith("/pulls/88/files"):
                return [{"filename": ".github/scripts/room/room.py"}, {"filename": "tests/test_room.py"}]
            if path.endswith("/files"):
                return [{"filename": "README.md"}]
            return super().pages(path, limit)
    gh = Files({88: pr(88, author="mohamednabel91"), 81: pr(81)})
    st, cfg = {}, {**CFG, "pr_watch_repos": ["connabyss/connabyss"]}
    found = [issue(88, "fix(room)", login="mohamednabel91", pull_request={}, created="2026-12-11T01:00:00Z"),
             issue(81, "feat(profile)", login="connabyss", pull_request={}, created="2026-12-11T01:00:00Z")]
    so.issues(cfg, st, NOW, print, lambda r: Issues({"connabyss/connabyss": found}))
    assert [p["author"] for p in st["issues"]["prs"]] == ["mohamednabel91", "connabyss"]
    watched = [{**p, "opened": NOW - 7200} for p in st["issues"]["prs"]]
    sent = so.nudge(CFG, {"issues": {"prs": watched}}, NOW, print, lambda r: gh, "connabyss", lambda: False)
    assert sent == ["connabyss/connabyss#88"]  # PR 81 is ours (CH's login): Claude merges it, no nudge (12-11)
    (theirs,) = (c[2]["body"] for c in gh.calls)
    assert "opened as you" not in theirs and "Your PR" not in theirs and "under your name" not in theirs
    assert theirs.startswith("mohamednabel91's PR (an outside contributor) changes "
                             ".github/scripts/room/room.py, a file only you can OK. Review it, then merge or close it.")


def test_the_fast_lane_never_nudges_a_pr_that_merged_since_the_sort_or_one_of_ours():
    # 12-11: bite 417 got "a file only you can OK" 26 minutes after the check-in merged it, and 8 of the day's 18
    # nudges landed on merged or closed PRs: the sort's list was half an hour old. Every one was ours, too.
    gh = GH({417: pr(417, author="someone", state="closed", merged_at="2026-12-11T17:13:00Z"),
             418: pr(418, author="someone"), 419: pr(419)})
    held = {"repo": REPO, "pr": 417, "title": "t", "url": "u", "bucket": "hold", "needs": "ch", "kind": "ch_files",
            "why": "touches .github/x.py, which needs CH's OK in his own words", "opened": NOW - 7200,
            "author": "someone"}
    ours = {**held, "pr": 419, "author": "connabyss"}
    bot = {**held, "pr": 420, "author": "night-clerk-bite[bot]"}
    st = {"sorted": {"board": [held, ours, bot]}}
    assert so.nudge(CFG, st, NOW, print, lambda r: gh, "connabyss", lambda: False, OpenPRs()) == []
    assert gh.calls == []
    assert so.nudge(CFG, st, NOW + 3600, print, lambda r: gh, "connabyss", lambda: False, OpenPRs()) == []  # still shut
    assert f"{REPO}#417" not in st["nudged"]  # nothing recorded: if it's reopened, it still gets its one nudge
    gh.prs[417] = pr(417, author="someone")  # reopened
    assert so.nudge(CFG, st, NOW + 7200, print, lambda r: gh, "connabyss", lambda: False, OpenPRs()) == [f"{REPO}#417"]
    gh.calls.clear()
    st["sorted"]["board"].append({**held, "pr": 418})  # an outside PR that's really still open still gets one
    assert so.nudge(CFG, st, NOW + 7200, print, lambda r: gh, "connabyss", lambda: False, OpenPRs()) == [f"{REPO}#418"]

    class Down(GH):
        def get(self, path):
            raise OSError("502")

    class PublicDown(OpenPRs):
        def get(self, path):
            raise OSError("rate limited")
    st = {"sorted": {"board": [{**held, "pr": 421}]}}
    assert so.nudge(CFG, st, NOW, print, lambda r: Down({}), "connabyss", lambda: False, PublicDown()) == []
    assert "421" not in str(st["nudged"])  # couldn't check: tries again next pass, never nudges blind


def test_the_nudge_text_never_guesses_whose_pr_it_is_and_says_why_in_plain_words():
    assert so.nudge_text({"repo": "connabyss/connabyss", "pr": 1}, "connabyss").startswith("This PR is still open")
    held = {"repo": REPO, "pr": 2, "bucket": "hold", "author": "connabyss", "kind": "ch_files",
            "why": "touches .github/copy_desk.py, which needs CH's OK in his own words"}
    said = so.nudge_text(held, "connabyss")
    assert said == "Your PR changes .github/copy_desk.py, a file only you can OK. Review it, then merge or close it."
    assert "CH" not in said  # it talks to CH, so never about him in the third person
    ci = so.nudge_text({**held, "author": "newbie", "kind": "ci", "why": "first-time contributor: ..."}, "connabyss")
    assert ci.startswith("newbie's PR (an outside contributor) comes from a first-time contributor")
    assert so.nudge_text({**held, "author": "dependabot[bot]", "kind": "label", "why": "labeled 'hold'"},
                         "connabyss") == ("dependabot[bot]'s PR is labeled 'hold', so the night shift won't touch it."
                                          " Lift the label or close it.")


def test_the_ping_says_who_opened_a_watched_pr_when_it_isnt_ch():
    prs = [{"repo": "connabyss/connabyss", "pr": 88, "title": "fix(room)", "url": "u", "opened": NOW - 60,
            "author": "mohamednabel91"},
           {"repo": "connabyss/connabyss", "pr": 81, "title": "feat", "url": "v", "opened": NOW - 60,
            "author": "connabyss"}]
    body = so.ping_body("connabyss", "Thu", [], {}, now=NOW, watch_prs=prs)
    assert "fix(room), by mohamednabel91, open 0 h" in body and "feat, open 0 h" in body


def test_the_nudge_text_keeps_file_names_with_spaces_whole():
    held = {"repo": REPO, "pr": 2, "bucket": "hold", "author": "connabyss", "kind": "ch_files",
            "why": so.ch_files([{"filename": ".github/workflows/night shift.yml"}])}
    assert so.nudge_text(held, "connabyss").startswith("Your PR changes .github/workflows/night shift.yml, a file")
    bump = so.ch_files([{"filename": "my app/package.json", "patch": '+  "version": "2.0.0"'}])
    assert so.nudge_text({**held, "why": bump}, "connabyss").startswith(
        "Your PR changes the version in my app/package.json, which makes a release. Plan the release.")


def test_the_public_reader_adds_its_page_query_with_the_right_separator(monkeypatch):
    seen = []

    class Answer:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"[]"

    def urlopen(req, timeout):
        seen.append(req.full_url)
        return Answer()
    monkeypatch.setattr(so.urllib.request, "urlopen", urlopen)
    so.Public().pages("/repos/o/r/pulls/1/files", 1)
    so.Public().pages("/repos/o/r/issues?state=open", 1)
    assert seen == ["https://api.github.com/repos/o/r/pulls/1/files?per_page=100&page=1",
                    "https://api.github.com/repos/o/r/issues?state=open&per_page=100&page=1"]


def test_a_newcomers_pr_with_two_robot_comments_gets_no_third():
    # the robot team's comment budget (structure audit 12-11): bite 413 got two greetings plus Bite's check
    f = facts(ours=False, author="someone", files=[{"filename": ".github/workflows/x.yml"}])
    v = so.sort(f, CFG)
    full = [{"id": 1, "user": {"login": "github-actions[bot]", "type": "Bot"}, "body": "<!-- copy-desk -->"},
            {"id": 2, "user": {"login": "github-actions[bot]", "type": "Bot"}, "body": "<!-- bite-check -->"},
            {"id": 3, "user": {"login": "coderabbitai[bot]", "type": "Bot"}, "body": "review"}]
    gh = GH({}, comments={f["pr"]: full})
    assert not so.outside_hello(gh, f, v, False, print)  # a courtesy hello waits for room
    assert not [c for c in gh.calls if c[0] in ("POST", "PATCH")]
    # ... and so does a note telling the author what to fix (12-12, CH: three robot slips on bite PR 430): the
    # budget holds for every robot; what's wrong shows on the Robot manager's board instead
    assert not so.outside_note(gh, f, {"why": "the base branch is wrong", "bucket": "fix"}, False, print)
    gh = GH({}, comments={f["pr"]: full[1:]})  # one of ours plus CodeRabbit: room for one more
    assert so.outside_hello(gh, f, v, False, print)


def test_a_newcomer_the_welcome_bot_already_greeted_gets_no_second_hello():
    now = datetime(2026, 12, 11, 22, 0, tzinfo=timezone.utc)
    rows = [{"when": "2026-12-11T21:00:00Z", "robot": "github-actions[bot]", "repo": "connabyss/bite", "item": 7,
             "kind": "welcome", "link": "u"}]
    assert so.greeted(rows, "connabyss/bite", 7, now=now)
    assert not so.greeted(rows, "connabyss/bite", 8, now=now)
    assert not so.greeted(rows, "connabyss/bite", 7, hours=0.5, now=now)


def test_the_notes_to_newcomers_use_no_in_house_words():
    # CH 12-11: "night shift" means nothing to a stranger
    gh = GH({})
    f = facts(ours=False, author="someone", files=[{"filename": ".github/workflows/x.yml"}])
    so.outside_hello(gh, f, so.sort(f, CFG), False, print)
    so.outside_note(gh, f, {"why": "test is red", "bucket": "fix"}, False, print)
    for c in gh.calls:
        text = re.sub(r"<!--.*?-->", "", c[2]["body"], flags=re.S)
        assert "night shift" not in text.lower()


def test_a_welcome_posted_minutes_ago_counts_before_the_log_has_it():
    # CodeRabbit on bite 424: the manager logs posts only after 15 minutes, so the live comment is checked too
    f = facts(ours=False, author="someone", files=[{"filename": ".github/workflows/x.yml"}])
    hello = [{"id": 1, "user": {"login": "github-actions[bot]", "type": "Bot"},
              "body": "<!-- welcome:first-pr -->\nThanks for your first pull request!"}]
    gh = GH({}, comments={f["pr"]: hello})
    assert not so.outside_hello(gh, f, so.sort(f, CFG), False, print)
    # ... but only the welcome bot's own: anyone can paste the marker into a comment
    fake = [{"id": 2, "user": {"login": "someone", "type": "User"}, "body": "<!-- welcome:first-pr -->"}]
    assert so.outside_hello(GH({}, comments={f["pr"]: fake}), f, so.sort(f, CFG), False, print)


def _outside(red, comments=(), main_red=()):
    class Main(GH):
        def get(self, path):
            if "/commits/main/check-runs" in path:
                return {"check_runs": [{"name": n, "conclusion": "failure"} for n in main_red]}
            return super().get(path)
    f = {**facts(author="aaqib", ours=False, checks=("red", list(red))), "pushed": so.stamp("2026-12-12T02:20:00Z")}
    gh = Main({}, comments={f["pr"]: list(comments)})
    v = {"why": f"outside contributor: {red[0]} is red", "bucket": "hold"}
    return gh, f, v


def test_no_note_to_a_contributor_once_a_maintainer_spoke_after_their_newest_commit():
    # 12-12, bite PR 430: check-in told Aaqib the red check was our bug; one minute later Night Clerk told him to fix it
    said = [{"id": 5, "user": {"login": "connabyss", "type": "User"}, "author_association": "OWNER",
             "created_at": "2026-12-12T02:35:19Z", "body": "Thanks for this, the red check is our bug"}]
    gh, f, v = _outside(["test (ubuntu-latest, 3.10)"], said)
    assert not so.outside_note(gh, f, v, False, print) and gh.calls == []
    # a maintainer's word from before their newest commit doesn't silence a note about the new commit
    said[0]["created_at"] = "2026-12-12T02:00:00Z"
    gh, f, v = _outside(["test (ubuntu-latest, 3.10)"], said)
    assert so.outside_note(gh, f, v, False, print)
    # a robot is never a maintainer, even one that says the owner's name
    bot = [{"id": 6, "user": {"login": "night-clerk-bite[bot]", "type": "Bot"}, "created_at": "2026-12-12T02:40:00Z",
            "body": "connabyss says hi"}]
    gh, f, v = _outside(["test (ubuntu-latest, 3.10)"], bot)
    assert so.outside_note(gh, f, v, False, print)


def test_a_red_check_that_is_ours_is_never_put_on_the_contributor():
    # the Ship gate's "look" judges our own pages; a check red on main is red for everyone
    for red, main in ((["look"], ()), (["docs"], ("docs",))):
        gh, f, v = _outside(red, main_red=main)
        assert not so.outside_note(gh, f, v, False, print) and gh.calls == []
    # their own red check is still named, in plain words: no board label, no raw commit id in the sentence
    gh, f, v = _outside(["look", "test (ubuntu-latest, 3.10)"])
    assert so.outside_note(gh, f, v, False, print)
    body = gh.calls[0][2]["body"]
    seen = body.split("<!--")[0]
    assert 'the check named "test (ubuntu-latest, 3.10)" failed on your newest commit' in seen
    assert "look" not in seen and SHA[:7] not in seen and "<sub>" not in body


def test_muted_night_shift_sends_no_nudge_and_no_review_ask_on_outside_prs():
    gh = GH({382: pr(382, author="someone")})
    held = {"repo": REPO, "pr": 382, "title": "ci", "url": "u", "bucket": "hold", "needs": "ch",
            "why": "touches .github/", "opened": NOW - 2 * 3600, "author": "someone"}
    st = {"sorted": {"board": [held]}, "issues": {"prs": []}}
    cfg = {**CFG, "ping_issue": {"repo": REPO, "number": 380}, "outside_comments": False}
    assert so.nudge(cfg, st, NOW, print, lambda r: gh, "connabyss", lambda: False, OpenPRs()) == []
    assert gh.calls == []


# ---------------------------------------------------------------- Proof Gate as the reviewer (CH's plan 12-13)

PG = {**CFG, "reviewer": "proof_gate"}


def gate_run(conclusion="success", status="completed", name="Proof Gate", id=1):
    return {"id": id, "name": name, "status": status, "conclusion": conclusion}


def test_proof_gate_state_reads_its_own_check_run_and_never_counts_a_skip_as_a_review():
    assert so.proof_gate_state([{"name": "tests", "status": "completed", "conclusion": "success"}]) is None
    assert so.proof_gate_state([gate_run(status="in_progress", conclusion=None)]) == "waiting"
    assert so.proof_gate_state([gate_run("success")]) == "reviewed"
    assert so.proof_gate_state([gate_run("failure")]) == "reviewed"
    for c in ("skipped", "neutral", "cancelled"):
        assert so.proof_gate_state([gate_run(c)]) == "skipped"
    # a reused workflow's run carries its caller's job name in front; the newest run wins
    assert so.proof_gate_state([gate_run("skipped", name="proof-gate / Proof Gate", id=1),
                                gate_run("success", name="proof-gate / Proof Gate", id=2)]) == "reviewed"
    assert so.proof_gate_state([gate_run("success", name="Not Proof Gate stuff")]) is None


def test_until_the_switch_coderabbit_stays_the_reviewer():
    f = facts(coderabbit=False, proof_gate="reviewed")
    assert so.sort(f, CFG)["bucket"] == "wait"
    assert "CodeRabbit" in so.sort(f, CFG)["why"]


@pytest.mark.parametrize("state, bucket", [(None, "wait"), ("waiting", "wait"), ("skipped", "hold"),
                                           ("reviewed", "merge")])
def test_after_the_switch_only_a_finished_proof_gate_review_lets_ours_merge(state, bucket):
    v = so.sort(facts(coderabbit=False, proof_gate=state), PG)
    assert v["bucket"] == bucket
    if bucket == "hold":
        assert v["needs"] == "claude" and "skipped" in v["why"]
    # CodeRabbit's review alone no longer counts
    assert so.sort(facts(coderabbit=True, proof_gate=state), PG)["bucket"] == bucket


def test_an_outside_pr_waits_for_proof_gate_too():
    f = facts(author="someone", ours=False, coderabbit=True, proof_gate="waiting")
    assert so.sort(f, PG)["bucket"] == "wait"
    f["proof_gate"] = "reviewed"
    assert so.sort(f, PG)["why"] == "outside contributor, all green: ready for its review"


@pytest.mark.parametrize("name", ["Proof Gate", "proof-gate / Proof Gate"])
def test_a_red_proof_gate_with_a_proven_bug_goes_to_whoever_wrote_it(name):
    v = so.sort(facts(checks=("red", [name]), proof_gate="reviewed", proof_gate_bugs=2), PG)
    assert (v["bucket"], v["needs"], v["fix"]) == ("hold", "claude", None) and "proved 2 bugs" in v["why"]
    v = so.sort(facts(author="someone", ours=False, checks=("red", [name]), proof_gate="reviewed",
                      proof_gate_bugs=1), PG)
    assert v["needs"] == "author" and "proved 1 bug:" in v["why"]


def test_a_red_proof_gate_with_no_proven_bug_is_never_blamed_on_the_contributor():
    for bugs in (None, 0):
        v = so.sort(facts(author="someone", ours=False, checks=("red", ["Proof Gate"]), proof_gate="reviewed",
                          proof_gate_bugs=bugs), PG)
        assert v["needs"] == "claude" and "couldn't review" in v["why"]
    # not a test check the sandbox could fix either
    v = so.sort(facts(checks=("red", ["Proof Gate"]), proof_gate="reviewed"), PG)
    assert v["fix"] is None and v["bucket"] == "hold"


def test_proof_gate_bugs_reads_only_its_own_bot_comment():
    mark = so.PROOF_GATE_MARK
    assert so.proof_gate_bugs([]) is None
    assert so.proof_gate_bugs([{"user": {"type": "Bot"}, "body": f"{mark}\n**2 proven bugs** · read by x"}]) == 2
    assert so.proof_gate_bugs([{"user": {"type": "Bot"}, "body": f"{mark}\n**1 proven bug** · x"}]) == 1
    assert so.proof_gate_bugs([{"user": {"type": "Bot"}, "body": f"{mark}\n**No proven bugs** · x"}]) == 0
    assert so.proof_gate_bugs([{"user": {"type": "Bot"}, "body": f"{mark}\nCouldn't reach a reviewer"}]) is None
    # a person pasting its text proves nothing
    assert so.proof_gate_bugs([{"user": {"type": "User", "login": "x"}, "body": f"{mark}\n**5 proven bugs**"}]) is None


def test_a_whole_pass_after_the_switch_merges_only_once_proof_gate_has_reviewed_the_head():
    gh = GH({1: pr(1)})
    runs = [{"id": 1, "name": "t", "status": "completed", "conclusion": "success"}]
    gh.get = lambda path, old=gh.get: ({"total_count": len(runs), "check_runs": list(runs)}
                                       if "/check-runs" in path else old(path))
    sort_pass(gh, cfg={"reviewer": "proof_gate"})
    assert not [c for c in gh.calls if c[0] == "PUT"]  # no Proof Gate check yet: it waits
    runs.append({"id": 2, "name": "proof-gate / Proof Gate", "status": "completed", "conclusion": "skipped"})
    sort_pass(gh, cfg={"reviewer": "proof_gate"})
    assert not [c for c in gh.calls if c[0] == "PUT"]  # a skipped review is not a green light
    runs.append({"id": 3, "name": "proof-gate / Proof Gate", "status": "completed", "conclusion": "success"})
    sort_pass(gh, cfg={"reviewer": "proof_gate"})
    assert [c[1] for c in gh.calls if c[0] == "PUT"] == [f"/repos/{REPO}/pulls/1/merge"]


def test_a_proven_count_from_an_older_run_never_pins_on_a_newer_red():
    mark = so.PROOF_GATE_MARK
    old = {"user": {"type": "Bot"}, "body": f"{mark}\n**2 proven bugs** · x\n[This run](https://github.com/o/r/actions/runs/111) · y"}
    assert so.proof_gate_bugs([old], "111") == 2
    assert so.proof_gate_bugs([old], "222") is None  # the head's red run is another one: unknown
    runs = [{"id": 5, "name": "proof-gate / Proof Gate", "details_url": "https://github.com/o/r/actions/runs/222/job/9"},
            {"id": 4, "name": "Proof Gate", "details_url": "https://github.com/o/r/actions/runs/111/job/8"},
            {"id": 6, "name": "tests", "details_url": "https://github.com/o/r/actions/runs/333/job/7"}]
    assert so.proof_gate_run(runs) == "222" and so.proof_gate_run([]) is None
    # unknown count on a red Proof Gate: ours to rerun, never the contributor's
    v = so.sort(facts(author="someone", ours=False, checks=("red", ["Proof Gate"]), proof_gate="reviewed",
                      proof_gate_bugs=so.proof_gate_bugs([old], "222")), PG)
    assert v["needs"] == "claude"

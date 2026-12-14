"""Night shift, part three: sorts every open pull request by itself, merges what's ready, and pings CH once a day.

Before this, the night shift only merged what Claude wrote into a handoff. Now, every sort_every_minutes, it looks
at every open pull request on night_sort_repos and puts each one in one bucket:

- merge: every box checked, so it's merged (squash, pinned to the commit it checked). At most one merge per repo
  per pass, so the next one is checked again against the new main (one merge at a time).
- fix: one of our own pull requests that a machine can fix: CodeRabbit left an exact ```suggestion block on an open
  thread, a lint check is red, a test check is red, or it's behind main. night_fix.py tries the fix in a sandbox
  and pushes it only if the full test suite passes there. The tests judge, never the model.
- wait: CI is still running, or the reviewer (CodeRabbit, or Proof Gate once cfg["reviewer"] is "proof_gate")
  hasn't reviewed the head yet. Nothing to do but wait.
- hold: anything a person must decide, with the reason: a draft, a hold label, files only CH may OK (.github/,
  CLAUDE.md, .coderabbit.yaml, releases/, a version bump), a real merge conflict, a red check no machine can fix,
  an open review comment with no exact suggestion, or an outside contributor's pull request (merged only after a
  person reviews it, unless auto_merge_outside is on). Site repos (a merge there deploys) are always held.

Outside pull requests are never run, changed or pushed to: when one needs its author (a red check or a conflict),
one comment says what's wrong, edited in place, never repeated for the same commit.

Every day at ping_hour (22 = 10 PM, PC time), one new comment on ping_issue, posted by the bot and @mentioning the
owner so it reaches their phone: what needs them first, then what merged, what got fixed, what's held and why,
every item linked. Labels alone don't reach CH (he lives in the notifications inbox), and a post made as connabyss
doesn't notify connabyss, so the ping comes from the bot.

Bot-raised issues too (findability reports, watchdog, Docs Keeper, Siege, the README smoke robot...): nobody gets
a notification when a bot opens or reopens an issue, so one sat 18 h unseen. Every pass also sorts each open
issue a bot opened on issue_sort_repos into robot (a contributor shelf or a bot job has it), claude (needs a
Claude session) or ch (only CH can: secrets, permissions, a deploy, a decision). Standing issues (ledgers, live
logs, the handoff) are skipped. Any that has been open over issue_alert_hours (6) goes at the top of the ping,
linked. A repo it can't read is named in the ping, never skipped quietly.

The 12-10 upgrade: CodeRabbit now writes findings into the review body with no thread, so unanswered notes hold a
merge (coderabbit_notes). Commit statuses count beside check runs, "changes requested" holds, a push waits
quiet_minutes, and a PR into another branch is held: the same rules as the night-shift kit (connabyss/night-shift),
kept in step on purpose. Every hold names who acts (ch / claude / author): only CH's own calls reach his phone,
Claude's turn is one edited comment on the handoff issue, and an outside PR waiting on us gets one holding reply.

No model in this file: plain code decides every bucket. Off: jobs.night_sort false, or the night shift's off switch.
"""
import html
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

import night_suggest

import sys as _sys
from pathlib import Path as _Path

_sys.path.append(str(_Path(__file__).resolve().parent.parent / ".github"))  # in the repo; on the PC it sits next to this
try:
    from robot_rules import maintainer_spoke  # every robot's shared rule: a person's word beats the robot's (12-12)
except ImportError:  # an older PC copy without it: say nothing to outside contributors rather than talk over anyone
    def maintainer_spoke(comments, owner, since=0):
        return True

SORT_MARK = "<!-- night-shift:outside -->"
PING_MARK = "<!-- night-shift:ping -->"
OUR_BOTS = night_suggest.OUR_BOTS | {"dependabot[bot]"}
GREEN = {"success", "skipped", "neutral"}
# only CH may OK these (CLAUDE.md in every repo): the night shift holds them for him
CH_PATHS = (".github/", "CLAUDE.md", ".coderabbit.yaml", "releases/")
VERSION_FILES = ("pyproject.toml", "package.json", "server.json", "Cargo.toml")
VERSION_LINE = re.compile(r'^[+-]\s*"?version"?\s*[=:]', re.M)
HOLD_LABELS = {"hold", "do not merge", "do-not-merge", "needs ch", "waiting on ch", "wip"}
LINT = re.compile(r"\b(lint|ruff|flake8|eslint|format)\b", re.I)
TEST = re.compile(r"\b(test|tests|pytest)\b", re.I)
THREADS = """query($owner: String!, $name: String!, $pr: Int!) {
  repository(owner: $owner, name: $name) { pullRequest(number: $pr) {
    reviewThreads(first: 100) { nodes { isResolved isOutdated
      comments(first: 50) { nodes { databaseId author { login } } } } } } } }"""
KEEP_DAYS = 3  # events kept for the ping
ROBOT_LABELS = {"good first issue", "help wanted", "bot-autofix", "pf-bot", "trawl-bot"}
CH_LABELS = {"needs ch", "waiting on ch", "decision", "hold"}
CH_WORDS = re.compile(r"\b(secrets?|tokens?|permissions?|billing|deploy|release|password|sudo|sign[- ]in|approve)\b", re.I)
STANDING = re.compile(r"\b(ledger|live log|handoff|night shift log|night shift report)\b", re.I)
# CodeRabbit's newer layout writes its findings into the review body, one <li> each, with no thread to resolve
FINDING = re.compile(r"<li>(.*?)<!-- cr-comment:v1:([0-9a-f]+) -->", re.S)
OLD_LAYOUT = re.compile(r"(?:Outside diff range|Nitpick|Duplicate) comments \((\d+)\)")
ARCH = re.compile(r"<!-- actionable-architecture-row:start -->(.*?)<!-- actionable-architecture-row:end -->", re.S)
TAG = re.compile(r"<[^>]+>")
PROMPT = re.compile(r"```\n(.*?)\n```", re.S)
QUIET_MINUTES = 20  # after a push: a Claude thread may still be working on it, and CodeRabbit's full review lands
# what CH does about each kind of hold, said first in his ping (the reason follows)
ACTS = (("site repo", "Merge or close it yourself (a merge deploys)"), ("labeled", "Lift the label or close it"),
        ("needs CH's OK", "OK it in your own words"), ("that's a release", "Plan the release"),
        ("first CI run", "Approve its first CI run"))
SITE_REPOS = ("connabyss/connabyss.github.io",)
# Proof Gate (bite .github/workflows/proof-gate.yml), our own reviewer. Its comment's header counts proven bugs.
PROOF_GATE_MARK = "<!-- proof-gate -->"
PROOF_GATE_BUGS = re.compile(r"\*\*(\d+) proven bugs?\*\*")
ISSUE_PAGES = 10  # 1,000 open issues and PRs per repo


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stamp(text):
    """GitHub's "2026-12-02T06:20:11Z" as seconds; 0 when missing."""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() if text else 0.0


def ours(p, repo, owner):
    """Opened by the owner or our own bots, from a branch in the same repo: code we wrote, so it may be run and
    pushed to. Anything else is an outside contributor's."""
    who = (p.get("user") or {}).get("login", "")
    head_repo = ((p.get("head") or {}).get("repo") or {}).get("full_name", "")
    return (who.lower() == owner or who in OUR_BOTS) and head_repo.lower() == repo.lower()


def ch_files(files):
    """The first file in the diff that only CH may OK, or a version bump, as a reason; "" when there's none."""
    for f in files:
        name = f.get("filename", "")
        for path in (name, f.get("previous_filename") or ""):  # a rename out of .github/ still touches it
            if path and any(path.startswith(p) if p.endswith("/") else path == p for p in CH_PATHS):
                return f"touches {path}, which needs CH's OK in his own words"
        if name.rsplit("/", 1)[-1] in VERSION_FILES and VERSION_LINE.search(f.get("patch") or ""):
            return f"changes the version in {name}: that's a release, CH's call"
    return ""


def check_state(runs, total, statuses=()):
    """("green" | "red" | "waiting", names of red checks), from check runs and commit statuses (the older kind,
    which some services still post: the check-runs list never shows them). A listing it couldn't read to the end
    is waiting."""
    if not runs or len(runs) < total or any(r.get("status") != "completed" for r in runs) \
            or any(s.get("state") == "pending" for s in statuses):
        return "waiting", []
    red = sorted({r.get("name", "?") for r in runs if r.get("conclusion") not in GREEN}
                 | {s.get("context", "?") for s in statuses if s.get("state") != "success"})
    return ("red", red) if red else ("green", [])


def proof_gate_state(runs):
    """Proof Gate's verdict on a commit, from its check run: None (it hasn't started, or this repo has none),
    "waiting", "reviewed" (it finished: green, or red on a proven bug or no reachable model) or "skipped".

    A reused workflow's check run is named "<caller job> / Proof Gate", so the name only has to end with it. The
    newest run wins (a re-run). "skipped", "neutral" and "cancelled" are not a review: a skipped review must never
    read as a green light (CH 12-12)."""
    mine = [r for r in runs if (r.get("name") or "") == "Proof Gate" or (r.get("name") or "").endswith("/ Proof Gate")]
    if not mine:
        return None
    last = max(mine, key=lambda r: int(r.get("id") or 0))
    if last.get("status") != "completed":
        return "waiting"
    return "reviewed" if last.get("conclusion") in ("success", "failure") else "skipped"


def proof_gate_run(runs):
    """The Actions run id behind the newest Proof Gate check run (from its details_url), or None."""
    mine = [r for r in runs if is_proof_gate(r.get("name") or "")]
    if not mine:
        return None
    m = re.search(r"/actions/runs/(\d+)", max(mine, key=lambda r: int(r.get("id") or 0)).get("details_url") or "")
    return m.group(1) if m else None


def proof_gate_bugs(comments, run=None):
    """Proven bugs in Proof Gate's own comment (a bot's, with its mark): a number, or None when there's no comment or
    it says it couldn't reach a reviewer. Its practice runs post nothing, so this is None until it's live.

    With run (the Actions run id of the head's Proof Gate check), only a comment that links that same run counts: a
    count left over from an older run must never be pinned on a newer red (CodeRabbit on bite 471)."""
    for c in reversed(comments):
        body = c.get("body") or ""
        if PROOF_GATE_MARK in body and ((c.get("user") or {}).get("type") == "Bot"
                                        or ((c.get("user") or {}).get("login") or "").endswith("[bot]")):
            if run and f"/actions/runs/{run})" not in body:
                return None  # its newest comment is about another run: unknown, not that run's count
            if "**No proven bugs**" in body:
                return 0
            m = PROOF_GATE_BUGS.search(body)
            return int(m.group(1)) if m else None
    return None


def is_proof_gate(name):
    return name == "Proof Gate" or name.endswith("/ Proof Gate")


def review_wait(f, cfg):
    """None when the head commit has had its review, else (bucket, why, needs). The reviewer is CodeRabbit until
    cfg["reviewer"] is "proof_gate" (the switch, CH's plan 12-13): then only Proof Gate's finished check counts."""
    if cfg.get("reviewer") != "proof_gate":
        if f["coderabbit"]:
            return None
        return ("wait", "waiting for CodeRabbit to review the newest commit" if f.get("stale_review")
                else "waiting for CodeRabbit's review", None)
    state = f.get("proof_gate")
    if state == "reviewed":
        return None
    if state == "skipped":
        return ("hold", "Proof Gate skipped this commit, so nothing reviewed it", "claude")
    return ("wait", "waiting for Proof Gate to review the newest commit", None)


def proof_gate_red(f, red):
    """Proof Gate is the red check: (why, needs). A proven bug is the author's to fix on an outside PR; a red with no
    proven bug (no model reached, or a broken run) is ours, never the contributor's."""
    if not any(is_proof_gate(n) for n in red):
        return None
    bugs = f.get("proof_gate_bugs")
    if bugs:
        return (f"Proof Gate proved {bugs} bug{'s' if bugs > 1 else ''}: see its comment",
                "claude" if f["ours"] else "author")
    return ("Proof Gate is red without a proven bug (it couldn't review): rerun it", "claude")


def asked_for_changes(reviews):
    """Who still has "changes requested" on it: each reviewer's latest review that's a verdict (a plain comment
    doesn't lift one). The same rule as the night-shift kit's latest_reviews."""
    last = {}
    for r in sorted(reviews, key=lambda r: r.get("submitted_at") or ""):
        if r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            last[(r.get("user") or {}).get("login", "")] = r.get("state")
    return sorted(who for who, state in last.items() if state == "CHANGES_REQUESTED")


def coderabbit_notes(reviews, comments, answerers):
    """CodeRabbit findings nobody answered: [{"id", "title", "file", "prompt"}].

    CodeRabbit now writes its findings into the review body (bite PR 395 had 8 and not one thread), so "no open
    thread" no longer means "nothing open". Each review's findings count until someone in answerers (the owner, our
    bots, or an outside PR's author) comments after that review: the repos' rule is that every bot comment is fixed
    or answered, and plain code can't tell fixed, so it waits for the answer. The older layout's
    "Nitpick comments (N)" sections count too, as one finding each, and so do its architecture findings (rows with
    no id). Night shift comments don't count as answers."""
    said = [stamp(c.get("created_at")) for c in comments
            if ((c.get("user") or {}).get("login") or "").lower() in {a.lower() for a in answerers}
            and "<!-- night-shift:" not in (c.get("body") or "")]
    out = []
    for r in reviews:
        if (r.get("user") or {}).get("login") != night_suggest.BOT:
            continue
        when, body = stamp(r.get("submitted_at")), r.get("body") or ""
        if any(t > when for t in said):
            continue
        for item, fid in FINDING.findall(body):
            strong = re.search(r"<strong>(.*?)</strong>", item, re.S)
            code = re.search(r"<code>(.*?)</code>", item, re.S)
            prompt = PROMPT.search(item)
            out.append({"id": fid, "title": html.unescape(TAG.sub("", strong.group(1))).strip() if strong
                        else "a finding", "file": html.unescape(TAG.sub("", code.group(1))).strip() if code else "",
                        "prompt": prompt.group(1).strip()[:2000] if prompt else ""})
        for row in ARCH.findall(body):  # architecture findings: no id and no file, keyed by their own text
            text = html.unescape(TAG.sub("", row)).strip()
            out.append({"id": "arch-" + str(abs(hash(text))), "title": text[:120], "file": "", "prompt": text[:2000]})
        for n in OLD_LAYOUT.findall(TAG.sub("", body)):
            out += [{"id": f"{r.get('id')}-{k}", "title": "a nitpick or outside-diff note", "file": "", "prompt": ""}
                    for k in range(int(n))]
    return list({x["id"]: x for x in out}.values())


def act(why):
    """The one thing CH does about a hold, said first in his ping."""
    return next((a for key, a in ACTS if key in why), "Decide")


def open_threads(threads):
    """Review threads still open. GitHub won't merge with one open (the repos require resolved threads), so an
    answer alone isn't enough: someone has to resolve it."""
    return [t for t in threads if not t.get("isResolved")]


def sort(f, cfg, now=None):
    """One pull request's bucket from its facts. Pure, so the tests can walk every rule.
    Returns {"bucket": merge|fix|wait|hold, "why": plain words, "fix": suggest|notes|lint|test|update|None,
    "needs": "ch"|"claude"|"author"|None}.

    needs says who has to move it. "ch" is only what CH alone may do (the site, a hold label, his files, a
    release, a first-time contributor's first CI run): those reach his phone. "claude" is what the next Claude
    session handles (a conflict on ours, a red check no machine fixes, review notes, an outside PR ready for its
    review). "author" is an outside contributor's turn."""
    def out(bucket, why, fix=None, needs=None, kind=None):
        return {"bucket": bucket, "why": why, "fix": fix, "needs": needs, "kind": kind}

    if f["never"]:
        return out("hold", "site repo: a merge there deploys, so it's always CH's call", needs="ch", kind="site")
    if f["draft"]:
        return out("hold", "a draft: not marked ready yet")
    labels = {x.lower() for x in f["labels"]}
    if labels & HOLD_LABELS:
        return out("hold", f"labeled {sorted(labels & HOLD_LABELS)[0]!r}", needs="ch", kind="label")
    reason = ch_files(f["files"])
    if reason:
        return out("hold", reason, needs="ch", kind="ch_files")
    default = f.get("default_branch") or "main"
    if f.get("base", default) != default:
        return out("hold", f"targets {f['base']}, not {default}", needs="author" if not f["ours"] else "claude")
    asked = f.get("changes_requested") or []
    if asked:
        return out("hold", f"@{asked[0]} asked for changes", needs="author" if not f["ours"] else "claude")
    if f["mergeable_state"] == "dirty":
        return out("hold", "merge conflict with main", needs="author" if not f["ours"] else "claude")
    state, red = f["checks"]
    notes = f.get("notes") or []
    said = f"CodeRabbit left {len(notes)} note{'s' if len(notes) > 1 else ''} nobody has answered yet"
    if not f["ours"]:
        if f.get("ci_approval"):
            return out("hold", "first-time contributor: GitHub waits for a maintainer to approve the first CI run",
                       needs="ch", kind="ci")
        if state == "red":
            gate = proof_gate_red(f, red)
            if gate:
                return out("hold", f"outside contributor: {gate[0]}", needs=gate[1])
            return out("hold", f"outside contributor: {red[0]} is red", needs="author")
        if state == "waiting":
            return out("wait", "CI still running")
        waiting = review_wait(f, cfg)
        if waiting:
            return out(waiting[0], waiting[1], needs=waiting[2])
        if f["threads"]:
            return out("hold", "outside contributor: an open review comment", needs="author")
        if notes:
            return out("hold", f"outside contributor: {said}", needs="author")
        if not cfg.get("auto_merge_outside"):
            return out("hold", "outside contributor, all green: ready for its review", needs="claude", kind="review")
    if state == "waiting":
        return out("wait", "CI still running")
    if f["suggestions"]:
        return out("fix", "CodeRabbit left an exact suggestion", "suggest")
    if state == "red":
        gate = proof_gate_red(f, red)
        if gate:
            return out("hold", gate[0], needs=gate[1])
        if all(LINT.search(n) for n in red):
            return out("fix", f"{red[0]} is red", "lint")
        if f["ours"] and any(TEST.search(n) for n in red) and f.get("testable"):
            return out("fix", f"{red[0]} is red", "test")
        return out("hold", f"{red[0]} is red", needs="claude")
    waiting = review_wait(f, cfg)
    if waiting:
        return out(waiting[0], waiting[1], needs=waiting[2])
    if f["threads"]:
        return out("hold", "an open review comment with no exact suggestion", needs="claude")
    if notes:
        if f["ours"] and f.get("notes_fix") and any(n["prompt"] for n in notes):
            return out("fix", said, "notes")
        return out("hold", f"{said}: fix or answer them", needs="claude")
    if f["behind"] > 0:
        if f["ours"]:
            return out("fix", f"{f['behind']} commit(s) behind main", "update")
        return out("hold", f"outside contributor, {f['behind']} commit(s) behind main", needs="author")
    quiet = cfg.get("quiet_minutes", QUIET_MINUTES)
    if now is not None and f.get("pushed") and now - f["pushed"] < float(quiet) * 60:
        return out("wait", f"last push {int((now - f['pushed']) // 60)} min ago; waits {quiet} in case someone's "
                   "still on it")
    if f["mergeable_state"] != "clean":
        return out("wait", f"GitHub says {f['mergeable_state']!r}, not clean")
    return out("merge", "every box checked")


def read(gh, path):
    """gh.get, or GitHub's public API when the app's token may not read it (the app may lack Commit statuses or
    Actions read; every night_sort repo is public). Raises if both fail: the caller then skips the PR this pass."""
    try:
        return gh.get(path) or {}
    except (urllib.error.URLError, OSError, ValueError, PermissionError):
        req = urllib.request.Request(f"https://api.github.com{path}", headers={
            "Accept": "application/vnd.github+json", "User-Agent": "night-clerk"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))


def commit_statuses(gh, repo, sha):
    """Every commit status on a commit (up to 1,000). One it couldn't read to the end comes back with a pending
    stand-in, so check_state says "waiting", never green on a short list."""
    out, page = [], 1
    while True:
        got = read(gh, f"/repos/{repo}/commits/{sha}/status?per_page=100&page={page}")
        out += got.get("statuses") or []
        total = int(got.get("total_count") or 0)
        if len(out) >= total or not got.get("statuses"):
            break
        if page >= 10:
            return out + [{"context": f"{total - len(out)} statuses not read", "state": "pending"}]
        page += 1
    if len(out) < total:
        out.append({"context": f"{total - len(out)} statuses not read", "state": "pending"})
    return out


def check_runs(gh, repo, sha):
    """Every check run on a commit (up to 1,000) and GitHub's total. Shared with night_fix.py's watch."""
    runs, total, page = [], 0, 1
    while True:
        got = gh.get(f"/repos/{repo}/commits/{sha}/check-runs?per_page=100&page={page}") or {}
        runs += got.get("check_runs") or []
        total = max(total, int(got.get("total_count") or 0))
        if len(runs) >= total or not got.get("check_runs") or page >= 10:
            return runs, total
        page += 1


def facts(gh, repo, p, owner, never, testable, notes_fix=False):
    """Everything sort() needs about one pull request, read from GitHub."""
    pr, sha = p["number"], p["head"]["sha"]
    full = gh.get(f"/repos/{repo}/pulls/{pr}")  # the list leaves out mergeable_state
    runs, total = check_runs(gh, repo, sha)
    statuses = commit_statuses(gh, repo, sha)
    reviews = gh.pages(f"/repos/{repo}/pulls/{pr}/reviews")
    talk = gh.pages(f"/repos/{repo}/issues/{pr}/comments")
    author = ((full.get("user") or {}).get("login") or "").lower()
    # CodeRabbit reviews once per PR (no incremental reviews), so a later push needs a fresh "@coderabbitai review"
    coderabbit = any((r.get("user") or {}).get("login") == night_suggest.BOT and r.get("commit_id") == sha
                     for r in reviews)
    stale = not coderabbit and any((r.get("user") or {}).get("login") == night_suggest.BOT for r in reviews)
    name, number = repo.split("/")
    data = gh.graphql(THREADS, {"owner": name, "name": number, "pr": pr})
    nodes = (((data.get("repository") or {}).get("pullRequest") or {}).get("reviewThreads") or {}).get("nodes") or []
    threads = open_threads(nodes)
    open_ids = {c.get("databaseId") for t in threads for c in ((t.get("comments") or {}).get("nodes") or [])}
    is_ours = ours(full, repo, owner)
    answerers = {owner, author} | {b.lower() for b in night_suggest.OUR_BOTS}
    ci_approval = False
    if not is_ours and not runs:  # a first-time contributor's workflows sit unrun until a maintainer approves
        got = read(gh, f"/repos/{repo}/actions/runs?head_sha={sha}&status=action_required&per_page=1")
        ci_approval = int(got.get("total_count") or 0) > 0
    commit = gh.get(f"/repos/{repo}/commits/{sha}") or {}
    pushed = stamp((((commit.get("commit") or {}).get("committer") or {}).get("date")))
    sugs = []
    if is_ours and threads:  # an exact suggestion still on an open thread, pointing at the head commit
        comments = [c for c in gh.pages(f"/repos/{repo}/pulls/{pr}/comments") if c.get("id") in open_ids]
        sugs = night_suggest.suggestions(comments, sha)
    base = (full.get("base") or {}).get("ref", "main")
    default = (((full.get("base") or {}).get("repo") or {}).get("default_branch")) or "main"
    behind = int((gh.get(f"/repos/{repo}/compare/{base}...{sha}") or {}).get("behind_by") or 0)
    return {"repo": repo, "pr": pr, "sha": sha, "title": full.get("title", ""), "url": full.get("html_url", ""),
            "opened": stamp(full.get("created_at") or p.get("created_at")),
            "author": (full.get("user") or {}).get("login", ""), "never": repo.lower() in never,
            "draft": bool(full.get("draft")), "labels": [x.get("name", "") for x in full.get("labels") or []],
            "files": gh.pages(f"/repos/{repo}/pulls/{pr}/files", 30), "mergeable_state": full.get("mergeable_state"),
            "checks": check_state(runs, total, statuses), "coderabbit": coderabbit,
            "proof_gate": proof_gate_state(runs), "proof_gate_bugs": proof_gate_bugs(talk, proof_gate_run(runs)), "threads": threads, "suggestions": sugs,
            "behind": behind, "ours": is_ours, "stale_review": stale, "branch": (full.get("head") or {}).get("ref", ""), "base": base,
            "testable": testable, "default_branch": default, "changes_requested": asked_for_changes(reviews),
            # a review list read to its 1,000 cap may hide an unanswered note: never read that as "none"
            "notes": coderabbit_notes(reviews, talk, answerers) + (
                [{"id": "cap", "title": "over 1,000 reviews: couldn't read them all", "file": "", "prompt": ""}]
                if len(reviews) >= 1000 else []), "ci_approval": ci_approval, "pushed": pushed,
            "notes_fix": notes_fix,
            # our own "@coderabbitai review" asks, so a spent one can be taken down (tidy_review_asks)
            "asks": [(c.get("id"), m.group(1)) for c in talk
                     if (c.get("user") or {}).get("login") in night_suggest.OUR_BOTS
                     for m in [re.search(r"<!-- night-shift:review (\w+) -->", c.get("body") or "")] if m]}


def ask_review(gh, f, dry_run, log, stopped):
    """CodeRabbit reviewed an older commit: ask it once for this one (one comment per head commit)."""
    repo, pr = f["repo"], f["pr"]
    mark = f"<!-- night-shift:review {f['sha']} -->"
    if any(mark in (c.get("body") or "") for c in gh.pages(f"/repos/{repo}/issues/{pr}/comments")):
        return False
    if dry_run or stopped():
        return False
    gh.call("POST", f"/repos/{repo}/issues/{pr}/comments", {"body": f"@coderabbitai review\n\n{mark}"})
    log(f"night shift: asked CodeRabbit to review {repo}#{pr} at {f['sha'][:7]}")
    return True


def tidy_review_asks(gh, f, dry_run, log, stopped):
    """Take down our "@coderabbitai review" asks once they're spent: CodeRabbit has reviewed the head commit, or the
    ask was for an older commit. A stranger's PR shouldn't keep a pile of robot pings (fluff audit 12-11). The one ask
    for an unreviewed head stays until CodeRabbit answers it."""
    spent = [cid for cid, sha in f.get("asks") or [] if cid and (f.get("coderabbit") or sha != f["sha"])]
    for cid in spent:
        if dry_run or stopped():
            return
        gh.call("DELETE", f"/repos/{f['repo']}/issues/comments/{cid}")
        log(f"night shift: took down a spent CodeRabbit ask on {f['repo']}#{f['pr']}")


def plain_why(why):
    """The board's reason, said to the contributor: "outside contributor: X is red" -> "X is red". The label is for
    the board; in a sentence to the person it read as a leaked field (12-11, bite PR 414)."""
    return re.sub(r"^outside contributor[,:]\s*", "", why)


# The robot team's shared rules (bite .github/team.py; copied here because the PC runs only bot/): a newcomer's pull
# request gets at most BUDGET comments from our robots, and a robot reads the team log before it posts.
BUDGET = 2
OUR_ROBOTS = {"github-actions[bot]", "night-clerk-bite[bot]", "connabyss-bots[bot]"}


def robot_count(comments):
    return sum(1 for c in comments if ((c.get("user") or {}).get("login") or "") in OUR_ROBOTS)


def team_log(gh, repo="connabyss/bite"):
    """The team log's rows (log.jsonl on bite's `team` branch), or [] when it can't be read."""
    import base64
    try:
        cur = gh.get(f"/repos/{repo}/contents/log.jsonl?ref=team") or {}
        text = base64.b64decode(cur.get("content") or "").decode("utf-8")
    except (OSError, ValueError, urllib.error.URLError):
        return []
    rows = []
    for ln in text.splitlines():
        try:
            rows.append(json.loads(ln))
        except ValueError:
            continue
    return rows


def greeted(rows, repo, pr, hours=24, now=None):
    """Another robot already said hello on this pull request lately (the welcome bot's first-PR hello)."""
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return any(r.get("repo") == repo and r.get("item") == pr and r.get("kind") == "welcome"
               and r.get("when", "") >= since for r in rows)


# Checks that judge our own pages and robots (the Ship gate's "look"), not a contributor's code: a red one there is
# ours to fix, so it's never put on the contributor (bite PR 430, 12-12).
HOUSE_CHECKS = {"look"}


def red_on_main(gh, repo, branch="main"):
    """Names of checks that are red on the default branch too: those failures are ours, not the contributor's."""
    try:
        got = gh.get(f"/repos/{repo}/commits/{branch}/check-runs?per_page=100") or {}
    except (OSError, ValueError, urllib.error.URLError):
        return None
    return {r.get("name") for r in got.get("check_runs") or [] if r.get("conclusion") in ("failure", "timed_out")}


def outside_note(gh, f, verdict, dry_run, log, stopped=lambda: False):
    """One comment on an outside pull request that needs its author, edited in place; never twice for one commit.
    Quiet when a maintainer has spoken since their newest commit (a person's word beats the robot's), when every red
    check is ours (a house check, or red on main too), and when our robots already used the comment budget."""
    repo, pr = f["repo"], f["pr"]
    talk = gh.pages(f"/repos/{repo}/issues/{pr}/comments")
    if maintainer_spoke(talk, repo.split("/")[0], f.get("pushed") or 0):
        log(f"night shift: a maintainer has spoken on {repo}#{pr} since its newest commit, so no note")
        return False
    state, red = f.get("checks") or ("green", [])
    if state == "red" and " is red" in verdict["why"]:
        main = red_on_main(gh, repo, f.get("default_branch") or "main")
        if main is None:
            return False  # can't tell whose failure it is: say nothing rather than blame them
        theirs = [n for n in red if n not in HOUSE_CHECKS and n not in main]
        if not theirs:
            return False
        verdict = {**verdict, "why": f"the check named \"{theirs[0]}\" failed on your newest commit"}
    notes = "".join(f"\n- {n['title']}" + (f" (`{n['file']}`)" if n["file"] else "")
                    for n in (f.get("notes") or [])[:5] if "CodeRabbit" in verdict["why"])
    if notes:
        notes = ("\n\nCodeRabbit's notes are in its review above:" + notes + "\n\nOnce you've pushed fixes, "
                 "leave one reply here saying what you fixed and why you skipped any: the reply is what counts, a "
                 "push alone doesn't.")
    why = plain_why(verdict["why"])
    body = (f"Hi @{f['author']}! Quick heads-up: {why}. Nothing is merged while that's open. Once it's sorted, "
            f"a person reviews it.{notes}\n\n(This note comes from a plain script on the maintainer's PC, not an AI.)"
            f"\n\n{SORT_MARK} {f['sha']}")
    mine = [c for c in talk if SORT_MARK in (c.get("body") or "") and (c.get("user") or {}).get("type") == "Bot"]
    if not mine and robot_count(talk) >= BUDGET:
        return False  # the 2-comment budget for a newcomer's pull request is spent
    if mine and f["sha"] in mine[-1]["body"] and why in mine[-1]["body"]:
        return False
    if dry_run:
        log(f"night shift (dry run): would note {repo}#{pr} for its author: {verdict['why']}")
        return False
    if stopped():
        return False
    if mine:
        gh.call("PATCH", f"/repos/{repo}/issues/comments/{mine[-1]['id']}", {"body": body})
    else:
        gh.call("POST", f"/repos/{repo}/issues/{pr}/comments", {"body": body})
    log(f"night shift: told the author of {repo}#{pr}: {verdict['why']}")
    return True


HELLO_MARK = "<!-- night-shift:hello -->"
HELLO = {
    "review": ("Thanks for this! Everything is green and CodeRabbit has had its look, so it's in line for a "
               "maintainer review. Nothing for you to do right now; the answer comes here."),
    "ci": ("Thanks for this! GitHub asks a maintainer to approve the first CI run for a new contributor, so the "
           "checks haven't started yet. That's on our side, nothing for you to do; the maintainer gets a ping."),
    "ch_files": ("Thanks for this! It changes files the maintainer signs off on himself (CI setup, project rules or "
                 "a release), so it waits for his OK. Nothing for you to do; he gets a ping."),
    "label": ("Thanks for this! The maintainer put a hold on it for now, so it waits for him. Nothing for you to do "
              "right now; the answer comes here."),
    "site": ("Thanks for this! A merge here goes live on the website, so the maintainer merges it himself. Nothing "
             "for you to do; he gets a ping."),
}


def outside_hello(gh, f, verdict, dry_run, log, stopped=lambda: False):
    """An outside pull request that's waiting on us, not on its author, gets one short holding reply, so nobody
    meets silence. One per pull request for each kind of wait (a new push doesn't repeat it); never on ours."""
    text = HELLO.get(verdict.get("kind"))
    if f["ours"] or not text or verdict["bucket"] != "hold":
        return False
    repo, pr = f["repo"], f["pr"]
    mark = f"{HELLO_MARK} {verdict['kind']}"
    talk = gh.pages(f"/repos/{repo}/issues/{pr}/comments")
    if any(mark in (c.get("body") or "") for c in talk):
        return False
    if maintainer_spoke(talk, repo.split("/")[0], f.get("pushed") or 0):
        log(f"night shift: a maintainer has spoken on {repo}#{pr} since its newest commit, so no holding reply")
        return False
    welcomed = any("<!-- welcome:first-pr -->" in (c.get("body") or "")  # live, before the log has it; only the
                   and (c.get("user") or {}).get("login") == "github-actions[bot]" for c in talk)  # welcome bot's own
    if welcomed or robot_count(talk) >= BUDGET or greeted(team_log(gh), repo, pr):  # bite 413: two hellos in 25 min
        log(f"night shift: {repo}#{pr} was already greeted or has {BUDGET} robot comments, so no holding reply")
        return False
    if dry_run:
        log(f"night shift (dry run): would post a holding reply on {repo}#{pr}: {verdict['why']}")
        return False
    if stopped():
        return False
    gh.call("POST", f"/repos/{repo}/issues/{pr}/comments",
            {"body": f"Hi @{f['author']}! {text}\n\n<sub>The bot that sorts the maintainer's pull requests: plain "
                     f"code, no AI judging your code.</sub>\n\n{mark}"})
    log(f"night shift: holding reply on {repo}#{pr} ({verdict['why']})")
    return True


def merge(gh, f, dry_run, log, stopped):
    """Merge one pull request in the merge bucket, pinned to the commit sort() saw. Returns True if merged."""
    if f["never"] or f["bucket"] != "merge":
        raise PermissionError(f"night shift may not merge {f['repo']}#{f['pr']}")
    if dry_run:
        log(f"night shift (dry run): would merge {f['repo']}#{f['pr']} at {f['sha'][:7]}")
        return False
    if stopped():
        return False
    now = gh.get(f"/repos/{f['repo']}/pulls/{f['pr']}")  # retargeted since the sort? its checks were for another base
    if (now.get("base") or {}).get("ref") != f["base"] or (now.get("head") or {}).get("sha") != f["sha"]:
        log(f"~ night shift: {f['repo']}#{f['pr']} changed base or head since it was sorted; not merged this pass")
        return False
    if stopped():  # the switch may have gone on while that read waited
        return False
    gh.call("PUT", f"/repos/{f['repo']}/pulls/{f['pr']}/merge", {"merge_method": "squash", "sha": f["sha"]})
    log(f"night shift: merged {f['repo']}#{f['pr']} at {f['sha'][:7]} (sorted it itself)")
    return True


def busy(st, repo, pr):
    """A write on this PR is still being watched: night_fix's fix_watch or night_suggest's suggest_watch. Both jobs
    check this before writing, so neither moves a branch the other may still have to put back."""
    return any(r.get("repo") == repo and r.get("pr") == pr
               for r in (st.get("fix_watch") or []) + (st.get("suggest_watch") or []))


def event(st, now, kind, f, note=""):
    st.setdefault("events", []).append({"t": now, "kind": kind, "repo": f["repo"], "pr": f["pr"],
                                        "title": f.get("title", ""), "url": f.get("url", ""), "note": note})
    st["events"] = [e for e in st["events"] if e["t"] > now - KEEP_DAYS * 86400]


def run(cfg, st, now, log, gh_for, fixer, stopped, never, owner, testable=lambda repo: False,
        notes_fix=lambda repo: False, clock=None):
    """One sort pass over every repo. gh_for(repo) is the night shift's client (may merge, update a branch, ask
    GraphQL); fixer(f, verdict) runs night_fix.py on one of our own pull requests and
    returns {"kind", "line"} or None.
    Saves the buckets in st["sorted"] for the ping. Returns lines for the night shift log."""
    every = float(cfg.get("sort_every_minutes") or 30) * 60
    if now < float(st.get("next_sort") or 0):
        return []
    st["next_sort"] = now + every
    dry_run, lines, board = bool(cfg.get("dry_run", True)), [], []
    clock = clock or (lambda: now)  # the live bot passes time.time: earlier jobs in a pass can take many minutes
    keep = set()  # seen_heads entries to keep: every PR in a listing that read, plus every repo that didn't
    for repo in cfg.get("night_sort_repos") or []:
        repo = repo.lower()
        try:
            gh = gh_for(repo)
            open_prs = gh.pages(f"/repos/{repo}/pulls?state=open&sort=created&direction=asc", 3)
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            log(f"~ night shift: couldn't list {repo}'s pull requests this pass: {e}")
            keep |= {k for k in st.get("seen_heads") or {} if k.startswith(repo + "#")}
            continue
        keep |= {f"{repo}#{p.get('number')}" for p in open_prs}
        merged = in_flight = False
        for p in open_prs:
            if stopped():
                return lines
            try:
                f = facts(gh, repo, p, owner, never, testable(repo), notes_fix(repo))
                # a commit's date can be days older than its push: the quiet clock also starts when a head is first
                # seen (the night-shift kit does the same)
                seen = st.setdefault("seen_heads", {})
                key = f"{repo}#{f['pr']}"
                if (seen.get(key) or [None])[0] != f["sha"]:
                    seen[key] = [f["sha"], clock()]
                f["pushed"] = max(f.get("pushed") or 0, seen[key][1])
                v = sort(f, cfg, clock())
                board.append({**{k: f.get(k) for k in ("repo", "pr", "title", "url", "author", "sha", "opened", "draft")},
                              **v})
                if v["bucket"] == "merge" and not merged:
                    if merge(gh, {**f, "bucket": v["bucket"]}, dry_run, log, stopped):
                        merged = True
                        event(st, now, "merged", f)
                        lines.append(f"merged {repo}#{f['pr']} at `{f['sha'][:7]}` (sorted it itself)")
                        board[-1]["bucket"] = "merged"
                elif v["fix"] == "notes" and {n["id"] for n in f["notes"]} <= set(st.get("notes_tried") or []):
                    # a notes fix already went in for these findings: a green push doesn't answer them, so it
                    # isn't tried again; a person (or Claude) answers or fixes them
                    board[-1].update(bucket="hold", fix=None, needs="claude", why=(
                        "the night shift already tried CodeRabbit's notes; they still need an answer"))
                elif v["bucket"] == "fix" and busy(st, repo, f["pr"]):
                    # our last fix there is still being watched (maybe owed an undo), by this sort or by the
                    # handoff's suggestion job: no new fix on top of it
                    board[-1].update(bucket="wait", why="waiting on CI for the night shift's last fix")
                elif v["bucket"] == "fix" and f"{repo}#{f['pr']}@{f['sha']}:{v['fix']}" in st.get("fix_tried", []):
                    # tried at this exact commit and the tests said no: a person looks, no retry every pass
                    board[-1].update(bucket="hold", why=f"the night shift tried a {v['fix']} fix and the tests "
                                     "said no", needs="claude")
                elif v["bucket"] == "fix" and f["ours"] and not in_flight:
                    # one fix in flight per repo: an update or a pushed fix moves main's line for the rest
                    if dry_run:
                        log(f"night shift (dry run): would try a {v['fix']} fix on {repo}#{f['pr']}")
                        continue
                    got = fixer(f, v)  # {"kind": "pushed" | "fixed" | "fix_failed", "line": ...} or None
                    in_flight = got is not None  # a fixer that did nothing doesn't take the repo's one slot
                    if got and v["fix"] == "notes":  # tried once per finding, pushed or not
                        tried = st.setdefault("notes_tried", [])
                        tried += [n["id"] for n in f["notes"] if n["id"] not in tried]
                        del tried[:-500]
                    if not got and not stopped():
                        # nothing tried (no test command on this PC, or that kind of fix is off for this repo):
                        # a person looks, instead of "fix" sitting there every pass
                        board[-1].update(bucket="hold", fix=None, needs="claude", why=(
                            f"the night shift can't try a {v['fix']} fix here ({v['why']})"))
                    else:
                        lines.append(got["line"])
                        event(st, now, got["kind"], f, got["line"])
                        if got["kind"] == "fix_failed":
                            tried = st.setdefault("fix_tried", [])
                            tried.append(f"{repo}#{f['pr']}@{f['sha']}:{v['fix']}")
                            del tried[:-200]
                elif v["needs"] == "author" and cfg.get("outside_comments", True) and not f["ours"]:
                    outside_note(gh, f, v, dry_run, log, stopped)
                elif v["needs"] in ("ch", "claude") and cfg.get("outside_comments", True) and not f["ours"] \
                        and v["bucket"] == "hold":
                    outside_hello(gh, f, v, dry_run, log, stopped)
                elif v["bucket"] == "wait" and f.get("stale_review") and f["checks"][0] == "green" and \
                        cfg.get("review_asks", False) and (f["ours"] or cfg.get("outside_comments", True)):
                    # 12-12: off by default. The check-in thread is the only one who asks CodeRabbit for a
                    # review, once, on the final head; a second ask from here doubled it on bite 436.
                    ask_review(gh, f, dry_run, log, stopped)
                tidy_review_asks(gh, f, dry_run, log, stopped)
            except (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError) as e:
                log(f"~ night shift: {repo}#{p.get('number')} skipped this pass: {e}")
    st["sorted"] = {"t": now, "board": board}
    for key in [k for k in st.get("seen_heads") or {} if k not in keep]:
        del st["seen_heads"][key]  # closed or merged (a PR whose read failed this pass is still listed, so kept)
    return lines


# ---------------------------------------------------------------- bot-raised issues

def bot_issue(i):
    u = i.get("user") or {}
    return "pull_request" not in i and (u.get("type") == "Bot" or str(u.get("login", "")).endswith("[bot]"))


def sort_issue(repo, i, cfg):
    """robot / claude / ch for one bot-raised issue, with the reason. Pure."""
    labels = {str(x.get("name", "")).lower() for x in i.get("labels") or []}
    if repo in SITE_REPOS or labels & CH_LABELS:
        return "ch", "site repo (a fix there deploys)" if repo in SITE_REPOS else "labeled for you"
    if CH_WORDS.search(i.get("title") or ""):
        return "ch", "touches " + CH_WORDS.search(i["title"]).group(0).lower()
    if labels & ROBOT_LABELS:
        return "robot", "on the contributor shelf" if labels & {"good first issue", "help wanted"} else "a bot job has it"
    return "claude", "needs a Claude session"


class Public:
    """Read-only, no token: GitHub's public API, for a public repo the app isn't installed on (60 reads an hour)."""

    def pages(self, path, limit=10):
        out = []
        for page in range(1, limit + 1):
            sep = "&" if "?" in path else "?"
            req = urllib.request.Request(f"https://api.github.com{path}{sep}per_page=100&page={page}",
                                         headers={"Accept": "application/vnd.github+json",
                                                  "User-Agent": "night-clerk"})
            with urllib.request.urlopen(req, timeout=30) as r:
                got = json.loads(r.read().decode("utf-8"))
            out += got
            if len(got) < 100:
                return out
        return out

    def get(self, path):
        req = urllib.request.Request(f"https://api.github.com{path}",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "night-clerk"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))


def issues(cfg, st, now, log, gh_for, stopped=lambda: False, public=None):
    """Sort every open bot-raised issue, and list open PRs on pr_watch_repos (the profile and the site: our tools
    open those as CH, so nothing there ever notifies him). A repo the app can't read is read through the public
    API instead, and the ping says so. Saves st["issues"] = {"t", "board", "prs", "unread", "public"}."""
    if now < float(st.get("next_issue_sort") or 0):
        return
    st["next_issue_sort"] = now + float(cfg.get("sort_every_minutes") or 30) * 60
    skip = {(str(x.get("repo", "")).lower(), int(x.get("number") or 0))
            for x in (cfg.get("ping_issue") or {}, cfg.get("night_shift_issue") or {})}
    sort_repos = [r.lower() for r in cfg.get("issue_sort_repos") or []]
    pr_repos = [r.lower() for r in cfg.get("pr_watch_repos") or []]
    board, prs, unread, via_public = [], [], [], []
    for repo in dict.fromkeys(sort_repos + pr_repos):
        if stopped():
            return
        path = f"/repos/{repo}/issues?state=open&sort=created&direction=asc"
        try:
            found = gh_for(repo).pages(path, ISSUE_PAGES)
        except (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError) as e:
            try:
                found = (public or Public()).pages(path, ISSUE_PAGES)
                via_public.append(repo)
            except (urllib.error.URLError, OSError, ValueError, KeyError) as e2:
                log(f"~ night shift: couldn't read {repo}'s issues this pass: {e}; public read: {e2}")
                unread.append(repo)
                continue
        if len(found) >= ISSUE_PAGES * 100:  # the issues list holds PRs too: say it was cut short, never hide it
            log(f"~ night shift: {repo} has over {ISSUE_PAGES * 100} open issues and PRs; read only those")
            unread.append(f"{repo} (past the first {ISSUE_PAGES * 100})")
        for i in found:
            if "pull_request" in i:
                if repo in pr_repos:
                    prs.append({"repo": repo, "pr": i["number"], "title": i.get("title", ""),
                                "url": i.get("html_url", ""), "opened": stamp(i.get("created_at")),
                                "draft": bool(i.get("draft")), "author": (i.get("user") or {}).get("login", "")})
                continue
            if repo not in sort_repos or not bot_issue(i) or STANDING.search(i.get("title") or "") \
                    or (repo, i.get("number")) in skip:
                continue
            bucket, why = sort_issue(repo, i, cfg)
            board.append({"repo": repo, "pr": i["number"], "title": i.get("title", ""), "url": i.get("html_url", ""),
                          "bucket": bucket, "why": why, "opened": stamp(i.get("created_at"))})
    st["issues"] = {"t": now, "board": board, "prs": prs, "unread": unread, "public": via_public}


def age(seconds):
    h = int(seconds // 3600)
    return f"{h // 24} days" if h >= 48 else f"{h} h"


# ---------------------------------------------------------------- the fast lane

NUDGE_MARK = "<!-- night-shift:nudge -->"


def nudge_text(b, owner, files=""):
    """The fast-lane ping in plain words: whose PR it is, why only CH can move it, and what to do. Pure. Never
    guesses the author: a PR with no author on record is "This PR", and "your PR" only when CH really opened it
    (bite #384 assumed every watched PR was CH's, so an outside PR got "opened as you")."""
    who = (b.get("author") or "").strip()
    if who.lower() == owner.lower():
        whose = "Your PR"
    elif who:
        whose = f"{who}'s PR" if who.endswith("[bot]") else f"{who}'s PR (an outside contributor)"
    else:
        whose = "This PR"
    why, kind = b.get("why") or files or "", b.get("kind")
    path = re.search(r"touches (.+?), which needs", why)
    version = re.search(r"changes the version in (.+?): that's a release", why)
    if kind == "site" or (not b.get("bucket") and b.get("repo") in SITE_REPOS):
        reason, todo = "is on the site, where a merge deploys, so only you can merge it", "Merge or close it"
    elif path:
        reason, todo = f"changes {path.group(1)}, a file only you can OK", "Review it, then merge or close it"
    elif version:
        reason, todo = f"changes the version in {version.group(1)}, which makes a release", "Plan the release"
    elif kind == "label":
        reason, todo = f"is {why}, so the night shift won't touch it", "Lift the label or close it"
    elif kind == "ci":
        reason = "comes from a first-time contributor, and GitHub won't run its CI until you approve it"
        todo = "Approve its first CI run on the Checks tab"
    elif not b.get("bucket"):  # pr_watch_repos: nothing merges there by itself
        reason, todo = "is still open, and nothing on this repo merges by itself", "Merge or close it"
    else:
        reason, todo = f"is waiting on you ({why})" if why else "is waiting on you", act(why)
    note = " Our tools opened it under your name, so GitHub never notified you." \
        if whose == "Your PR" and not b.get("bucket") else ""
    return f"{whose} {reason}. {todo}.{note}"


def outside(b, owner):
    """A PR an outside person opened. Only those can need CH: since 12-10 Claude may merge any PR of ours (his
    login, our bots), so a nudge on one is noise (12-11: 18 nudges a day, every one on a PR the check-in merged)."""
    who = (b.get("author") or "").strip().lower()
    return bool(who) and who != owner.lower() and not who.endswith("[bot]")


def still_open(b, gh_for, public=None):
    """Read the PR fresh right before a nudge: the sort's list can be half an hour old (12-11: bite 417 got its
    nudge 26 minutes after it merged, and 8 of a day's 18 nudges landed on merged or closed PRs). None when it
    couldn't be read: then nobody is nudged this pass."""
    path = f"/repos/{b['repo']}/pulls/{b['pr']}"
    for reader in ("app", "public"):
        try:
            got = (gh_for(b["repo"]) if reader == "app" else public or Public()).get(path)
            return got.get("state") == "open" and not got.get("merged_at") and not got.get("draft")
        except (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError, AttributeError):
            continue
    return None


def nudge(cfg, st, now, log, gh_for, owner, stopped=lambda: False, public=None):
    """Don't make CH wait for 10 PM when only he can move an outside contributor's PR: one @mention per PR, once
    it has waited nudge_after_hours (1) and a fresh read says it's still open. Covers PRs held for his OK and every open PR on pr_watch_repos (the profile and
    the site, which nothing else ever notifies him about). On a repo the app can't comment on, the mention goes on
    the ping issue instead, with the link. Never repeated for the same PR. Returns the PRs it nudged."""
    after = float(cfg.get("nudge_after_hours", 1)) * 3600
    held = [b for b in (st.get("sorted") or {}).get("board") or [] if b.get("bucket") == "hold"
            and b.get("needs") == "ch"]
    watched = (st.get("issues") or {}).get("prs") or []
    done, out = st.get("nudged"), []
    if not isinstance(done, dict):  # {"repo#pr": last time it was a candidate}; an old list carries over
        done = st["nudged"] = {k: now for k in done or []}
    where = cfg.get("ping_issue") or cfg.get("night_shift_issue") or {}
    if not cfg.get("outside_comments", True):  # muted (CH 12-12): the Robot manager's daily note lists these instead
        return out
    for b in held + watched:
        key = f"{b['repo']}#{b['pr']}"
        if key in done:
            done[key] = now  # still waiting: keep the record as long as the PR keeps showing up
            continue
        if b.get("draft") or not b.get("opened") or now - b["opened"] < after or not outside(b, owner):
            continue
        fresh = still_open(b, gh_for, public)
        if fresh is None:
            log(f"~ night shift: couldn't check {key} is still open, so no nudge this pass")
            continue
        if not fresh:  # merged, closed or back to draft since the sort: nothing to ask now, and nothing recorded,
            continue   # so a PR that's reopened or marked ready again still gets its one nudge
        files = ""
        if not b.get("bucket") and b["repo"] not in SITE_REPOS:  # a watched PR: its files say why it needs CH
            path = f"/repos/{b['repo']}/pulls/{b['pr']}/files"
            for reader in ("app", "public"):
                try:
                    files = ch_files((gh_for(b["repo"]) if reader == "app" else public or Public()).pages(path, 3))
                    break
                except (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError):
                    continue
        said = nudge_text(b, owner, files)
        body = f"{said} {NUDGE_MARK}"  # no @: only the one daily note may ping CH (12-13, his Mentioned list)
        if cfg.get("dry_run", True):
            log(f"night shift (dry run): would nudge {owner} on {key}")
        else:
            if stopped():
                return out
            try:
                gh_for(b["repo"]).call("POST", f"/repos/{b['repo']}/issues/{b['pr']}/comments", {"body": body})
            except (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError) as e:
                if stopped():  # the switch may have gone on while that first try failed
                    return out
                if not where.get("repo"):
                    log(f"~ night shift: couldn't nudge on {key} and there's no ping issue: {e}")
                    continue
                gh_for(str(where["repo"]).lower()).call(
                    "POST", f"/repos/{str(where['repo']).lower()}/issues/{int(where['number'])}/comments",
                    {"body": f"{link(b)} {b.get('title', '')}: {said} {NUDGE_MARK}"})
            log(f"night shift: nudged {owner} on {key}")
        done[key] = now
        out.append(key)
    for key in [k for k, t in done.items() if t < now - 30 * 86400]:
        del done[key]  # gone from every list for a month: merged or closed long ago
    return out


# ---------------------------------------------------------------- the list for Claude

QUEUE_MARK = "<!-- night-shift:claude-queue -->"


def queue_body(board, now):
    """What the next Claude session should pick up, oldest first. Pure."""
    items = sorted((b for b in board if b.get("bucket") == "hold" and b.get("needs") == "claude"),
                   key=lambda b: b.get("opened") or 0)
    out = ["**For the next Claude session** (the night shift can't move these; CH isn't needed for them)", ""]
    out += [f"- {link(b)} {b.get('title', '')}: {b['why']}" for b in items] or ["- nothing right now"]
    out += ["", f"<sub>Updated in place by the night shift, {iso(now)}. A comment from the owner after a CodeRabbit "
            "review counts as the answer to its notes.</sub>", "", QUEUE_MARK]
    return "\n".join(out)


def claude_queue(cfg, st, now, log, gh_for, stopped=lambda: False):
    """Keep one bot comment on the handoff issue listing what's Claude's turn, edited only when the list changes
    (an edit never notifies anyone). Returns True when it wrote."""
    where = cfg.get("night_shift_issue") or cfg.get("ping_issue") or {}
    repo, number = str(where.get("repo", "")).lower(), int(where.get("number") or 0)
    board = (st.get("sorted") or {}).get("board")
    if not repo or number <= 0 or board is None:
        return False
    body = queue_body(board, now)
    key = f"{repo}#{number}\n" + "\n".join(x for x in body.splitlines() if not x.startswith("<sub>Updated"))
    if st.get("claude_queue") == key:
        return False
    if cfg.get("dry_run", True):
        log(f"night shift (dry run): would update the Claude list on {repo}#{number}:\n{body}")
        return False
    if stopped():
        return False
    gh = gh_for(repo)
    mine = [c for c in gh.pages(f"/repos/{repo}/issues/{number}/comments") if QUEUE_MARK in (c.get("body") or "")
            and (c.get("user") or {}).get("type") == "Bot"]
    if mine:
        gh.call("PATCH", f"/repos/{repo}/issues/comments/{mine[-1]['id']}", {"body": body})
    else:
        gh.call("POST", f"/repos/{repo}/issues/{number}/comments", {"body": body})
    st["claude_queue"] = key
    log(f"night shift: updated the list for Claude on {repo}#{number}")
    return True


# ---------------------------------------------------------------- the 10 PM ping

def local(now, cfg):
    off = cfg.get("utc_offset_hours")
    if off is None:
        return datetime.fromtimestamp(now)
    return datetime.fromtimestamp(now, timezone(timedelta(hours=off)))


def by(b, owner):
    """", by @someone" for a PR someone other than CH opened; "" for his own or when nobody's on record."""
    who = b.get("author") or ""
    return f", by {who}" if who and who.lower() != owner.lower() else ""


def link(x):
    short = x["repo"].split("/")[-1]
    return f"[{short} #{x['pr']}]({x['url']})" if x.get("url") else f"{short} #{x['pr']}"


def ping_body(owner, when, board, events, issue_board=(), unread=(), now=0, alert_hours=6, watch_prs=(),
              via_public=()):
    """The daily "where you're needed" comment. Pure, for the tests and the sample."""
    who = {"ch": "needs you", "claude": "needs Claude", "robot": "robots on it"}
    old = sorted((b for b in issue_board if now - b["opened"] > alert_hours * 3600),
                 key=lambda b: ("ch", "claude", "robot").index(b["bucket"]))
    needs = [b for b in board if b["bucket"] == "hold" and b.get("needs") == "ch"]
    author = [b for b in board if b["bucket"] == "hold" and b.get("needs") == "author"]
    claude = [b for b in board if b["bucket"] == "hold" and b.get("needs") == "claude"]
    held = [b for b in board if b["bucket"] == "hold" and not b.get("needs")]
    waiting = [b for b in board if b["bucket"] in ("wait", "fix")]
    merged = [e for e in events if e["kind"] == "merged"]
    fixed = [e for e in events if e["kind"] == "fixed"]
    failed = [e for e in events if e["kind"] == "fix_failed"]
    out = [f"@{owner} **Where you're needed** · {when}", ""]
    if needs:
        out += [f"**Needs you ({len(needs)})**", ""] + [f"- **{act(b['why'])}**: {link(b)} {b['title']} ({b['why']})"
                                                        for b in needs] + [""]
    if old or unread:
        out += [f"**Bot issues open over {alert_hours} h ({len(old)})**", ""]
        out += [f"- {link(b)} {b['title']}: {who[b['bucket']]} ({b['why']}), open {age(now - b['opened'])}"
                for b in old]
        out += [f"- couldn't read {r}'s issues (is the app installed there?)" for r in unread] + [""]
    if watch_prs:  # profile and site PRs: opened as CH, so GitHub never notifies him about them
        out += [f"**Open on profile and site ({len(watch_prs)})**", ""]
        out += [f"- {link(b)} {b['title']}{' (draft)' if b.get('draft') else ''}"
                f"{by(b, owner)}, open {age(now - b['opened'])}"
                for b in watch_prs] + [""]
    if via_public:
        out += ["<sub>Read through GitHub's public API (the Night Clerk app isn't installed there): "
                + ", ".join(via_public) + "</sub>", ""]
    tally = (f"Merged {len(merged)} · fixed {len(fixed)} · holding {len(needs) + len(author) + len(claude) + len(held)}"
             f" (yours {len(needs)}, Claude's {len(claude)}, contributors' {len(author)})")
    out += [tally, ""]
    sections = (("Merged since last ping", merged, lambda e: f"- {link(e)} {e['title']}"),
                ("Fixed by the night shift", fixed, lambda e: f"- {link(e)} {e['note']}"),
                ("Tried a fix, tests said no (nothing pushed)", failed, lambda e: f"- {link(e)} {e['note']}"),
                ("For the next Claude session", claude, lambda b: f"- {link(b)} {b['title']}: {b['why']}"),
                ("Waiting on the contributor", author, lambda b: f"- {link(b)} {b['why']}"),
                ("Held", held, lambda b: f"- {link(b)} {b['why']}"),
                ("In progress", waiting, lambda b: f"- {link(b)} {b['why']}"))
    for title, items, line in sections:
        if items:
            out += [f"<details><summary>{title} ({len(items)})</summary>", ""] + [line(x) for x in items] + [
                "", "</details>", ""]
    out += ["<sub>Night shift on the maintainer's PC. Plain code sorts and merges; the tests judge every fix. "
            "Off: a file named NIGHT_SHIFT_OFF in the Night Clerk folder.</sub>", "", PING_MARK]
    return "\n".join(out)


def ping(cfg, st, now, log, gh_for, owner, stopped):
    """Post the day's ping once, on the first pass at or after ping_hour. Skipped when there's nothing to say.
    RETIRED 12-11 (CH: "ok retire ping"): the robot manager's daily note (bite .github/front_desk.py) is the one
    robot ping now, so night_clerk.load_config sets night_ping to False."""
    if cfg.get("night_ping") is False:
        return None
    where = cfg.get("ping_issue") or cfg.get("night_shift_issue") or {}
    repo, number = str(where.get("repo", "")).lower(), int(where.get("number") or 0)
    t = local(now, cfg)
    day = t.strftime("%Y-%m-%d")
    if not repo or number <= 0 or t.hour < int(cfg.get("ping_hour", 22)) or st.get("last_ping_day") == day:
        return None
    since = float(st.get("last_ping") or now - 86400)
    events = [e for e in st.get("events") or [] if e["t"] > since]
    board = (st.get("sorted") or {}).get("board") or []
    got = st.get("issues") or {}
    alert = float(cfg.get("issue_alert_hours", 6)) * 3600
    old = [b for b in got.get("board") or [] if now - b["opened"] > alert]  # a fresh bot issue alone is no news
    # The ping buzzes CH's phone, so it only goes out when something needs HIM (12-11 structure audit: it had
    # @mentioned him to say "Nothing needs you tonight"). Merges, Claude's turn and profile PRs wait for a night
    # when he's needed; the board and the profile tiles show them meanwhile.
    mine = [b for b in board if b["bucket"] == "hold" and b.get("needs") == "ch"]
    if not mine and not any(b.get("bucket") == "ch" for b in old):
        st["last_ping_day"] = day  # last_ping stays put: the next real ping still lists tonight's merges
        return None
    when = t.strftime("%a %b %d, %I %p").replace(" 0", " ")
    body = ping_body(owner, when, board, events, got.get("board") or [], got.get("unread") or [], now,
                     float(cfg.get("issue_alert_hours", 6)), got.get("prs") or [], got.get("public") or [])
    if cfg.get("dry_run", True):
        log(f"night shift (dry run): would post tonight's ping on {repo}#{number}:\n{body}")
        st["last_ping_day"], st["last_ping"] = day, now
        return body
    if stopped():
        return None
    gh_for(repo).call("POST", f"/repos/{repo}/issues/{number}/comments", {"body": body})
    st["last_ping_day"], st["last_ping"] = day, now
    log(f"night shift: posted tonight's ping on {repo}#{number}")
    return body


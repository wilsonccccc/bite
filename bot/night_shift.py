"""Night shift: keeps CH's repos moving while Claude's usage is out for hours or days.

Claude is the only one who merges. Before it runs dry, it writes a handoff: every pull request it already checked,
pinned to the exact commit it checked, and how long the handoff lasts. While the handoff lasts, Night Clerk's PC
does three dull things and nothing else:

1. Merges a listed pull request only when every box is checked: it's still open and not a draft, its head is the
   exact commit in the handoff (any new push voids it), GitHub calls it "clean" (required checks and resolved
   threads), every check on that commit finished green, and CodeRabbit reviewed that commit. No model decides
   anything: it's plain code. Site repos (a merge there deploys) are never merged, listed or not.
2. Posts one honest holding reply on an open item labeled `doorbell`, so nobody who rang meets silence.
3. Writes down everything it did, in night_clerk.log and in one comment it keeps editing on the handoff issue,
   so Claude reads it on return.

The handoff: night_shift.json next to this file, or (so Claude can write it from the cloud) the newest comment by
the owner on the handoff issue that holds the line <!-- night-shift:handoff --> and one ```json block:

    {"until": "2026-12-10T12:00:00Z",
     "merge": [{"repo": "connabyss/bite", "pr": 375, "sha": "<the head commit Claude checked>", "base": "main",
                "why": "..."}],
     "holding_reply_repos": ["connabyss/bite"],
     "suggest": [{"repo": "connabyss/bite", "pr": 379, "sha": "<head commit>"}]}

"suggest" lists our own pull requests where CodeRabbit's exact suggestion blocks may be applied and kept only if CI
stays green (night_suggest.py). An expired handoff does nothing: Claude is back. Off: a file named NIGHT_SHIFT_OFF next to this one, or
jobs.night_shift false. Merging needs the app's "Contents: write" permission; without it GitHub says no and the
log says so.
"""
import json
import re
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

import night_fix
import night_sort
import night_suggest

HERE = Path(__file__).resolve().parent
OFF = "NIGHT_SHIFT_OFF"
HANDOFF_FILE = "night_shift.json"
HANDOFF_MARK = "<!-- night-shift:handoff -->"
LOG_MARK = "<!-- night-shift:log -->"
HOLD_MARK = "<!-- night-shift:holding -->"
NEVER = {"connabyss/connabyss.github.io"}  # merging there deploys the site: always CH's call (names kept lower case)
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SHA = re.compile(r"[0-9a-f]{40}")
GREEN = {"success", "skipped", "neutral"}
# the merge token only: reading the handoff, the log and holding replies use the bot's normal token, so an
# installation that only holds the handoff issue never needs Contents: write
PERMISSIONS = {"contents": "write", "pull_requests": "write", "checks": "read", "metadata": "read"}
PAGES = 10  # pages of 100 comments read on the handoff issue
HOLDING = ("Thanks for the ping! The maintainer's helper is away for a few hours. This is written down, and you'll "
           "get a real reply when it's back.")


def stamp(text):
    return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_handoff(text):
    """The handoff dict from a comment or file, or None. Anything malformed is dropped, never guessed at."""
    m = re.search(r"```json\s*\n(.*?)\n```", text, re.S)
    try:
        data = json.loads(m.group(1) if m else text)
        until = stamp(data["until"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    merge, holding = data.get("merge"), data.get("holding_reply_repos")
    if not isinstance(merge, list) or not isinstance(holding or [], list):
        return None  # "merge": 375 or a string: not a handoff anyone meant
    items = []
    for it in merge:
        try:
            # GitHub reads owner/name without case: keep them lower case so the site ban can't be spelled around
            repo, pr, sha = str(it["repo"]).lower(), int(it["pr"]), str(it["sha"]).lower()
        except (KeyError, TypeError, ValueError):
            continue
        if REPO.fullmatch(repo) and SHA.fullmatch(sha) and pr > 0:
            # the branch Claude checked it against: a pull request retargeted since keeps its sha but not its diff
            base = str(it.get("base") or "main")
            items.append({"repo": repo, "pr": pr, "sha": sha, "base": base,
                          "coderabbit": it.get("coderabbit", True) is not False})
    holds = [r.lower() for r in holding or [] if isinstance(r, str) and REPO.fullmatch(r)]
    return {"until": until, "merge": items, "holding_reply_repos": holds, "suggest": night_suggest.parse(data)}


def read_handoff(cfg, gh_for):
    """The local file first while it's readable and not expired, else the owner's newest marked comment on the
    handoff issue (an old or broken local file must not hide a newer handoff left there), else the local one."""
    local = HERE / HANDOFF_FILE
    mine = parse_handoff(local.read_text(encoding="utf-8")) if local.exists() else None
    if mine and mine["until"] > time.time():
        return mine
    where = cfg.get("night_shift_issue") or {}
    repo, number = str(where.get("repo", "")), int(where.get("number") or 0)
    if not REPO.fullmatch(repo) or number <= 0:
        return mine
    owner = repo.split("/")[0].lower()
    comments = gh_for(repo).pages(f"/repos/{repo}/issues/{number}/comments", PAGES)
    if len(comments) >= PAGES * 100:  # the newest handoff may be past what it read: an older one isn't the owner's word
        raise ValueError(f"{repo}#{number} has more comments than night shift reads; start a fresh handoff issue")
    for c in reversed(comments):
        if (c.get("user") or {}).get("login", "").lower() == owner and HANDOFF_MARK in (c.get("body") or ""):
            return parse_handoff(c["body"]) or mine
    return mine


class MergeOnly:
    """A GitHub client that may merge only the pull requests in the handoff, each only at its listed commit."""

    def __init__(self, gh, allowed):
        self.gh, self.allowed = gh, allowed  # {(repo, pr): sha}

    def get(self, path):
        return self.gh.get(path)

    def pages(self, path, limit=10):
        return self.gh.pages(path, limit)

    def merge(self, repo, pr, sha):
        repo = repo.lower()
        if self.allowed.get((repo, pr)) != sha or repo in NEVER:
            raise PermissionError(f"night shift may not merge {repo}#{pr} at {sha[:7]}")
        return self.gh.call("PUT", f"/repos/{repo}/pulls/{pr}/merge", {"merge_method": "squash", "sha": sha})


def ready(gh, item):
    """(True, "") when every box is checked, else (False, the first box that isn't)."""
    repo, pr, sha = item["repo"].lower(), item["pr"], item["sha"]
    if repo in NEVER:
        return False, "site repo: a merge there deploys, so it's always CH's call"
    p = gh.get(f"/repos/{repo}/pulls/{pr}")
    if p.get("state") != "open" or p.get("merged"):
        return False, "not open any more"
    if p.get("draft"):
        return False, "a draft"
    if (p.get("head") or {}).get("sha") != sha:
        return False, "new commits since Claude checked it"
    if (p.get("base") or {}).get("ref") != item.get("base", "main"):
        return False, f"it now targets {(p.get('base') or {}).get('ref')!r}, not {item.get('base', 'main')!r}"
    if p.get("mergeable_state") != "clean":
        return False, f"GitHub says {p.get('mergeable_state')!r}, not clean"
    runs, page, total = [], 1, 0
    while True:  # every check, not just the first 100: a red one on page 2 still counts
        got = gh.get(f"/repos/{repo}/commits/{sha}/check-runs?per_page=100&page={page}")
        runs += got.get("check_runs") or []
        total = max(total, int(got.get("total_count") or 0))
        if len(runs) >= total or not got.get("check_runs") or page >= 10:
            break
        page += 1
    if not runs:
        return False, "no checks ran"
    if len(runs) < total:  # a check it couldn't read might be red, so it doesn't count as green
        return False, f"read {len(runs)} of {total} checks"
    waiting = [r.get("name") for r in runs if r.get("status") != "completed" or r.get("conclusion") not in GREEN]
    if waiting:
        return False, f"check not green yet: {waiting[0]}"
    if item["coderabbit"]:
        reviews = gh.pages(f"/repos/{repo}/pulls/{pr}/reviews")
        if not any((r.get("user") or {}).get("login") == "coderabbitai[bot]" and r.get("commit_id") == sha
                   for r in reviews):
            return False, "no CodeRabbit review on that commit yet"
    # CodeRabbit's findings now sit in its review body with no thread, so "clean" can't see them: the same gate as
    # the sort, so a handoff never merges past notes nobody answered
    author = ((p.get("user") or {}).get("login") or "").lower()
    answerers = {author, "connabyss"} | {b.lower() for b in night_suggest.OUR_BOTS}
    notes = night_sort.coderabbit_notes(gh.pages(f"/repos/{repo}/pulls/{pr}/reviews"),
                                        gh.pages(f"/repos/{repo}/issues/{pr}/comments"), answerers)
    if notes:
        return False, f"CodeRabbit left {len(notes)} note(s) nobody has answered yet"
    return True, ""


def hold(gh, repo, dry_run, log, stopped=lambda: False):
    """One holding reply on each open doorbell item that has none and wasn't answered by the owner last. One item
    failing doesn't lose the replies already posted: they're returned for the log."""
    owner, done = repo.split("/")[0].lower(), []
    for item in gh.pages(f"/repos/{repo}/issues?state=open&labels=doorbell", limit=2):
        number = item["number"]
        try:
            comments = gh.pages(f"/repos/{repo}/issues/{number}/comments")
            # only a bot's marker counts: anyone can paste the marker into a comment
            if any(HOLD_MARK in (c.get("body") or "") and (c.get("user") or {}).get("type") == "Bot" for c in comments):
                continue
            if comments and (comments[-1].get("user") or {}).get("login", "").lower() == owner:
                continue  # already answered
            if stopped():
                break
            if dry_run:
                log(f"night shift (dry run): would post a holding reply on {repo}#{number}")
                continue
            gh.gh.call("POST", f"/repos/{repo}/issues/{number}/comments", {"body": f"{HOLDING}\n\n{HOLD_MARK}"})
            log(f"night shift: holding reply on {repo}#{number}")
            done.append(f"holding reply on {repo}#{number}")
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            log(f"~ night shift: holding reply skipped on {repo}#{number} this pass: {e}")
    return done


def write_log(cfg, gh_for, lines, now, dry_run):
    """Add what happened to the night shift's one log comment on the handoff issue (posted once, then edited)."""
    where = cfg.get("night_shift_issue") or {}
    repo, number = str(where.get("repo", "")), int(where.get("number") or 0)
    if dry_run or not lines or not REPO.fullmatch(repo) or number <= 0:
        return
    gh = gh_for(repo)
    mine = [c for c in gh.pages(f"/repos/{repo}/issues/{number}/comments") if LOG_MARK in (c.get("body") or "")
            and (c.get("user") or {}).get("login") == cfg.get("bot_login", "night-clerk-bite[bot]")]
    new = "\n".join(f"- {iso(now)} {x}" for x in lines)
    if mine:
        old = mine[-1]["body"].replace(LOG_MARK, "").rstrip()
        gh.gh.call("PATCH", f"/repos/{repo}/issues/comments/{mine[-1]['id']}", {"body": f"{old}\n{new}\n\n{LOG_MARK}"})
    else:
        gh.gh.call("POST", f"/repos/{repo}/issues/{number}/comments",
                   {"body": f"**Night shift log** (what ran while Claude was out)\n\n{new}\n\n{LOG_MARK}"})


def sorted_pass(cfg, st, now, log, token_for, issues, ask, clock=time.time):
    """The night shift's own sort (night_sort.py), its sandbox fixes (night_fix.py) and the 10 PM ping. Runs with or
    without a handoff: the sort writes its own merge list. Off: jobs.night_sort false, or the off switch."""
    if not cfg.get("jobs", {}).get("night_sort") or (HERE / OFF).exists():
        return []
    owner = str(cfg.get("owner") or "connabyss").lower()

    def stopped():
        return (HERE / OFF).exists()

    def fixer(f, verdict):
        gh = token_for(f["repo"])
        return night_fix.fix(f, verdict, gh, gh.token, cfg, ask or no_model, log, stopped, st)

    def testable(repo):  # a model test fix: needs the repo's test command AND model_fix on (off by default)
        got = (cfg.get("night_fix") or {}).get(repo) or {}
        return bool(got.get("test") and got.get("model_fix"))

    lines = []
    try:
        lines += night_fix.watch(token_for_any(token_for), lambda r: token_for(r).token, st, now, log, stopped, cfg) \
            if st.get("fix_watch") else []
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        log(f"~ night shift: fix watch skipped this pass: {e}")
    def notes_fix(repo):  # review text steering code that runs here: its own switch, off by default
        got = (cfg.get("night_fix") or {}).get(repo) or {}
        return bool(got.get("test") and got.get("notes_fix"))

    lines += night_sort.run(cfg, st, now, log, token_for, fixer, stopped, NEVER, owner, testable, notes_fix, clock)
    night_sort.issues(cfg, st, now, log, issues, stopped)  # bot-raised issues, for the ping
    try:  # what's Claude's turn, kept in one edited comment on the handoff issue for the next session
        night_sort.claude_queue(cfg, st, now, log, issues, stopped)
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        log(f"~ night shift: the list for Claude skipped this pass: {e}")
    try:  # the fast lane: a PR only CH can move, waiting over an hour, gets one @mention now
        night_sort.nudge(cfg, st, now, log, issues, owner, stopped)
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        log(f"~ night shift: the fast-lane nudge skipped this pass: {e}")
    try:
        night_sort.ping(cfg, st, max(now, clock()), log, issues, owner, stopped)
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        log(f"~ night shift: tonight's ping didn't go out this pass, will retry: {e}")
    return lines


def no_model(*_):
    raise OSError("no local model hooked up")


def token_for_any(token_for):
    """A client that reads any repo's pull requests with that repo's own token."""
    class Any:
        def get(self, path):
            return token_for("/".join(path.split("/")[2:4]).lower()).get(path)
    return Any()


def run(cfg, state, now, log, token_for, clock=time.time, issue_token_for=None, ask=None):
    """One pass. token_for(repo) gives the merge client (PERMISSIONS) for that repo; issue_token_for(repo) the normal
    one, used for the handoff, the log and holding replies. The off switch and the
    handoff's end are checked again, with a fresh clock, right before every write: stopping it stops new writes."""
    if not cfg.get("jobs", {}).get("night_shift") or (HERE / OFF).exists():
        return []
    issues = issue_token_for or token_for  # issue_token_for(repo): the normal token, no merge rights
    dry_run = bool(cfg.get("dry_run", True))
    st = state.setdefault("night_shift", {})
    for key, empty in (("merged", []), ("said", {}), ("pending", [])):
        st.setdefault(key, empty)
    own = sorted_pass(cfg, st, now, log, token_for, issues, ask, clock)
    try:
        handoff = read_handoff(cfg, issues)
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        log(f"~ night shift: couldn't read the handoff: {e}")
        return flush(cfg, issues, st, own, now, dry_run, log) if own else []
    if not handoff or max(now, clock()) > handoff["until"]:
        # no handoff, or it ran out: Claude's list is done. Log lines a failed update left behind still go out.
        # Suggestion commits still waiting on CI are handed back to Claude in the log, not touched.
        flush(cfg, issues, st, own + night_suggest.leftovers(st), now, dry_run, log)
        return own
    allowed = {(i["repo"], i["pr"]): i["sha"] for i in handoff["merge"]}

    def stopped():
        return (HERE / OFF).exists() or max(now, clock()) > handoff["until"]

    lines = own
    for item in handoff["merge"]:
        key = f"{item['repo']}#{item['pr']}@{item['sha']}"
        if key in st["merged"]:
            continue
        try:
            gh = MergeOnly(token_for(item["repo"]), allowed)
            ok, why = ready(gh, item)
            if ok and night_sort.busy(st, item["repo"].lower(), item["pr"]):
                # the night shift's own fix there is still watched (it may owe an undo): merging now would close
                # the PR and drop that undo
                ok, why = False, "the night shift's last fix there is still waiting on CI"
            if not ok:
                if st["said"].get(key) != why:  # say each reason once, not every five minutes
                    log(f"night shift: {item['repo']}#{item['pr']} waits: {why}")
                    st["said"][key] = why
                continue
            if dry_run:
                log(f"night shift (dry run): would merge {item['repo']}#{item['pr']} at {item['sha'][:7]}")
                continue
            if stopped():
                log("night shift: stopped (off switch, or the handoff ran out) before the next merge")
                break
            gh.merge(item["repo"], item["pr"], item["sha"])
            st["merged"].append(key)
            log(f"night shift: merged {item['repo']}#{item['pr']} at {item['sha'][:7]}")
            lines.append(f"merged {item['repo']}#{item['pr']} at `{item['sha'][:7]}`")
        except (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError) as e:
            log(f"~ night shift: {item['repo']}#{item['pr']} skipped this pass: {e}")
    owner = str((cfg.get("night_shift_issue") or {}).get("repo", "")).split("/")[0].lower()
    lines += night_suggest.run(lambda r: MergeOnly(token_for(r), {}), handoff.get("suggest", []), st, owner, NEVER,
                               dry_run, log, stopped)
    # muted (CH 12-12): no holding replies, which land on outside contributors' items; the daily note lists them
    for repo in handoff["holding_reply_repos"] if cfg.get("outside_comments", True) else []:
        try:
            lines += hold(MergeOnly(issues(repo), {}), repo, dry_run, log, stopped)
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            log(f"~ night shift: holding replies skipped on {repo} this pass: {e}")
    return flush(cfg, issues, st, lines, now, dry_run, log)


def flush(cfg, token_for, st, lines, now, dry_run, log):
    """Send log lines left from a failed update, then this pass's, to the handoff issue. Left-over lines go only to
    the issue they were meant for: if night_shift_issue changed since, they stay in the local log and are dropped."""
    where = cfg.get("night_shift_issue") or {}
    issue = f"{str(where.get('repo', '')).lower()}#{where.get('number') or 0}"
    if st["pending"] and st.get("pending_issue") not in (None, issue):
        log(f"~ night shift: dropped {len(st['pending'])} log line(s) meant for {st['pending_issue']}, not {issue}")
        st["pending"] = []
    lines = st["pending"] + lines
    try:
        write_log(cfg, lambda r: MergeOnly(token_for(r), {}), lines, now, dry_run)
        st["pending"], st["pending_issue"] = [], None
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        st["pending"], st["pending_issue"] = lines, issue  # sent on the next pass, so the issue log ends up complete
        log(f"~ night shift: couldn't update the log comment, will retry: {e}")
    return lines

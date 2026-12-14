"""Night shift, part two: applies CodeRabbit's exact suggestion blocks while Claude is out, and keeps them only if CI
stays green.

Claude lists the pull requests in the handoff, each pinned to the commit it checked:

    "suggest": [{"repo": "connabyss/bite", "pr": 379, "sha": "<head commit>"}]

For each one, on our own pull requests only (opened by the owner or our own bots, branch in the same repo, never the
site), Night Clerk takes every CodeRabbit review comment on that exact commit that holds one ```suggestion block,
puts those lines in place of the lines the comment points at, and commits each changed file to the branch. Plain
code, no model: a comment with no suggestion block, or two blocks, or lines that overlap another suggestion, is
skipped. On a later pass it looks at the checks on the new head: all green, it keeps the commit; anything red, it puts
every file back the way it was and leaves a note for Claude in the night shift log. A push by anyone else in between
means hands off: it leaves the branch alone and says so. Every write checks the off switch first, every commit is
checked to sit right on the head it expected, and a put-back that stops halfway picks up where it left off next pass.
A dry run writes nothing, watches included.
"""
import base64
import re
import urllib.error

BOT = "coderabbitai[bot]"
OUR_BOTS = {"connabyss-bots[bot]", "night-clerk-bite[bot]"}
GREEN = {"success", "skipped", "neutral"}
OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})suggestion\b[^\n]*$")
SHA = re.compile(r"[0-9a-f]{40}")
REPO = re.compile(r"[a-z0-9_.-]+/[a-z0-9_.-]+")


class Moved(ValueError):
    """Someone else pushed to the branch between our check and our commit."""


def blocks(body):
    """Every ```suggestion block's text. A block ends only at a fence of the same mark, at least as long, alone on
    its line, so backticks inside the suggested code don't cut it short. An unclosed block counts as unreadable."""
    out, lines, i = [], body.split("\n"), 0
    while i < len(lines):
        m = OPEN.match(lines[i].rstrip("\r"))
        i += 1
        if not m:
            continue
        mark, got = m.group(1), []
        while i < len(lines):
            line = lines[i].rstrip("\r")
            i += 1
            close = line.rstrip()
            if len(close) - len(close.lstrip(" ")) <= 3:  # four spaces in is code, not a fence
                close = close.lstrip(" ")
            if close and set(close) == {mark[0]} and len(close) >= len(mark):
                out.append("".join(x + "\n" for x in got))
                break
            got.append(line)
        else:
            out.append(None)
    return out


def parse(handoff_json):
    """The handoff's "suggest" list, cleaned. Anything malformed is dropped."""
    out = []
    for it in handoff_json.get("suggest") or [] if isinstance(handoff_json.get("suggest"), list) else []:
        try:
            repo, pr, sha = str(it["repo"]).lower(), int(it["pr"]), str(it["sha"]).lower()
        except (KeyError, TypeError, ValueError):
            continue
        if REPO.fullmatch(repo) and SHA.fullmatch(sha) and pr > 0:
            out.append({"repo": repo, "pr": pr, "sha": sha})
    return out


def suggestions(comments, sha):
    """CodeRabbit's exact suggestions on that commit: [{path, start, end, text}]. Pure, for the tests."""
    out = []
    for c in comments:
        if (c.get("user") or {}).get("login") != BOT or c.get("commit_id") != sha or c.get("side", "RIGHT") != "RIGHT":
            continue
        found = blocks(c.get("body") or "")
        end = c.get("line")
        if len(found) != 1 or found[0] is None or not end or not c.get("path"):
            continue  # fuzzy advice, or more than one way to read it: skipped
        out.append({"path": c["path"], "start": int(c.get("start_line") or end), "end": int(end),
                    "text": found[0]})
    return out


def apply(text, sugs):
    """The file with the suggestions in place (each replaces lines start..end, 1-based), or None if two overlap or
    one points past the end. Pure, for the tests."""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    real = len(lines) - 1 if text.endswith(nl) else len(lines)  # a last newline isn't a line of its own
    taken = set()
    for s in sugs:
        span = set(range(s["start"], s["end"] + 1))
        if s["start"] < 1 or s["end"] > real or s["start"] > s["end"] or span & taken:
            return None
        taken |= span
    for s in sorted(sugs, key=lambda s: -s["start"]):
        new = s["text"][:-1] if s["text"].endswith("\n") else s["text"]
        lines[s["start"] - 1:s["end"]] = new.split("\n") if s["text"] else []  # "\n" is one blank line, "" deletes
    return nl.join(lines)


def ours(p, repo, owner):
    """Only our own pull requests: opened by the owner or our bots, from a branch in the same repo."""
    who = (p.get("user") or {}).get("login", "")
    head_repo = ((p.get("head") or {}).get("repo") or {}).get("full_name", "")
    return (who.lower() == owner or who in OUR_BOTS) and head_repo.lower() == repo


def checks(gh, repo, sha):
    """"green", "red" or "waiting" for every check on that commit. Reads every page; a listing it couldn't read to
    the end is "waiting", never green, because the run it missed might be red."""
    runs, total, page = [], 0, 1
    while True:
        got = gh.get(f"/repos/{repo}/commits/{sha}/check-runs?per_page=100&page={page}") or {}
        runs += got.get("check_runs") or []
        total = max(total, int(got.get("total_count") or 0))
        if len(runs) >= total or not got.get("check_runs") or page >= 10:
            break
        page += 1
    if not runs or len(runs) < total or any(r.get("status") != "completed" for r in runs):
        return "waiting"
    if not all(r.get("conclusion") in GREEN for r in runs):
        return "red"
    # commit statuses too, the same verdict as the night shift's sort: green runs with a red status is red
    import night_sort  # here, not at the top: night_sort imports this module
    return night_sort.check_state(runs, total, night_sort.commit_statuses(gh, repo, sha))[0]


def put_file(gh, repo, path, branch, content_b64, blob_sha, message, expect):
    """One commit on the branch. The Contents API can't pin the branch's head, so the new commit's parent is checked:
    if it isn't the head we expected, someone pushed in between and Moved is raised."""
    if branch in ("main", "master"):
        raise PermissionError(f"night shift never commits to {branch}")
    got = gh.gh.call("PUT", f"/repos/{repo}/contents/{path}",
                     {"message": message, "content": content_b64, "sha": blob_sha, "branch": branch})
    commit = got["commit"]
    parents = [x.get("sha") for x in commit.get("parents") or []]
    return commit["sha"], got["content"]["sha"], parents == [expect]


def start(gh, item, owner, never, log, stopped, rec):
    """Apply the suggestions on one listed pull request. Fills rec as each file lands (so a failure halfway still
    leaves a record to watch and put back) and returns True if anything was committed."""
    repo, pr, sha = item["repo"], item["pr"], item["sha"]
    if repo in never:
        return False
    p = gh.get(f"/repos/{repo}/pulls/{pr}")
    if p.get("state") != "open" or (p.get("head") or {}).get("sha") != sha or not ours(p, repo, owner):
        log(f"night shift: suggestions on {repo}#{pr} skipped: not open, moved past {sha[:7]}, or not our own")
        return False
    sugs = suggestions(gh.pages(f"/repos/{repo}/pulls/{pr}/comments"), sha)
    branch = p["head"]["ref"]
    if branch == (p.get("base") or {}).get("ref"):
        return False
    if not sugs:
        return None  # CodeRabbit hasn't suggested anything on this commit yet: look again next pass
    rec.update(branch=branch, head=sha)
    for path in sorted({s["path"] for s in sugs}):
        got = gh.get(f"/repos/{repo}/contents/{path}?ref={rec['head']}")
        old = base64.b64decode(got["content"]).decode("utf-8")
        new = apply(old, [s for s in sugs if s["path"] == path])
        if new is None or new == old:
            log(f"night shift: a suggestion on {repo}#{pr} in {path} didn't fit, skipped")
            continue
        if stopped():
            log(f"night shift: stopped before the next suggestion on {repo}#{pr}")
            break
        head, blob, clean = put_file(gh, repo, path, branch, base64.b64encode(new.encode("utf-8")).decode(),
                                     got["sha"], f"Apply CodeRabbit's suggestion in {path} (night shift)", rec["head"])
        rec["files"][path] = {"old": got["content"].replace("\n", ""), "blob": blob}
        rec["head"] = head
        if not clean:
            rec["moved"] = True
            raise Moved(f"someone pushed to {repo}#{pr} while the suggestions went in")
    if rec["files"]:
        log(f"night shift: applied CodeRabbit's suggestions on {repo}#{pr} ({', '.join(rec['files'])}), "
            f"now {rec['head'][:7]}")
    return bool(rec["files"])


def watch(gh, rec, log, stopped):
    """A later pass: keep, put back, or wait. Returns (done, line for the handoff log or None)."""
    repo, pr = rec["repo"], rec["pr"]
    p = gh.get(f"/repos/{repo}/pulls/{pr}")
    if rec.get("moved") or (p.get("head") or {}).get("sha") != rec["head"]:
        left = f" ({', '.join(rec['files'])} still to put back)" if rec.get("phase") == "restore" else ""
        return True, (f"{repo}#{pr}: someone pushed around the suggestion commit, so it's left as it is{left} "
                      "(Claude, check it)")
    if rec.get("phase") != "restore":
        state = checks(gh, repo, rec["head"])
        if state == "waiting":
            return False, None
        if state == "green":
            log(f"night shift: CodeRabbit's suggestions on {repo}#{pr} kept, CI green")
            return True, f"applied CodeRabbit's suggestions on {repo}#{pr}, CI green, kept at `{rec['head'][:7]}`"
        rec["phase"], rec["red"] = "restore", rec["head"]
    for path in list(rec["files"]):
        if stopped():
            return False, None  # picks up here next pass
        f = rec["files"][path]
        head, _, clean = put_file(gh, repo, path, rec["branch"], f["old"], f["blob"],
                                  f"Put {path} back: CodeRabbit's suggestion turned CI red (night shift)", rec["head"])
        rec["head"] = head
        del rec["files"][path]  # saved progress: a failure on the next file resumes from here
        if not clean:
            rec["moved"] = True
            return True, f"{repo}#{pr}: someone pushed while the suggestions were being put back (Claude, check it)"
    log(f"night shift: CodeRabbit's suggestions on {repo}#{pr} turned CI red, put back")
    return True, (f"{repo}#{pr}: CodeRabbit's suggestions turned CI red at `{rec['red'][:7]}`, so they're put back. "
                  "Claude, look at it.")


ERRORS = (urllib.error.URLError, OSError, ValueError, KeyError, PermissionError)


def run(gh_for, items, st, owner, never, dry_run, log, stopped):
    """One pass over the "suggest" list. st is the night shift's saved state. Returns lines for the handoff log.
    A dry run writes nothing: watches wait untouched for a live pass."""
    st.setdefault("suggest_done", [])
    st.setdefault("suggest_watch", [])
    lines = []
    if dry_run:
        for item in items:
            if f"{item['repo']}#{item['pr']}@{item['sha']}" not in st["suggest_done"]:
                log(f"night shift (dry run): would apply CodeRabbit's suggestions on {item['repo']}#{item['pr']}")
        return lines
    for rec in list(st["suggest_watch"]):
        try:
            done, line = watch(gh_for(rec["repo"]), rec, log, stopped)
        except ERRORS as e:
            log(f"~ night shift: watching {rec['repo']}#{rec['pr']} skipped this pass: {e}")
            continue
        if done:
            st["suggest_watch"].remove(rec)
        if line:
            lines.append(line)
    for item in items:
        key = f"{item['repo']}#{item['pr']}@{item['sha']}"
        if key in st["suggest_done"]:
            continue
        if any(r.get("repo") == item["repo"] and r.get("pr") == item["pr"] for r in st.get("fix_watch") or []):
            continue  # the night shift's own sandbox fix there is still being watched: no write on top of it
        if stopped():
            break
        rec = {"repo": item["repo"], "pr": item["pr"], "branch": None, "head": item["sha"], "files": {}}
        try:
            if start(gh_for(item["repo"]), item, owner, never, log, stopped, rec) is None:
                continue  # nothing to apply yet, so not done
        except ERRORS as e:
            log(f"~ night shift: suggestions on {item['repo']}#{item['pr']} stopped this pass: {e}")
            if not rec["files"]:
                continue  # nothing written: try again next pass
        st["suggest_done"].append(key)
        if rec["files"]:
            st["suggest_watch"].append(rec)
    return lines


def leftovers(st):
    """When the shift ends with suggestion commits still waiting on CI: one line each for Claude, and the watch ends
    (an expired handoff writes nothing to a branch)."""
    out, keep = [], []
    for r in st.get("suggest_watch") or []:
        if r.get("phase") == "restore":
            out.append(f"{r['repo']}#{r['pr']}: CodeRabbit's suggestions turned CI red at `{r['red'][:7]}` and the shift "
                       f"ended mid put-back: {', '.join(r['files'])} still to put back (Claude, do it)")
            keep.append(r)  # the old contents stay saved for Claude; nothing more is written
        else:
            out.append(f"{r['repo']}#{r['pr']}: the shift ended while CodeRabbit's suggestions at `{r['head'][:7]}` "
                       "were still waiting on CI (Claude, check it)")
    st["suggest_watch"] = []
    if keep:
        st.setdefault("suggest_unfinished", []).extend(keep)
    return out

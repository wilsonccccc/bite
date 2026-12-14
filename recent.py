"""
Bite: did your coding agent's recent "done" commits really do what they said?

    bite                      check the last 40 commits (step 2 needs an API key)
    bite --version            print the installed version, and the line to update when a newer one is out
    bite --free               step 1 only: no key, no cost
    bite --demo               try it on a tiny made-up project first (free, about 30 seconds); run outside a
                              project, plain bite does the same
    bite --free path/to/repo  check that project without going into its folder first (you can drag the folder
                              into the terminal window to type its path)
    bite --free https://github.com/pallets/click
                              check a project on GitHub, GitLab, Codeberg or Bitbucket straight from its link:
                              Bite clones it into a folder of its own first (and runs its tests, so its code)
    bite --demo comeback      see the comeback alarm: a later commit quietly undoes a fix, and Bite names it
    bite --last 80 --suspects 3 --budget 1.00
    bite --serious            only fix claims about data, money, logins, security, crashes or leaks
    bite --any                check commits even when none of them claims a fix
    bite --free-checks 10     how many commits step 1 checks (default 6)
    bite --again              test claims again even if an earlier run already tested them
    bite --all                same as plain bite (kept so older commands still work)
    bite --roast              the same results, told with a joke
    bite --quick              faster: skip the piece-by-piece check, the flaky-test rerun and the deleted-test check
                              (--part-runs N: test runs the piece check may use in one run, 6 by default)
    bite --since main         only commits that main doesn't have (the pull request check uses this)
    bite --shard 2/5          split the check into 5 parts and run part 2. Run parts 1/5 to 5/5 on 5 machines at
                              once: together they cover every commit, in about a fifth of the time
    bite --only 1a2b3c4d      check just the commits named (comma-separated)
    bite --jobs 4             check 4 commits at the same time on this machine. A test failing only counts if it
                              fails again with the machine to itself, so tests that share a port can't hide a gap
    (A commit checked before with ✅ isn't run again: bite_proof/checked.json. New tests added later don't undo
     that; a test deleted since, a changed test command or setting, or a new library version does; --again always.)
    bite --verbose            say what each test run is (change in, change out, the rerun, each piece) instead of
                              one line per finished check
    bite --keep-output        save what the tests printed, with the change in and taken out, for each commit:
                              bite_proof/output/<commit>.txt (to see why Bite read a run the way it did)
    bite --json               print the results as JSON for other programs (the rest goes to stderr); they're
                              also saved in bite_proof/results.json on every run
    bite --write-tests        after the free check, write the missing test for each change no test noticed
                              (API key, capped by --budget; --suspects sets how many, default 3)
    bite live                 check the changes since the last commit now (bite live --help: the live check for
                              coding AIs, and the Claude Code plugin's Stop hook)
    bite ask "is last week's login fix guarded?"
                              ask in plain words: Bite finds the matching commit(s) and checks them (free;
                              bite ask --help)
    bite mcp                  the same check as a tool your coding AI can call (an MCP server: Claude Code,
                              Cursor, Copilot in VS Code, Windsurf, Codex, Gemini CLI)
    (from a clone without installing: python recent.py, python recent.py --free, ...)

Step 1 (free): for each commit that changed code, the change is taken back out and the tests are run. If they
still pass, no test shows the change does anything ("NO TEST NOTICED"). If the commit added or changed tests and
those still pass without its code change, they test nothing it did ("ITS TESTS DIDN'T NOTICE"). Commits that
claim a fix come first.
The comeback alarm (free, no test runs): when a checked commit's change is gone from today's code because a later
commit put the old code back, Bite says so ("UNDONE BY A LATER COMMIT") and names that commit. A later commit
that says it's a revert counts as done on purpose and is only noted.
Step 2 (API key, spending capped by --budget): for the top suspects, a fresh worker turns the commit's own claim into one
small test (with the odd inputs the claim covers) on a copy of the project at that commit. Bite then runs the
test itself, twice, at that commit and on today's code, and a second fresh check must agree that the test asks
only for what the commit claimed and fails for a real reason. Only then is it shown as a false "done".

Results are written to bite_proof/ in the repo: report.html (one page to open in a browser), and each
failing test plus the command that runs it.
--write-tests (API key, capped by --budget): for each change no test noticed, a fresh worker writes the test that's
missing, on a copy at that commit. Bite runs it itself and keeps it only if it passes twice with the change in,
fails with the change taken out, and a second fresh check calls it fair. It's shown ready to paste in (and in the pull request comment). Instead of step 2.
Settings: .bite.ini in the repo (optional; first line [bite], then test_command = ...). claim_command runs one
test file ({file}); without it Bite adds the file to test_command (for dotnet test, Maven and Gradle it picks the
test by its class name instead).
test_covers = the paths the test command can reach (globs, comma-separated, e.g. Assets/Sim/*, tests/*): commits
that touch none of them are listed as outside the tests' reach, not checked. Code in a language the test command
doesn't run (TypeScript under pytest) is listed as code the tests can't run, not checked. free_test_command = a
faster subset of the tests for step 1 (step 2 still uses test_command).

Step 2 runs on Anthropic's Agent SDK, so it needs an Anthropic API key and never uses a Claude login or plan:
Anthropic's rules for tools built on the Agent SDK (https://code.claude.com/docs/en/agent-sdk/overview) say they
must use API keys. The commits it checks can come from any coding AI or person.
"""

import ast
import difflib
import fnmatch
import io
import json
import os
import posixpath
import re
import string
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bite  # noqa: E402
import repo  # noqa: E402

CLAIM = re.compile(r"\b(fix(e[sd])?|handle[sd]?|prevent[sd]?|correct(s|ed)?|resolve[sd]?|guard|avoid[sd]?|"
                   r"support[sd]?|make[sd]? .* work|no longer|now (works|handles|returns|accepts|respects))\b", re.I)
NOT_CODE = re.compile(r"\b(docs?|readme|typo|changelog|bump|release|version|lint|format(ting)?|ci|workflow)\b", re.I)
# Claims about these come first: a miss there loses data or money, locks people out, or crashes.
MATTERS = re.compile(r"\b(sav(e|es|ed|ing)|writ(e|es|ing)|delet\w*|remov\w*|overwrit\w*|data|loss|lost|corrupt\w*|"
                     r"migrat\w*|money|price|pric\w*|payment|billing|invoice|amount|balance|auth\w*|login|password|"
                     r"token|permission\w*|secur\w*|crash\w*|hang\w*|leak\w*|race|deadlock)\b", re.I)
SPENT = [0.0]
# A change built for another OS can't be checked here: its code path never runs, so every test passes without it.
PLATFORM_WORDS = {"win": r"windows|win32|powershell|ntfs|max_path|userprofile|\.ps1\b|cmd\.exe",
                  "mac": r"macos|mac os|darwin|apfs|osx", "linux": r"linux"}
HERE = "win" if sys.platform.startswith("win") else "mac" if sys.platform == "darwin" else "linux"
# Tidy-up commits: nothing in them is meant to change behavior, so "nothing fails without it" isn't news.
TIDY = re.compile(r"^(chore|style|ci|refactor|build|docs?|tests?)(\([^)]*\))?!?:|^(refactor\w*|renam\w*|clean(s|ed)? ?up|docs?|"
                  r"document\w*)\b|\b(lint|mypy|pyright|tidy|tidies|sort(ed)? imports|"
                  r"reformat\w*|formatting|whitespace|typos?)\b", re.I)
# Releases: "Release 1.0.154", "Bump version to 12.2.0", "v2.3.1". They change the version number, not behavior.
RELEASE = re.compile(r"^(?:(?:release|releasing|prepare release|bump(?:ed|s)?(?: the)? version(?: to)?|version)\s+)?v?\d+(?:\.\d+)+\s*$", re.I)
# A change for another Python version can't be checked on this one ("py3.8 fix", "for Python 3.14"); "3.12+" covers later ones.
PY_VERSION = re.compile(r"\b(?:py(?:thon)?\s?|for |drop(?:s|ped|ping)? |on )3\.(\d{1,2})\b(\+| and (?:later|newer|up))?")
# Words that say a commit fixes something: they outweigh tidy-up and speed-up words ("refactor: fix the crash").
FIXES = re.compile(r"\b(fix(e[sd]|ing)?|bug(s|fix(es)?)?|correct(s|ed|ing)?|crash(es|ing)?)\b", re.I)
# Code that checks which OS or Python it runs on: only behind one can a change's code path skip this machine.
PLATFORM_CODE = re.compile(r"sys\.platform|os\.name\b|platform\.(system|mac_ver|win32_ver)|\bwin(32|64|dows)\b|_WIN32|"
                           r"\bdarwin\b|\bmacos\b|\blinux\b|cfg!?\(\s*(windows|unix|target_os|target_family)|runtime\.GOOS|"
                           r"go:build|\+build|process\.platform|os\.platform\(|OperatingSystem\.Is|OSPlatform|IS_OS_|"
                           r"os\.name\b|msvcrt|winreg|windll|ntpath|WindowsPath|_winapi|win32api|fcntl|termios|"
                           r"\.(ps1|bat|cmd)\b", re.I)
VERSION_CODE = re.compile(r"version_info|hexversion|\bPY3\d*\b|\bPY2\b|PY_VERSION|python_version|sys\.version\b|"
                          r"importlib_metadata|typing_extensions|__future__")
REVERT = re.compile(r'^(?:Revert|Reapply)\s+"', re.I)
REVERTS = re.compile(r"This reverts commit ([0-9a-f]{7,40})", re.I)
TIDY_SKIP = "a tidy-up, so there's nothing new to check"
# Speed-ups: tests check results, not speed, so the slower old code passing them is expected.
SPEED = re.compile(r"^perf(\([^)]*\))?!?:|\b(faster|speed(s|ing)?[ -]?up|lazy|lazily|optimi[sz]\w*|performance)\b", re.I)
# dotnet test exits 0 when its --filter matches no test: that's a test that never ran, not a claim that holds.
# Gradle stops when its --tests filter matches nothing; Maven's summary says how many ran.
RAN_NOTHING = re.compile(r"No test matches the given testcase filter|No test is available in|No tests found for given includes")
DOTNET_FILTER = '--filter "FullyQualifiedName~BiteClaim"'
ROAST = [False]  # --roast: the same results, told with a joke
# Earned when every change Bite checked had a test that noticed it; a repo can show it in its README.
BADGE = "[![Bite-proof ✅](https://img.shields.io/badge/Bite--proof-%E2%9C%85-black)](https://github.com/connabyss/bite)"


def zero_ran(out: str) -> bool:
    """The runner said outright that it ran no test: unittest's "Ran 0 tests" (Python 3.11 still exits 0 on it) or
    "NO TESTS RAN", pytest's "no tests ran in 0.01s". Not a setUpClass that failed: that also says "Ran 0 tests",
    but with FAILED (errors=1), and it noticed something."""
    if re.search(r"^FAILED \(", out, re.M):
        return False
    ran = [int(n) for n in re.findall(r"^Ran (\d+) tests? in ", out, re.M)]
    return bool(ran and not any(ran)) or bool(re.search(r"^NO TESTS RAN\b|^=*\s*no tests ran in [\d.]+s", out, re.M))


QUIET_STEPS = {"cd", "pushd", "popd", "echo", "export", "set", "true", ":", "chdir"}  # can't exit 5 themselves


def runs_pytest(cmd: str) -> bool:
    """The test command runs pytest itself (`pytest`, `"/venv/bin/pytest" -q`, `python -X utf8 -m pytest`,
    `uv run pytest`), not a script that only gets "pytest" as an argument: only then does exit code 5 mean no test
    was collected. In a chain (`cd sub && pytest`, `pytest && echo done`) every other step must be one that can't
    be the one that exited 5."""
    steps = [s for s in re.split(r"&&|\|\||;", cmd) if s.strip()]
    found = False
    for step in steps:
        try:
            toks = [t.strip("\"'") for t in shlex.split(step, posix=False)]
        except ValueError:
            return False
        toks = [t for t in toks if not re.fullmatch(r"[A-Za-z_]\w*=.*", t)]  # FOO=1 pytest
        if toks and toks[0].lower() in QUIET_STEPS:
            continue
        if found or not pytest_step(toks):
            return False  # a second runner, or another command: which one exited 5 is unclear
        found = True
    return found


def pytest_step(toks: list) -> bool:
    while len(toks) > 1 and toks[0].lower() in ("uv", "poetry", "pipenv", "pdm", "hatch", "rye") and toks[1] == "run":
        toks = toks[2:]
    name = lambda t: re.split(r"[/\\]", t)[-1].lower()  # noqa: E731
    if not toks:
        return False
    if re.fullmatch(r"py\.?test(?:\.exe)?", name(toks[0])):
        return True
    if not re.fullmatch(r"(?:python[\d.]*|py)(?:\.exe)?", name(toks[0])):
        return False
    rest = iter(toks[1:])
    for t in rest:
        if t == "-m":
            return next(rest, "") in ("pytest", "py.test")
        if t.startswith("-m"):
            return t[2:] in ("pytest", "py.test")
        if t in ("-X", "-W", "--check-hash-based-pycs"):
            next(rest, None)  # the option's value, not a script name
            continue
        if not t.startswith("-") or t == "-c":
            return False  # python runner.py pytest: a script, not pytest
    return False


def ran_none(cmd: str, run: dict) -> bool:
    """A failed run that says no test ran at all (not a test that failed). A run that timed out, or one with no
    summary (a build that broke), isn't that: only what says outright that no test ran."""
    out = run.get("out") or ""
    return not run.get("ok") and not run.get("fails") and not run.get("hung") and bool(
        run.get("count") == 0 or RAN_NOTHING.search(out) or all_skipped(out) or zero_ran(out)
        or (runs_pytest(cmd) and run.get("rc") == 5))  # pytest's "no tests collected" exit, even with a warning


def ran_nothing(cmd: str, out: str) -> bool:
    """A run that passed without running any test (dotnet test on a project that isn't a test project, a filter
    that matched nothing, unittest finding no test) shows nothing about the code."""
    if RAN_NOTHING.search(out) or all_skipped(out) or zero_ran(out):
        return True
    if re.search(r"\bdotnet(\.exe)?\s+test\b", cmd):
        return not re.search(r"Total(?: tests)?:\s*[1-9]", out)
    if MAVEN.search(cmd):  # Maven says "Tests run: N" for every module that ran tests
        return not any(int(n) > int(k) for n, k in re.findall(r"Tests run: (\d+), Failures: \d+, Errors: \d+, Skipped: (\d+)", out))
    return False


def all_skipped(out: str) -> bool:
    """Every test was skipped (pytest's "3 skipped in 0.1s", unittest's "OK (skipped=3)", jest, vitest, node --test,
    mocha, dotnet test): the run passed without any test checking anything."""
    def nums(pattern):
        return [int(x) for x in re.findall(pattern, out, re.M)]
    if re.search(r"^=*\s*\d+ (?:skipped|deselected)(?:, \d+ (?:skipped|deselected|warnings?))* in [\d.]+s\b", out, re.M):
        return True  # pytest: a summary with no passed, failed or error in it
    ran, skipped = nums(r"^Ran (\d+) tests? in "), nums(r"^OK \(skipped=(\d+)\)")
    if ran and skipped and sum(ran) == sum(skipped):
        return True  # unittest
    for total, skip in ((r"^Tests:.*?\b(\d+) total", r"^Tests:.*?\b(\d+) skipped\b"),  # jest
                        (r"^\s*Tests\s+.*\((\d+)\)\s*$", r"^\s*Tests\s+(\d+) skipped\b"),  # vitest
                        (r"^\s*(?:#|ℹ) tests (\d+)", r"^\s*(?:#|ℹ) skipped (\d+)")):  # node --test, tap
        t, k = nums(total), nums(skip)
        if t and k and sum(t) == sum(k) and sum(t) > 0:
            return True
    if nums(r"^\s*(\d+) pending\b") and not any(nums(r"^\s*(\d+) passing\b")) and not nums(r"^\s*\d+ failing\b"):
        return True  # mocha
    return bool(re.search(r"Failed:\s*0, Passed:\s*0, Skipped:\s*[1-9]", out))  # dotnet test


MAVEN = re.compile(r"(?:^|[\s/\\])(?:mvn|mvnw)(?:\.cmd|\.bat)?(?=\s|$)")
GRADLE = re.compile(r"(?:^|[\s/\\])(?:gradle|gradlew)(?:\.bat)?(?=\s|$)")


def build_folder(folder: Path, rel: str, names: tuple) -> str:
    """The folder of the Maven module or Gradle project a file belongs to: the nearest folder above it with one of
    these build files, as a path from the project ("" for the project itself)."""
    d = posixpath.dirname(rel)
    while d:
        if any((Path(folder) / d / n).is_file() for n in names):
            return d
        d = posixpath.dirname(d)
    return ""


LFS_HEAD = b"version https://git-lfs.github.com/spec/v1"
LFS_WARNED = set()


# ---- which commits ---------------------------------------------------------------

def commits(root: Path, last: int, since: str = "", named: list | None = None) -> list:
    # With since, only commits since doesn't have: a pull request that merged its base back in would otherwise
    # list the base's newer commits first, crowding out its own. With named, just those commits (--only), however
    # far back they are: they used to be looked for only among the last 40.
    span = [f"{since}..HEAD"] if since else []
    if named is not None:
        shas = [repo.git(root, "rev-parse", "--verify", "-q", f"{n}^{{commit}}") for n in named]
        span = list(dict.fromkeys(x for x in shas if x))
        if not span:
            return []
    log = ["log", "--no-walk=sorted"] if named is not None else ["log", f"-n{last}", "--no-merges"]
    raw = repo.git(root, *log, "--format=%H%x1f%an%x1f%ae%x1f%s%x1f%b%x1e", *span) or ""
    out = []
    for rec in raw.split("\x1e"):
        parts = rec.strip("\n").split("\x1f")
        parts += [""] * (5 - len(parts))  # git's output is stripped, so the last body can lose its separator
        if not parts[0]:
            continue
        sha, _name, _mail, subject, body = parts
        out.append({"sha": sha, "subject": subject.strip(), "body": body.strip()})
    return out


def code_text(root: Path, c: dict) -> str:
    """The commit's code files as they are after it, with their names: where a platform or version check would be."""
    return "\n".join(n + "\n" + (repo.git(root, "show", f"{c['sha']}:{n}") or "") for n in c["code"])


def skip_reason(subject: str, said: str, code: str | None = None) -> str:
    """Why this commit can't say anything here, or "" when it can. code is the changed files' text (see code_text):
    naming another OS or Python version only skips a change whose code checks for one, since only then does its
    code path not run here. Saying it fixes something outweighs tidy-up and speed-up words."""
    text = said.lower()
    built_for = {os_ for os_, words in PLATFORM_WORDS.items() if re.search(rf"\b({words})", text)}
    if "case-insensitive file" in text:
        built_for |= {"win", "mac"}
    fixes = bool(FIXES.search(subject)) and not NOT_CODE.search(subject)
    if built_for and HERE not in built_for and (code is None or PLATFORM_CODE.search(code)):
        names = {"win": "Windows", "mac": "macOS", "linux": "Linux"}
        return f"built for {'/'.join(sorted(names[o] for o in built_for))}, can't be checked on {names[HERE]}"
    for_py = [(int(m.group(1)), bool(m.group(2))) for m in PY_VERSION.finditer(text)]
    here = sys.version_info[1]
    if for_py and not any(v == here or (later and here > v) for v, later in for_py) and (code is None or VERSION_CODE.search(code)):
        versions = "/".join(f"3.{v}" + ("+" if later else "") for v, later in dict.fromkeys(for_py))
        return f"built for Python {versions}, can't be checked on Python 3.{here}"
    if RELEASE.search(subject):
        return "a release, so it only changes the version number"
    if TIDY.search(subject) and not fixes:
        return TIDY_SKIP
    if SPEED.search(subject) and not fixes:
        return "a speed-up, and tests check results, not speed"
    return ""


# Go builds a file named x_windows.go (or x_windows_amd64.go) only on that system: on any other it isn't compiled.
GO_OS = {"windows": "win", "darwin": "mac", "ios": "mac", "linux": "linux", "android": "linux", "freebsd": "", "openbsd": "",
         "netbsd": "", "dragonfly": "", "solaris": "", "illumos": "", "aix": "", "plan9": "", "js": "", "wasip1": "", "hurd": ""}
GO_ARCH = r"(?:_(?:386|amd64|arm|arm64|loong64|mips|mipsle|mips64|mips64le|ppc64|ppc64le|riscv64|s390x|wasm))?"


def go_os_only(code: list) -> str:
    """Why the commit can't be checked here when every code file it changed is a Go file built only for another
    system (by its name), else "". Taking out code that isn't compiled here can't make a test fail."""
    names = {"win": "Windows", "mac": "macOS", "linux": "Linux"}
    oses = []
    for rel in code:
        m = re.search(rf"_({'|'.join(GO_OS)}){GO_ARCH}\.go$", rel.lower())
        if not m or GO_OS[m.group(1)] == HERE:
            return ""
        oses.append(names.get(GO_OS[m.group(1)]) or m.group(1))
    return f"built for {'/'.join(sorted(set(oses)))}, can't be checked on {names[HERE]}" if oses else ""


def tests_touch(root: Path, c: dict) -> bool:
    """The commit's own tests name the code it changed: a changed file's module or class, or a function or class
    the change defines. Tests that name none of them were written for other code."""
    names = set()
    for rel in c["code"]:
        names.add(Path(rel).stem)
        diff = repo.git(root, "diff", f"{c['sha']}^", c["sha"], "--", rel) or ""
        lines = re.findall(r"(?m)^(?:[-+](?![-+])|@@.*?@@)(.*)$", diff)  # changed lines and hunk headers
        for ln in lines:
            names |= set(re.findall(r"^\s*(?:export\s+|async\s+|pub\s+)*(?:def|class|function|func|fn|struct|interface|enum|record)\s+(\w+)", ln))
            names |= set(re.findall(r"^\s*(?:public|private|internal|protected)\b[\w<>\[\], ?]*?\s(\w+)\s*[({=;]", ln))
    names = {n for n in names if len(n) > 2 and n not in {"__init__", "index", "main", "utils", "util", "test"}}
    for t in c.get("test_code", []):
        src = repo.git(root, "show", f"{c['sha']}:{t}") or ""
        if any(re.search(rf"\b{re.escape(n)}\b", src) for n in names):
            return True
    return not names


def bare_code(src: bytes | None, suf: str):
    """The file's code with comments and whitespace out, for telling whether two versions differ in code."""
    if src is None:
        return None
    lines = bite.code_lines(src.decode("utf-8", "replace"), suf)
    if suf == ".go":  # Go's any is interface{} under another name (Go 1.18+)
        lines = [re.sub(r"\binterface\s*\{\s*\}", "any", ln) for ln in lines]
    return [t for t in ("".join(ln.split()) for ln in lines) if t]


def same_code(old: bytes | None, new: bytes | None, suf: str, reads: bool = True) -> bool:
    """The two versions do the same: only comments or layout differ (and for Python, docstrings or type hints).
    reads=False leaves docstrings and hints out even in a file that reads them (a --help text, say)."""
    if old is None or new is None:
        return False
    if suf == ".py":
        a, b = py_tree(old, reads), py_tree(new, reads)
        if a is not None and b is not None:
            return a == b  # the syntax tree knows a "#" inside a string isn't a comment
    return bare_code(old, suf) == bare_code(new, suf)


def comment_only(root: Path, sha: str, rel: str, old_rel: str = "") -> bool:
    """The change to this file is comments or whitespace only: undoing it can't make a test fail. old_rel is the
    file's name before the commit, when the commit moved it."""
    old = repo.git(root, "cat-file", "blob", f"{sha}^:{old_rel or rel}", raw=True)
    new = repo.git(root, "cat-file", "blob", f"{sha}:{rel}", raw=True)
    return same_code(old, new, Path(rel).suffix.lower())


# Decorators and base classes that never read type hints. Any other (dataclass, BaseModel, a web route) may, so
# hints under them count as code.
HINT_BLIND = {"staticmethod", "classmethod", "property", "setter", "getter", "deleter", "abstractmethod", "overload",
              "override", "final", "cached_property", "lru_cache", "cache", "wraps", "contextmanager", "object", "ABC"}


def last_name(node) -> str:
    node = node.func if isinstance(node, ast.Call) else node
    return node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")


def drop_hints(t: ast.AST) -> None:
    """Type hints out: they don't change what runs, except where a decorator or base class reads them."""
    def walk(node, blind):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            blind = blind and all(last_name(d) in HINT_BLIND for d in node.decorator_list) and all(
                last_name(b) in HINT_BLIND for b in getattr(node, "bases", []))
        if blind and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            node.returns = None
            a = node.args
            for arg in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]:
                if arg is not None:
                    arg.annotation = None
        if isinstance(node, ast.If) and last_name(node.test) == "TYPE_CHECKING":
            node.body = [ast.Pass()]  # imports for the type checker only
        for field, value in ast.iter_fields(node):
            if isinstance(value, list):
                out = []
                for v in value:
                    if blind and isinstance(v, ast.AnnAssign) and v.value is not None and isinstance(v.target, ast.Name):
                        v = ast.Assign(targets=[v.target], value=v.value)
                    if isinstance(v, ast.AST):
                        walk(v, blind)
                    out.append(v)
                setattr(node, field, out)
            elif isinstance(value, ast.AST):
                walk(value, blind)
    walk(t, True)
    # Imports from the standard library that nothing uses now were only there for the hints.
    used = {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
    for node in ast.walk(t):
        body = getattr(node, "body", None)
        if isinstance(body, list):
            node.body = [s for s in body if not (
                isinstance(s, (ast.Import, ast.ImportFrom)) and (getattr(s, "module", None) or s.names[0].name).split(".")[0]
                in sys.stdlib_module_names | {"typing_extensions"} and not getattr(s, "level", 0)
                and not any((a.asname or a.name).split(".")[0] in used for a in s.names))] or [ast.Pass()]


# Source Python refuses to parse. A SyntaxError and a ValueError (source with a null byte) are the usual answers;
# source that nests too deeply raises MemoryError from the parser ("Parser stack overflowed - Python source too
# complex to parse") or RecursionError while the tree is built, and those are just as unreadable.
UNPARSEABLE = (SyntaxError, ValueError, MemoryError, RecursionError)


# Code that reads its own docstrings (docopt(__doc__), argparse(description=__doc__)) or type hints at run time:
# in a file that does, they're code too.
READS_DOCS = re.compile(rb"__doc__|getdoc\b")
READS_HINTS = re.compile(rb"__annotations__|get_type_hints|get_annotations|\bsignature\(")


def py_tree(src: bytes, reads: bool = True):
    """What the Python file does, as a syntax tree: docstrings, type hints and layout left out (unless the file
    reads them at run time and reads is True). None when it doesn't parse, or is too deeply nested to read."""
    try:
        t = ast.parse(src or b"")
        if not (reads and READS_DOCS.search(src or b"")):
            for node in ast.walk(t):
                body = getattr(node, "body", None)
                if (isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body
                        and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                        and isinstance(body[0].value.value, str)):
                    node.body = body[1:] or [ast.Pass()]
        if not (reads and READS_HINTS.search(src or b"")):
            drop_hints(t)
        return ast.dump(t)
    except UNPARSEABLE:
        return None


def changed_files(root: Path, sha: str) -> tuple[list, dict]:
    """The files a commit changed, and the ones it moved ({new name: old name}). A moved file is listed once, by
    its new name: taking the commit out puts the old content back under the new name, so a fix that rode along
    with a move is checked like any other (rather than the tests crashing on the missing new name)."""
    # --raw gives each file's mode: a symbolic link (120000) holds a path, not code, so it isn't a change to take
    # out (and writing through it on the copy would change the file it points to). A submodule (160000) is another
    # repository: bumping it isn't a code change Bite can take out, even when its folder is named like a file
    # (vendor/chart.js).
    raw = repo.git(root, "diff-tree", "--no-commit-id", "-r", "-z", "--raw", "-M", sha) or ""
    parts, names, moved, i = raw.split("\0"), [], {}, 0
    while i < len(parts) and parts[i]:
        info = parts[i].split()  # ":old_mode new_mode old_sha new_sha status"
        st = info[-1] if info else ""
        link = any(m in ("120000", "160000") for m in (info[0].lstrip(":"), info[1]) if m) if len(info) > 1 else False
        if st[:1] in "RC" and i + 2 < len(parts):
            old, new = parts[i + 1], parts[i + 2]
            if not link:
                names.append(new)
                if st[0] == "R" and Path(old).suffix.lower() == Path(new).suffix.lower():
                    moved[new] = old
                elif st[0] == "R":
                    names.append(old)  # moved into another language: both sides are their own change
            i += 3
        else:
            if not link:
                names.append(parts[i + 1] if i + 1 < len(parts) else "")
            i += 2
    return [n for n in names if n], moved


def code_paths(c: dict) -> list:
    """The commit's code files under both their names, for git diff (with -M it shows a move as one change)."""
    return list(dict.fromkeys(c["code"] + [c.get("moved", {})[n] for n in c["code"] if n in c.get("moved", {})]))


def files_of(root: Path, c: dict, cfg) -> None:
    names, moved = changed_files(root, c["sha"])
    c["tests"] = [n for n in names if bite.is_test_file(n, cfg)]
    c["code"] = [n for n in names if n not in c["tests"] and Path(n).suffix.lower() in repo.CODE_SUFFIXES
                 and not repo.is_setup(n, cfg) and not comment_only(root, c["sha"], n, moved.get(n, ""))]
    # A Rust file keeps its unit tests in the same file (#[cfg(test)] mod tests): a commit that changed only those is
    # a test change, and one that changed both added or changed tests too.
    for n in [n for n in c["code"] if n.lower().endswith(".rs")]:
        old = repo.git(root, "cat-file", "blob", f"{c['sha']}^:{moved.get(n, n)}", raw=True)
        new = repo.git(root, "cat-file", "blob", f"{c['sha']}:{n}", raw=True)
        if old is None or new is None:
            continue
        if rust_code_same(old, new):
            c["code"].remove(n)
            c["tests"].append(n)
        elif keep_rust_tests(old, new) != old:
            c["tests"].append(n)
    c["moved"] = {n: o for n, o in moved.items() if n in c["code"]}
    # Code in a language the test command doesn't run can't fail a test: taking it out says nothing about it.
    runs = repo.runs_language(cfg.test_cmd)[1]
    # A TypeScript declaration file (.d.ts) holds types only: no test runs it, so taking it out can't fail one
    # (dayjs 4fbe94aa and f68d73ef were flagged for changing only types/index.d.ts).
    c["other_lang"] = [n for n in c["code"] if (runs and Path(n).suffix.lower() not in runs)
                       or re.search(r"\.d\.[cm]?ts$", n.lower())]
    c["code"] = [n for n in c["code"] if n not in c["other_lang"]]
    stat = repo.git(root, "diff", "-M", "--shortstat", f"{c['sha']}^", c["sha"], "--", *code_paths(c)) if c["code"] else ""
    c["lines"] = sum(int(x) for x in re.findall(r"(\d+) (?:insertion|deletion)", stat or ""))
    # 'Revert "Fix the login crash"' quotes the commit it undoes: that title isn't this commit's claim.
    claims = bool(CLAIM.search(c["subject"])) and not NOT_CODE.search(c["subject"]) and not REVERT.match(c["subject"])
    c["claims"] = claims
    # Trailers out first: "Co-Authored-By" would match auth in every co-authored commit.
    said = c["subject"] + " " + re.sub(r"(?im)^[\w-]+-by:.*$", "", c["body"])[:400]
    c["serious"] = claims and bool(MATTERS.search(said))
    c["skip"] = skip_reason(c["subject"], said, code_text(root, c)) or go_os_only(c["code"])
    c["test_code"] = [n for n in c["tests"] if Path(n).suffix.lower() in repo.CODE_SUFFIXES
                      and not bite.TEST_SETTINGS.search(n.replace("\\", "/"))]  # jest.config.js runs no test itself
    # No test is suspect, and so is a new test (it may check nothing the change did): the free pass tells which.
    c["score"] = ((3 if claims else 0) + (2 if not c["tests"] or c["test_code"] else 0) + (1 if 0 < c["lines"] <= 80 else 0)
                  + (2 if MATTERS.search(said) else 0))


def export(root: Path, sha: str, cfg) -> Path:
    """The project as it was at this commit, in a fresh folder (git archive, so nothing of yours is touched)."""
    dest = Path(tempfile.mkdtemp(prefix="bite_recent_")) / root.name
    dest.mkdir()
    data = subprocess.run(["git", "archive", "--format=tar", sha], cwd=root, capture_output=True).stdout
    untar(data, dest)
    lfs_fill(root, dest, data)
    submodule_fill(root, dest, sha)
    for name in cfg.copy_ignore:  # nothing to do for most repos: ignored files aren't committed
        for p in dest.rglob(name):
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else None
    repo.link_node_modules(root, dest)  # after the loop above, which would otherwise remove what the links point to
    return dest


def plural(n: int, word: str) -> str:
    """One commit, two commits: no "(s)" for a newcomer to decode."""
    return f"{n} {word}" + ("" if n == 1 else "s")


SUB_WARNED = set()


def submodule_fill(root: Path, dest: Path, sha: str) -> int:
    """git archive leaves git submodules out: their folders come out empty, and a test that reads one fails on
    every copy (tomlkit's toml-test suite: "tests already fail: FileNotFoundError" on every commit). Fill each from
    its checkout in the project, at the commit this one pins (or what's checked out, if that commit isn't there).
    Warn once about any that aren't checked out. Returns how many were left empty."""
    if not (dest / ".gitmodules").is_file():
        return 0
    left = []
    for line in (repo.git(root, "ls-tree", "-r", "--full-tree", sha) or "").splitlines():
        meta, _, path = line.partition("\t")
        parts = meta.split()
        if len(parts) < 3 or parts[0] != "160000":
            continue
        sub, target = root / path, dest / path
        if not target.resolve().is_relative_to(dest.resolve()):
            continue
        data = b""
        if (sub / ".git").exists():
            for rev in (parts[2], "HEAD"):
                r = subprocess.run(["git", "archive", "--format=tar", rev], cwd=sub, capture_output=True)
                if r.returncode == 0 and r.stdout:
                    data = r.stdout
                    break
        if data:
            target.mkdir(parents=True, exist_ok=True)
            untar(data, target)
        else:
            left.append(path)
    if left and str(root) not in SUB_WARNED:
        SUB_WARNED.add(str(root))
        sub = plural(len(left), "git submodule")
        verb = "isn't" if len(left) == 1 else "aren't"
        print(f"  note: {sub} {verb} checked out, so Bite's copies don't have them (e.g. "
              f"{left[0]}): run `git submodule update --init` so tests that read them work there.", flush=True)
    return len(left)


def untar(data: bytes, dest: Path) -> None:
    """Unpack git archive's tar into dest. Python's own tarfile, not the system's tar: git writes file names as
    UTF-8, and Windows' tar read them in the local code page, so "café.py" came out under another name and the
    project's tests couldn't find it. Symlinks stay as the repo has them, like tar did; a name that would land
    outside dest is skipped."""
    top = dest.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), encoding="utf-8", errors="surrogateescape") as t:
        inside = [m for m in t.getmembers() if (top / m.name).resolve().is_relative_to(top)]
        if hasattr(tarfile, "fully_trusted_filter"):
            t.extractall(dest, members=inside, filter="fully_trusted")
        else:  # Python 3.10 before 3.10.12 has no filters
            t.extractall(dest, members=inside)


def lfs_fill(root: Path, dest: Path, tar: bytes) -> int:
    """git archive writes Git LFS files as small pointer files. Put the real content back, from the repo's own LFS
    store or with git-lfs; warn once about any left as pointers, since a test that reads them fails on the copy.
    Returns how many are still pointers."""
    pointers = []
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        for m in t:
            if m.isfile() and m.size < 1024:
                head = t.extractfile(m).read()
                if head.startswith(LFS_HEAD):
                    pointers.append((m.name, head))
    if not pointers:
        return 0
    store = Path(repo.git(root, "rev-parse", "--path-format=absolute", "--git-common-dir") or root / ".git") / "lfs" / "objects"
    left, smudge = [], True
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    for name, ptr in pointers:
        oid = re.search(rb"oid sha256:([0-9a-f]{64})", ptr)
        obj = store / oid.group(1)[:2].decode() / oid.group(1)[2:4].decode() / oid.group(1).decode() if oid else None
        if obj and obj.is_file():
            bite.safe_write(dest, dest / name, obj.read_bytes())
            continue
        real = b""
        try:  # not downloaded here yet: git-lfs can fetch it, if it's installed (after one failure, stop trying)
            r = subprocess.run(["git", "lfs", "smudge", "--", name], cwd=root, input=ptr, capture_output=True,
                               timeout=120, env=env) if smudge else None
            real = r.stdout if r and r.returncode == 0 else b""
        except (OSError, subprocess.TimeoutExpired):
            pass
        smudge = smudge and bool(real)
        if real and not real.startswith(LFS_HEAD):
            bite.safe_write(dest, dest / name, real)
        else:
            left.append(name)
    if left and str(root) not in LFS_WARNED:
        LFS_WARNED.add(str(root))
        files = plural(len(left), "Git LFS file")
        verb = "is only a pointer file" if len(left) == 1 else "are only pointer files"
        print(f"  note: {files} {verb} in Bite's copies (e.g. {left[0]}): install "
              "git-lfs and run `git lfs pull` so tests that read them work there.")
    return len(left)


def at(cfg, folder: Path):
    import copy as _copy
    c = _copy.copy(cfg)
    c.project = folder.resolve()
    return c


# ---- step 1: free ----------------------------------------------------------------

def preflight(cfg) -> str:
    """Why the tests can't run here at all, in words that name the fix, or "" when nothing is plainly missing.
    Checked once before any copy is made, so a missing runner isn't reported as "exit 1" on every commit."""
    if cfg.contain:  # the tests run in the box, which brings its own programs
        return ""
    for cmd in dict.fromkeys(c for c in (cfg.free_cmd, cfg.test_cmd) if c):
        if re.search(r"&&|\|\||[|;]|\{", cmd):
            continue  # a shell line: its first word may not be a program
        try:
            words = shlex.split(cmd, posix=not bite.WINDOWS)
        except ValueError:
            continue
        first = words[0].strip('"') if words else ""
        if not first or first.lower() in {"cd", "set", "env", "call", "start"}:
            continue
        if (Path(cfg.project) / first).is_file():
            pass  # the project's own script or wrapper (gradlew.bat, mvnw.cmd)
        elif not shutil.which(first):
            return (f"Bite can't find {first!r}, the first word of the test command ({cmd}). "
                    "Install it, or set test_command in .bite.ini to the command that runs your tests.")
        if (MAVEN.search(cmd) or GRADLE.search(cmd)) and not (shutil.which("java") or os.environ.get("JAVA_HOME")):
            return ("Maven and Gradle need Java, and Bite can't find it (java isn't on PATH and JAVA_HOME isn't set), "
                    "so your tests can't run. Install a JDK (for example from https://adoptium.net), then run Bite again.")
        if words[1:3] == ["-m", "pytest"] and subprocess.run([bite.on_path(first), "-c", "import pytest"],
                                                           capture_output=True).returncode != 0:
            return (f"pytest isn't installed for this Python ({shutil.which(first)}), so your tests can't run. "
                    f"Install it, then run Bite again:\n    {first} -m pip install pytest")
    return ""


def take_out(root: Path, c: dict, folder: Path) -> None:
    """Put this commit's code files in the copy back the way they were before it (its tests stay)."""
    before = c.get("before") or f"{c['sha']}^"  # the live check passes the commit the turn started from
    if c.get("part_undo"):  # only the piece no test noticed (see unnoticed_part)
        rest = {k: v for k, v in c.items() if k != "part_undo"}
        for rel, data in c["part_undo"].items():
            if data is None:
                take_out(root, {**rest, "code": [rel]}, folder)
            else:
                bite.safe_write(folder, folder / rel, data)
        return
    for rel in c["code"]:
        # A moved file gets its old content under its new name: the move stays, the change rides out.
        old = repo.git(root, "cat-file", "blob", f"{before}:{c.get('moved', {}).get(rel, rel)}", raw=True)
        t = folder / rel
        if old is None and t.suffix == ".py" and t.name != "__init__.py":
            # A file the commit created: deleting it would let Python find an installed copy (pip install -e .)
            # and import that instead, so the tests pass. A file that refuses to load stands in for it.
            bite.safe_write(folder, t, b'raise ImportError("Bite took this file out: the commit it checks made it")\n')
        elif old is None:
            t.unlink(missing_ok=True)
        else:
            if t.suffix.lower() == ".rs" and t.is_file() and not t.is_symlink():
                old = keep_rust_tests(old, t.read_bytes())  # its own tests stay, as a separate test file would
            bite.safe_write(folder, t, old)


RUST_TEST_ATTR = re.compile(r"^\s*#\[cfg\(test\)\]\s*$")
RUST_MOD_OPEN = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+\w+\s*\{")


def rust_test_spans(lines: list) -> list:
    """Where a Rust file's own test modules are: (first line, last line) of each `#[cfg(test)] mod tests { ... }`.
    In Rust a file's unit tests usually live at its bottom, in the same file as the code they test."""
    spans, i = [], 0
    while i < len(lines):
        if RUST_TEST_ATTR.match(lines[i]):
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j].lstrip().startswith(("#[", "//"))):
                j += 1
            if j < len(lines) and RUST_MOD_OPEN.match(lines[j]):
                depth = 0
                for k in range(j, len(lines)):
                    bare = re.sub(r'//.*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'', "", lines[k])  # no braces from strings
                    depth += bare.count("{") - bare.count("}")
                    if depth <= 0:
                        spans.append((i, k))
                        i = k
                        break
        i += 1
    return spans


# A file read as text and written back keeps every byte, even one that isn't UTF-8 (a Latin-1 or Windows-1252
# file): read with "replace", a copy with one piece taken out would also change those characters, so a test that
# reads them fails, and it looks like the test noticed the piece.
BYTES = "surrogateescape"


def keep_rust_tests(old: bytes, new: bytes) -> bytes:
    """The Rust file as it was before the commit, but with the commit's own test modules: taking the change out must
    leave the tests it added in place, as it does for a separate test file."""
    a = old.decode("utf-8", BYTES).splitlines(keepends=True)
    b = new.decode("utf-8", BYTES).splitlines(keepends=True)
    sa, sb = rust_test_spans(a), rust_test_spans(b)
    if not sb:
        return old
    tests = [ln for s, e in sb for ln in b[s:e + 1]]
    at = sa[0][0] if sa else len(a)
    gone = {i for s, e in sa for i in range(s, e + 1)}
    before = [ln for i, ln in enumerate(a[:at]) if i not in gone]
    after = [ln for i, ln in enumerate(a[at:], at) if i not in gone]
    if before and not before[-1].endswith("\n"):
        before[-1] += "\n"
    return "".join(before + tests + after).encode("utf-8", BYTES)


def rust_code_same(old: bytes | None, new: bytes | None) -> bool:
    """Only the file's test modules changed: its code (and its doc comments) are the same."""
    if old is None or new is None:
        return False

    def strip(t: list) -> str:
        inside = {i for s, e in rust_test_spans(t) for i in range(s, e + 1)}  # found once per file, not per line
        return "".join(ln for i, ln in enumerate(t) if i not in inside)
    return strip(old.decode("utf-8", BYTES).splitlines(keepends=True)).split() == \
        strip(new.decode("utf-8", BYTES).splitlines(keepends=True)).split()



def is_rust_doc(line: str) -> bool:
    s = line.lstrip()
    return s.startswith("///") or s.startswith("//!")


def keep_docs(old: bytes, new: bytes) -> bytes | None:
    """The Rust file as it was before the commit, but with the commit's doc comments (/// and //!) kept. In Rust an
    example in a doc comment is a test (cargo test runs it), so taking it out with the code hides that it tested
    the change. None when the commit added no doc example."""
    a = old.decode("utf-8", BYTES).splitlines(keepends=True)
    b = new.decode("utf-8", BYTES).splitlines(keepends=True)
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    if not any(is_rust_doc(ln) and "```" in ln for op, _, _, j1, j2 in ops if op != "equal" for ln in b[j1:j2]):
        return None  # the commit added no doc example (the file's older examples were already there before)
    out = []
    for op, i1, i2, j1, j2 in ops:
        olds, news = a[i1:i2], b[j1:j2]
        if op in ("equal", "delete"):
            out += olds
            continue
        # The commit's doc lines replace the old ones; its code lines go back to the old code. A doc comment sits
        # above the code it documents, so the doc lines before the chunk's first code line go first.
        first = next((k for k, ln in enumerate(news) if not is_rust_doc(ln)), len(news))
        out += [ln for ln in news[:first] if is_rust_doc(ln)]
        code = [ln for ln in olds if not is_rust_doc(ln) and ln.strip()]
        if first and not code:
            # The commit added a whole new item. Its docs would now sit on top of whatever item comes next, and
            # cargo would name the example after that one: a stand-in with the same name keeps it apart.
            out += stand_in(news[first:], a[:i1])
        out += [ln for ln in olds if not is_rust_doc(ln)]
        out += [ln for ln in news[first:] if is_rust_doc(ln)]
    kept = "".join(out).encode("utf-8", BYTES)
    return None if kept == old else kept


RUST_ITEM = re.compile(r"^(\s*)(?:pub(?:\([^)]*\))?\s+)?(?:(?:const|async|unsafe|extern(?:\s+\"[^\"]*\")?)\s+)*"
                       r"(?:fn|struct|enum|union|trait|type|const|static(?:\s+mut)?)\s+([A-Za-z_]\w*)")


def stand_in(code: list, above: list) -> list:
    """An item for a taken-out item's docs to sit on, named like it, so cargo names its example after it. It's a
    const holding (), which the example can't use as the real thing. None in a trait impl (it can only hold the
    trait's own items) or when the item's name can't be read."""
    first = next((ln for ln in code if ln.strip() and not ln.lstrip().startswith("#[")), "")
    m = RUST_ITEM.match(first)
    if not m:
        return []
    pad = m.group(1)
    for ln in reversed(above):  # the block the item sits in: the nearest line indented less than it
        if ln.strip() and len(ln) - len(ln.lstrip()) < len(pad):
            if re.match(r"\s*(?:unsafe\s+)?impl\b.*\bfor\b", ln) or re.match(r"\s*(?:pub\s+)?(?:unsafe\s+)?extern\b", ln):
                return []
            break
    nl = "\r\n" if first.endswith("\r\n") else "\n"
    return [f"{pad}#[allow(dead_code, non_upper_case_globals)]{nl}", f"{pad}const {m.group(2)}: () = ();{nl}"]


# cargo test's name for a doc example: "src/lib.rs - Thing::method (line 12)"
DOCTEST_FAILED = re.compile(r"^test (\S+\.rs - .+? \(line \d+\)) \.\.\. FAILED", re.M)


def doc_example_catches(root: Path, c: dict, folder: Path, fcfg) -> bool:
    """With the code taken out but the commit's Rust doc examples kept, does a doc example fail? Only a failing doc
    example counts: anything else (a doc comment left with nothing under it won't compile) says nothing."""
    before = c.get("before") or f"{c['sha']}^"
    changed = False
    for rel in c["code"]:
        if Path(rel).suffix.lower() != ".rs":
            continue
        old = repo.git(root, "cat-file", "blob", f"{before}:{c.get('moved', {}).get(rel, rel)}", raw=True)
        new = repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True)
        kept = keep_docs(keep_rust_tests(old, new), new) if old is not None and new is not None else None
        if kept is not None:
            bite.safe_write(folder, folder / rel, kept)
            changed = True
    if not changed:
        return False
    names = DOCTEST_FAILED.findall(run_tests(fcfg, folder)["out"])
    if names:
        c["caught"] = f"`{names[0]}`" + (f" and {len(names) - 1} more" if len(names) > 1 else "")
    return bool(names)


def runs_doctests(cfg, folder: Path) -> bool:
    """The tests run Python doctests: the examples in docstrings (pytest --doctest-modules, on the test command or
    in the project's pytest settings)."""
    if "--doctest-modules" in (cfg.test_cmd or "") + " " + (getattr(cfg, "free_cmd", "") or ""):
        return True
    for name in ("pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini"):
        f = Path(folder) / name
        if f.is_file() and "--doctest-modules" in f.read_text(encoding="utf-8", errors="replace"):
            return True
    return False


def doc_lines(src: bytes) -> set:
    """The lines (counted from 0) that are docstrings in a Python file; empty when it doesn't parse."""
    try:
        tree = ast.parse(src or b"")
    except UNPARSEABLE:
        return set()
    out = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body
                and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            out |= set(range(body[0].lineno - 1, body[0].end_lineno))
    return out


def doctest_catches(root: Path, c: dict, folder: Path, fcfg) -> bool:
    """Python's answer to Rust's doc examples: when the tests run doctests, put the commit's code back the way it
    was but keep the docstrings it wrote. Does an example in them fail? Only a failing check counts (a file that
    won't load says nothing)."""
    if not runs_doctests(fcfg, folder):
        return False
    before = c.get("before") or f"{c['sha']}^"
    changed = False
    for rel in c["code"]:
        if Path(rel).suffix.lower() != ".py":
            continue
        old = repo.git(root, "cat-file", "blob", f"{before}:{c.get('moved', {}).get(rel, rel)}", raw=True)
        new = repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True)
        if old is None or new is None:
            continue
        da, db = doc_lines(old), doc_lines(new)
        a = old.decode("utf-8", BYTES).splitlines(keepends=True)
        b = new.decode("utf-8", BYTES).splitlines(keepends=True)
        out, docs = [], False
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op == "equal":
                out += b[j1:j2]
                continue
            # The commit's docstring lines stay; its code lines go back to the old ones. A docstring opens its
            # function, so its lines go first.
            new_docs = [b[j] for j in range(j1, j2) if j in db]
            docs = docs or bool(new_docs)
            out += new_docs + [a[i] for i in range(i1, i2) if not (new_docs and i in da)]
        if not docs:
            continue  # it changed no docstring
        bite.safe_write(folder, folder / rel, "".join(out).encode("utf-8", BYTES))
        changed = True
    if not changed:
        return False
    run = run_tests(fcfg, folder)
    if run["ok"] or bite.load_failure(run["out"]):
        return False
    c["caught"] = caught_by(run["out"]) or "a doctest"
    return True


def lines_back(diff: bytes) -> bool:
    """Every hunk of this diff removes a line distinctive enough (10+ characters) to be looked for without its
    context: a closing bracket or a blank line could match anywhere."""
    hunks, cur = [], None
    for ln in diff.decode("utf-8", "replace").splitlines():
        if ln.startswith("@@"):
            cur = []
            hunks.append(cur)
        elif ln.startswith("diff --git"):
            cur = None
        elif cur is not None and ln.startswith("-"):
            cur.append(ln[1:].strip())
    return bool(hunks) and all(any(len(x) >= 10 for x in h) for h in hunks)


def came_back(root: Path, c: dict) -> str:
    """The comeback alarm: "" unless this commit's change is gone from today's code. It is gone when the change
    would apply again, forward, to today's code, and can't be taken back out of it: a later commit put the old code
    back, and neither the fix's lines nor a name it brought in live on anywhere in those files (moved or rewritten
    isn't undone). Then "undone since", or "reverted since" when the commit that undid it says it reverts (on
    purpose), with c["undone_by"] = {"sha", "subject"} for that commit, when Bite can find it. No test runs: it only
    compares code, so it's free."""
    sha, code = c["sha"], c.get("code") or []
    head = repo.git(root, "rev-parse", "HEAD")
    if not head or head == sha or c.get("before") or not code:
        return ""
    # A revert coming undone is the reverted change coming back, and a tidy-up changes nothing a user would miss.
    if REVERT.match(c.get("subject", "")) or c.get("skip") == TIDY_SKIP:
        return ""
    if subprocess.run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], cwd=root, capture_output=True).returncode:
        return ""
    for rel in code:  # a file the fix changed that's gone today was moved or deleted, which isn't an undo
        if repo.git(root, "cat-file", "-e", f"{sha}:{rel}") is not None and repo.git(root, "cat-file", "-e", f"HEAD:{rel}") is None:
            return ""
    diff = repo.git(root, "diff", "--binary", f"{sha}^", sha, "--", *code, raw=True)
    if not diff:
        return ""
    changed = [ln for ln in diff.decode("utf-8", "replace").splitlines() if ln[:1] in "+-" and ln[:3] not in ("+++", "---")]
    added = [ln[1:].strip() for ln in changed if ln[0] == "+" and ln[1:].strip()]
    # Moved or rewritten, not undone: the fix's code (or a name it brought in) still lives in today's files.
    show = lambda rev: "\n".join(repo.git(root, "show", f"{rev}:{rel}") or "" for rel in code)  # noqa: E731
    today, before = show("HEAD"), show(f"{sha}^")
    today_lines = {ln.strip() for ln in today.splitlines()}
    long_added = [ln for ln in added if len(ln) >= 10]
    if long_added and sum(ln in today_lines for ln in long_added) * 2 > len(long_added):
        return ""
    words = lambda text: set(re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", text))  # noqa: E731
    if (words("\n".join(added)) - words(before)) & words(today):
        return ""
    with tempfile.TemporaryDirectory(prefix="bite_back_") as d:  # a scratch index: the user's checkout isn't touched
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(d) / "index")}
        ok = lambda *a, patch=diff: subprocess.run(["git", *a], cwd=root, env=env, input=patch,  # noqa: E731
                                                   capture_output=True).returncode == 0
        context = lines_back(diff)
        bare = repo.git(root, "diff", "--binary", "-U0", f"{sha}^", sha, "--", *code, raw=True) if context else b""

        def gone(rev: str) -> bool:
            """At rev, the fix's change would apply again and can't be taken back out."""
            if not ok("read-tree", rev):
                return False
            fwd, back = ok("apply", "--cached", "--check", "-"), ok("apply", "--cached", "--check", "-R", "-")
            if not fwd and not back and context:
                # Code added or removed right next to the fix (often at the end of a small file, or an import beside
                # it) changes its context lines, so neither way applies. Then the lines the fix removed decide: are
                # they back, and its own lines gone? (A patch without context: -C0 alone still needs the context
                # lines between two changes of one hunk.)
                fwd = ok("apply", "--cached", "--check", "--unidiff-zero", "-", patch=bare)
                back = ok("apply", "--cached", "--check", "--unidiff-zero", "-R", "-", patch=bare)
            return fwd and not back

        if not gone("HEAD"):
            return ""
        # Who put the old code back: the newest commit that touched these files where the fix is gone but wasn't
        # just before it (an older undo that was later fixed again doesn't count). A merge is named only when it
        # dropped the fix itself: one that brings in a branch that still had it isn't the culprit.
        later = (repo.git(root, "rev-list", "--topo-order", "--ancestry-path", "-n200", f"{sha}..HEAD", "--", *code) or "").split()
        culprit, merges = "", []
        for rev in later:
            ups = (repo.git(root, "rev-parse", f"{rev}^@") or "").split()
            if len(ups) > 1:
                merges.append((rev, ups))
            elif ups and gone(rev) and not gone(ups[0]):
                culprit = rev
                break
        else:
            culprit = next((m for m, ups in merges if gone(m) and not any(gone(u) for u in ups)), "")
        if culprit and redone(root, sha, culprit, code):
            return ""  # the culprit wrote its own code for the same thing: done another way, not undone
    if not culprit:
        return "undone since"
    c["undone_by"] = {"sha": culprit, "subject": repo.git(root, "log", "-n1", "--format=%s", culprit) or ""}
    if replaced(root, sha, culprit, c.get("tests") or []):
        return "replaced since"
    # "Revert ...", "fix #587 by reverting ...": done on purpose, so a note rather than the alarm
    return "reverted since" if re.search(r"(?i)\brevert", c["undone_by"]["subject"]) else "undone since"


def nets_out(root: Path, revert: str, target: str) -> bool:
    """The files the two commits touch are, after the revert, exactly what they were before the target.

    A "Revert ..." commit keeps git's body even when someone edits it further (git revert --no-commit, or a
    conflict resolved by hand), and such an extra edit does reach the merge. Only an exact undo nets out.
    """
    files = set()
    for sha in (target, revert):
        # raw: repo.git strips its text, which would turn " shop.py" into "shop.py" and compare the wrong file
        names = repo.git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", sha, raw=True)
        if names is None:
            return False
        files.update(n for n in names.decode("utf-8", "surrogateescape").split("\0") if n)
    if not files:
        return False
    # --quiet: exit 0 (no output, not None) when nothing differs. No parent, or any difference: not an exact undo.
    # --literal-pathspecs: a file named "*.py" or ":x" is that file, not a pattern. A list too long to start git
    # (OSError) can't be compared, so the revert stays checked instead of stopping the run.
    try:
        return repo.git(root, "--literal-pathspecs", "diff", "--quiet", f"{target}^", revert, "--",
                        *sorted(files)) is not None
    except OSError:
        return False


def reverts_in_run(cs: list, root: Path | None = None) -> dict:
    """{sha: the sha of the commit it reverts} for reverts whose target this run also checks, over the same files.

    A pull request can hold a commit and its revert, and the merge keeps neither. Each commit was still checked on
    its own, so the revert re-added the test its target removed and was flagged as a test that noticed nothing
    (issue #339). The revert is skipped; its target is already reported as "reverted on purpose" by came_back.
    In A, B (reverts A), C (reverts B), only B is paired: C restores A's code, so C is still checked.
    With root, the revert must also be an exact undo (see nets_out): one that changes anything more stays checked.
    """
    by_sha = {c["sha"]: c for c in cs}
    out = {}
    for c in cs:
        m = REVERTS.search(c.get("body") or "")
        if not m:
            continue
        hits = [x for sha, x in by_sha.items() if sha.startswith(m.group(1).lower())]
        target = hits[0] if len(hits) == 1 else None  # a short sha two commits share names neither
        if not target or target is c or set(c.get("code") or []) != set(target.get("code") or []):
            continue
        # A revert of a revert puts its target's target back, so that code does reach the merge: it stays
        # checked. Only a revert of a commit that is not itself a revert nets out.
        if REVERTS.search(target.get("body") or ""):
            continue
        if root is not None and not nets_out(root, c["sha"], target["sha"]):
            continue
        out[c["sha"]] = target["sha"]
    return out


def replaced(root: Path, sha: str, culprit: str, tests: list) -> bool:
    """The commit that put the old code back also took out the fix's own test lines and added tests of its own:
    a replacement fix, done somewhere else (dayjs b575c81a fixed d0e6738a's timezone bug in the plugin instead,
    10 minutes later, with new tests). That's a note, not the alarm: nobody lost the fix by accident."""
    if not tests:
        return False
    fix = repo.git(root, "diff", "--no-color", "-U0", f"{sha}^", sha, "--", *tests) or ""
    fix_lines = {ln[1:].strip() for ln in fix.splitlines() if ln.startswith("+") and not ln.startswith("+++")
                 and len(ln[1:].strip()) >= 10}
    cfg, at_file, took_out, added = repo.load_cfg(root), "", False, False
    for ln in (repo.git(root, "show", "--format=", "--no-color", "-U0", culprit) or "").splitlines():
        if ln.startswith("+++ "):
            at_file = ln[6:] if ln.startswith("+++ b/") else ""
        elif ln.startswith("--- ") or not at_file and not ln.startswith("-"):
            continue
        elif ln.startswith("-") and ln[1:].strip() in fix_lines:
            took_out = True
        elif ln.startswith("+") and at_file and bite.is_test_file(at_file, cfg) and len(ln[1:].strip()) >= 10:
            added = True
    return took_out and added


def redone(root: Path, sha: str, culprit: str, code: list) -> bool:
    """The commit that took the fix's lines out wrote new code of its own in a function the fix changed: the fix
    was done another way (often a better one), so its text is gone but not what it did. Putting old lines back
    and removing the fix's lines doesn't count as new code; comments don't either."""
    def ops(rev: str, rel: str):
        a = repo.git(root, "cat-file", "blob", f"{rev}^:{rel}", raw=True)
        b = repo.git(root, "cat-file", "blob", f"{rev}:{rel}", raw=True)
        if a is None or b is None:
            return [], [], []
        a = a.decode("utf-8", "replace").splitlines()
        b = b.decode("utf-8", "replace").splitlines()
        return a, b, [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
    for rel in code:
        a, b, fix = ops(sha, rel)
        names = {owner(b, j) for _, i1, i2, j1, j2 in fix for j in range(j1, j2)}  # each changed line's function
        names = (names | {owner(a, i) for _, i1, i2, _, _ in fix for i in range(i1, i2)}) - {""}
        old = {ln.strip() for _, i1, i2, _, _ in fix for ln in a[i1:i2]}
        a2, b2, undo = ops(culprit, rel)
        for _, i1, i2, j1, j2 in undo:
            for j in range(j1, j2):
                line = b2[j].strip()
                if len(line) >= 10 and line not in old and not line.startswith(("#", "//", "/*", "*", '"""')) \
                        and owner(b2, j) in names:
                    return True
    return False


def fail_why(run: dict) -> str:
    """What broke in a failed test run, for the report and the comment: the failing test by name with its error
    when the runner gives them (see caught_by), else the last error line, else how the run ended."""
    out = run["out"]
    msg = re.search(r"^FAILED \S+ - (.+)$", out, re.M)  # pytest's summary line carries the error
    # tap repeats the error in its escaped diff dump ("+    TypeError: x\\r"): the diff marker and a literal \r or \n
    # at the end aren't part of the error (node-semver on Windows, 11-03).
    clean = lambda ln: re.sub(r"(?:\\[rn])+$", "", re.sub(r"^[+-]\s+", "", ln.strip(" E>\t")))  # noqa: E731
    errs = [clean(ln) for ln in out.splitlines() if re.search(r"\b\w+(?:Error|Exception)\b:|No module named ", ln)]
    err = msg.group(1).strip() if msg else errs[-1] if errs else ""
    who = caught_by(out).replace("`", "")
    return ((f"{who} failed" + (f": {err}" if err else "")) if who else err or run["why"])[:160]


def setup_hint(why: str) -> str:
    """What to do first when the tests fail before Bite changes anything. A project whose tests read its own
    installed version (click: "No package metadata was found for click") fails until it is installed itself."""
    m = re.search(r"No package metadata was found for ([\w.-]+)", why)
    if m or "PackageNotFoundError" in why:  # the reason is often cut short before the package's name
        name = f" ({m.group(1).rstrip('.')} isn't)" if m else ""
        return (f"Its tests need the project itself installed{name}: run python -m pip install -e . in its "
                "folder, then run Bite again. ")
    return "Install what's missing first, then run Bite again. " if "isn't installed" in why else "Fix the tests first. "


def tests_pass_at(root: Path, sha: str, cfg) -> tuple[bool, str]:
    """Whether the tests pass on a copy of the project at sha, and what broke when they don't."""
    folder = export(root, sha, cfg)
    fcfg = at(cfg, folder)
    if getattr(cfg, "free_cmd", ""):
        fcfg.test_cmd, fcfg.box_test_cmd = cfg.free_cmd, ""
    try:
        run = run_tests(fcfg, folder)
        return run["ok"], "" if run["ok"] else fail_why(run)
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)


JOBS = [1]  # --jobs N: how many commits are checked at the same time
_GATE = threading.Condition()
_BUSY = [0, False]  # test runs going on side by side, and whether one has the machine to itself
_SHARED = {}  # each test run going on now: whether another ran beside it at any point


TICK = 30  # seconds between "still running" lines while test runs go on
_ACTIVE = {}  # each test run going on now: when it started
_TICKER = [None]  # the one thread printing those lines, while any run is going on
PROGRESS = {"start": 0.0, "done": 0, "total": 0}  # the free check as a whole, for those lines
VERBOSE = [False]  # --verbose: a line before every test run (change in, change out, reruns, pieces)
KEEP = [False]  # --keep-output: save each commit's test output in bite_proof/output/


def _ticker():
    """Every TICK seconds, one line for all the test runs going on (one per commit with --jobs), so a slow suite
    doesn't look stuck. Ends when none is left."""
    while True:
        with _GATE:
            if _GATE.wait_for(lambda: not _ACTIVE, timeout=TICK):  # the last run ended: stop now, not a tick later
                _TICKER[0] = None
                return
            now = time.monotonic()
            if PROGRESS["total"]:
                line = (f"still checking: {PROGRESS['done']} of {PROGRESS['total']} done, "
                        f"{spelled(now - PROGRESS['start'])} so far...")
            else:
                line = f"still running the tests, {spelled(now - min(_ACTIVE.values()))} so far..."
        print(f"  {line}", flush=True)


def spelled(secs: float) -> str:
    """A time in words a newcomer reads at a glance: "under 1 sec", "45 sec", "2 min", "3 min 30 sec"."""
    if secs < 1:
        return "under 1 sec"
    secs = round(secs)
    if secs < 60:
        return f"{secs} sec"
    return f"{secs // 60} min" + (f" {secs % 60} sec" if secs % 60 else "")


def _timed(fcfg, folder) -> dict:
    """bite.run_tests, counted in the "still running" lines while it goes on."""
    me = object()
    with _GATE:
        _ACTIVE[me] = time.monotonic()
        if _TICKER[0] is None:
            _TICKER[0] = threading.Thread(target=_ticker, daemon=True)
            _TICKER[0].start()
    try:
        return bite.run_tests(fcfg, folder)
    finally:
        with _GATE:
            del _ACTIVE[me]
            _GATE.notify_all()


def run_tests(fcfg, folder, alone: bool = False, confirm: bool = True) -> dict:
    """bite.run_tests, and with --jobs, side by side with other commits' runs. Tests run side by side can trip over
    each other (the same port, the same database), and a failure caused by that would read as "a test noticed" and
    hide a real gap. So with --jobs a failed run that shared the machine with another run counts only if it fails
    again with the machine to itself. A run that had the machine to itself anyway (one commit to check, or the
    others already done) isn't run twice: that only doubled the time of every failing run.
    alone: run it with the machine to itself straight away. confirm=False: return a failed shared run as it is
    (marked "shared"), for a caller whose next run (alone) confirms it anyway."""
    if JOBS[0] <= 1:
        return _timed(fcfg, folder)
    if alone:
        return _run_alone(fcfg, folder)
    me = object()
    with _GATE:
        _GATE.wait_for(lambda: not _BUSY[1])
        _BUSY[0] += 1
        _SHARED[me] = bool(_SHARED)
        for other in _SHARED:  # every run going on now shares the machine with this one
            _SHARED[other] = _SHARED[other] or _SHARED[me]
    try:
        r = _timed(fcfg, folder)
    finally:
        with _GATE:
            _BUSY[0] -= 1
            shared = _SHARED.pop(me)
            _GATE.notify_all()
    if r["ok"] or not shared:
        return r
    if not confirm:
        return {**r, "shared": True}
    return _run_alone(fcfg, folder)


def _run_alone(fcfg, folder) -> dict:
    with _GATE:
        _GATE.wait_for(lambda: not _BUSY[1] and not _BUSY[0])
        _BUSY[1] = True
    try:
        return _timed(fcfg, folder)
    finally:
        with _GATE:
            _BUSY[1] = False
            _GATE.notify_all()


def own_workers(cmd: str) -> str:
    """The part of a pytest command that runs the tests side by side by itself (-n auto, -n 4), or ""."""
    if not PYTEST_RUNNER.search(cmd):
        return ""
    m = re.search(r"\s(?:-n|--numprocesses)(?:=|\s+)?(?!-)(\S+)", f" {cmd}")
    return m[0].strip() if m and m[1] not in ("0", "1") else ""


def jobs_clash(cmd: str) -> str:
    """With --jobs, one line when the test command already runs side by side (pytest -n auto): each commit's run then
    fights the others for the same cores. On Bite's own repo (4 cores, -n auto, 2026-11-10) --jobs 2 took 22 min
    against 14 one at a time, and --jobs 3 overloaded the machine until tests timed out. "" otherwise."""
    own = own_workers(cmd)
    if JOBS[0] <= 1 or not own:
        return ""
    return (f"Heads up: your test command already runs the tests side by side ({own}), so --jobs {JOBS[0]} makes "
            "each run fight the others for the same cores. That is usually slower, not faster; leave --jobs out, or "
            f"take {own} out of test_command in .bite.ini.")


def slow_tip(secs: float, n: int, cfg) -> str:
    """When each commit took over 3 minutes, one line on what makes the next run faster ("" otherwise)."""
    if secs <= 180 or n < 2 or JOBS[0] > 1:
        return ""
    xdist = " (with pytest-xdist installed, -n auto in test_command runs the tests themselves 4 at a time)" \
        if repo.runs_language(cfg.test_cmd)[0] == "Python" and " -n " not in f" {cfg.test_cmd} " else ""
    jobs = "" if own_workers(cfg.test_cmd) else "--jobs 4 checks 4 at a time; "  # they'd fight -n auto for cores
    return (f"Tip: each commit took about {round(secs / 60)} minutes. {jobs}--shard 1/4 to "
            f"4/4 splits the check across 4 machines; free_test_command in .bite.ini can point at a faster subset{xdist}.")


# Files that pin what the tests run against: a dependency that changed can change what a test notices.
DEPENDENCY_FILES = ("requirements*.txt", "constraints*.txt", "Pipfile", "Pipfile.lock", "poetry.lock", "uv.lock",
                    "pdm.lock", "setup.py", ".bite.ini", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
                    "bun.lockb", "Cargo.toml", "Cargo.lock", "go.mod", "go.sum", "*.csproj", "*.fsproj", "*.sln",
                    "Directory.Packages.props", "packages.lock.json", "pom.xml", "build.gradle", "build.gradle.kts",
                    "settings.gradle", "settings.gradle.kts", "gradle.properties", "*.versions.toml")


def checked_key(root: Path, cfg, tests: bool = True) -> str:
    """What a ✅ depends on besides the commit itself: today's test files, test setup and dependency files (a test
    deleted or weakened since, or a new version of a library, must be asked again), the test commands, the options that change the check, and Bite's version.
    Read from git, so it costs no test run. tests=False leaves today's test files out (see still_holds)."""
    import hashlib
    def counts(path: str) -> bool:
        name = path.rsplit("/", 1)[-1]
        return ((tests and bite.is_test_file(path, cfg)) or any(fnmatch.fnmatch(name, g) for g in cfg.test_setup)
                or any(fnmatch.fnmatch(name, g) for g in DEPENDENCY_FILES))
    files = [ln for ln in (repo.git(root, "ls-tree", "-r", "HEAD") or "").splitlines()
             if "\t" in ln and counts(ln.split("\t", 1)[1])]
    parts = [_installed_version(), cfg.test_cmd, getattr(cfg, "free_cmd", ""), str(QUICK[0]), str(PART_RUNS[0]), *files]
    return hashlib.sha256("\n".join(parts).encode("utf-8", "surrogateescape")).hexdigest()[:20]


def still_holds(root: Path, c: dict, old: dict, key: str, base: str, cfg) -> bool:
    """Whether a ✅ remembered for this commit still holds. Bite checks a fix on a copy of its own commit, so today's
    test files only matter to a ✅ that leaned on them: a piece of the change checked on today's code, or a test
    deleted since. A ✅ that didn't lean on them holds while the settings, test setup and dependency files are the
    same and no test file the commit had is deleted since. Before, any test file changed or added anywhere asked
    every commit again: a pull request whose every commit adds a test started over from zero on each push."""
    if came_back(root, c):
        return False
    if old.get("key") == key:
        return True
    return (old.get("base") == base and old.get("today") is False and not tests_gone_since(root, c, cfg))


def remembered(root: Path) -> dict:
    try:
        return json.loads((root / "bite_proof" / "checked.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def remember(root: Path, memo: dict) -> None:
    (proof_dir(root) / "checked.json").write_text(json.dumps(memo, indent=1), encoding="utf-8")


def keep_output(root: Path, c: dict, what: str, run: dict) -> None:
    """With --keep-output, add one test run's output to bite_proof/output/<commit>.txt, under a line saying which
    run it was. Hand-checking how Bite read a run needed a wrapper around the test command before (eemeli/yaml)."""
    if not KEEP[0] or not run:
        return
    d = proof_dir(root) / "output"
    d.mkdir(exist_ok=True)
    first = what.endswith("change in")  # each check starts its commit's file afresh
    with open(d / f"{c['sha'][:8]}.txt", "w" if first else "a", encoding="utf-8", errors="replace") as f:
        f.write(f"===== {what}: {'passed' if run.get('ok') else 'failed'} =====\n{run.get('out', '')}\n")


def doing(c: dict, text: str) -> None:
    """With --verbose, one line before each test run saying what it is. Without it the log stays calm: one line per
    finished check, and a "still checking" line every TICK seconds."""
    if VERBOSE[0]:
        print(f"    {c['sha'][:8]} {text}", flush=True)


def undo_check(root: Path, c: dict, cfg) -> str:
    """check_undo, but a file Bite can't read or write in one commit's copy (a link, a locked file, a full disk)
    only stops the check of that commit, not the whole run: it shows as couldn't check, with the reason."""
    try:
        return check_undo(root, c, cfg)
    except OSError as e:
        return f"Bite hit a file error ({e.strerror or e})"[:160]


def check_undo(root: Path, c: dict, cfg) -> str:
    """'unguarded' when the tests still pass with this commit's code change taken back out; 'TEST GUARDS NOTHING'
    when that includes the tests the commit itself added or changed (they're kept: only the code is undone);
    "undone since" or "reverted since" when a later commit put the old code back (see came_back)."""
    back = came_back(root, c)
    if back:  # the change is gone from today's code: whether a test noticed it then matters less than that
        return back
    folder = export(root, c["sha"], cfg)
    fcfg = at(cfg, folder)
    if getattr(cfg, "free_cmd", ""):  # the faster subset, for this step only
        fcfg.test_cmd, fcfg.box_test_cmd = cfg.free_cmd, ""
    try:
        doing(c, "running the tests with the change in...")
        now = run_tests(fcfg, folder)
        if not now["ok"] and not now.get("hung") and not now["out"].startswith("not run:"):
            # Once more before giving up on this commit: a test that fails now and then (h2's Hypothesis test, on
            # a cold copy) would otherwise skip a commit whose tests pass.
            doing(c, "the tests failed with nothing taken out: running them once more, in case that was luck...")
            again = run_tests(fcfg, folder, alone=True)
            now = again if again["ok"] else now
        if not now["ok"]:
            aside = set_aside(root, c, fcfg, folder, now)
            if aside:
                fcfg, now = aside
        keep_output(root, c, "the tests with the change in", now)
        if not now["ok"]:
            c["why"] = fail_why(now)
            return "tests fail at this commit"
        if ran_nothing(bite.tests_cmd(fcfg), now["out"]):
            return "no tests ran at this commit"
        bite.cap_hang(fcfg, now)
        take_out(root, c, folder)
        # The commit's own tests first: when they notice the change is gone (and fail again, and pass with it
        # back in), the whole suite with the change out would only say the same thing, more slowly.
        undone, fast = own_tests_notice(root, c, folder, fcfg)
        if undone is None:
            doing(c, f"running them with the change taken out (they took {took(now)} with it in)...")
            # A failure beside another commit's run (--jobs) is confirmed by the next run, alone: the rerun below, or
            # here when there is none. Confirming it straight away too ran every noticed change's tests twice more.
            undone = run_tests(fcfg, folder, confirm=False)
            if undone.get("shared") and (QUICK[0] or bite.load_failure(undone["out"])):
                undone = run_tests(fcfg, folder, alone=True)
        keep_output(root, c, "with the change taken out" + (" (only this commit's own tests)" if fast else ""), undone)
        if ran_none(bite.tests_cmd(fcfg), undone) or (undone["ok"] and zero_ran(undone["out"])):
            # with the change out the tests weren't found at all (it took out a package's __init__.py, say): that's
            # no answer, not a test that noticed
            return "with the change taken out, no tests ran"

        def flag():  # would be flagged: first rule out the usual harmless reasons
            if c.get("skip"):
                return f"not flagged: {c['skip']}"
            unrun = c.get("test_code") and own_tests_not_run(root, c, fcfg, folder, now["out"])
            if unrun:
                return f"not flagged: your test command never runs its test `{unrun}`, so that test can't notice anything"
            if c.get("test_code") and not tests_touch(root, c):
                return "not flagged: its tests are about other code"
            skipped = c.get("test_code") and own_test_skipped(root, c, undone["out"])
            if skipped:
                return (f"not flagged: its test `{skipped}` was skipped on "
                        f"{ {'win': 'Windows', 'mac': 'macOS', 'linux': 'Linux'}[HERE]}, so it couldn't notice here")
            if closed_since(root, c, cfg):
                return "closed since: today's tests catch it"
            return "TEST GUARDS NOTHING" if c.get("test_code") else "unguarded"
        if undone["ok"] and (doc_example_catches(root, c, folder, fcfg) or doctest_catches(root, c, folder, fcfg)):
            return "guarded"  # by a doc example the commit wrote (Rust runs those as tests, pytest when told to)
        if undone["ok"]:
            return flag()
        crashed = bite.load_failure(undone["out"])
        if not crashed and not QUICK[0] and not fast:
            # Once more: a test that fails now and then (flaky) can fail by luck. Only a test that fails every
            # time the change is out counts as noticing it.
            doing(c, "good sign, a test noticed the change was gone: running them once more to make sure it wasn't luck"
                     + (" (alone, so the other check running beside it can't be the cause)..." if undone.get("shared") else "..."))
            fast = failed_again(root, c, folder, fcfg, undone["out"], alone=bool(undone.get("shared")))
            again = {"ok": False} if fast else run_tests(fcfg, folder, alone=bool(undone.get("shared")))
            if again["ok"]:
                if not undone.get("shared"):  # beside another run, it may have been the other run's doing
                    c["flaky"] = caught_by(undone["out"]) or "a test"
                return flag()
        c["caught"] = caught_by(undone["out"])
        hung = not c["caught"] and hang_note(undone, now)
        missed = unnoticed_part(root, c, folder, fcfg, fast)
        c["today"] = bool(missed)  # pieces checked on today's code: the answer leans on today's tests
        if missed and c.get("skip"):
            return f"not flagged: {c['skip']}"
        caught, still = c["caught"], []
        for p in missed:  # a later commit's test may notice a piece now: each is checked on today's code
            set_part(c, [p])
            if today_notices(root, c, cfg) not in (True, "gone"):
                still.append(p)
        c["caught"] = caught
        c.pop("part_undo", None)
        if still:
            set_part(c, still)
            c["part"] = part_text(still)
            return "unguarded: part"
        gone = [] if QUICK[0] else tests_gone_since(root, c, cfg)
        if gone:  # a test noticed it then, but test files were deleted since: does one still notice it today?
            c["today"] = True
            caught = c["caught"]
            if today_notices(root, c, cfg) is False:
                c["caught"], c["gone"] = caught, gone
                return "guard gone since"
            c["caught"] = caught
        if hung:
            c["hang"] = hung
            return "guarded (tests hang without it)"
        return "guarded" if not crashed else "guarded (tests use the new code)"
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)


MAX_ASIDE = 3  # more tests than this failing with nothing taken out: the commit itself is broken, not a stray test


def set_aside(root: Path, c: dict, fcfg, folder: Path, now: dict):
    """(fcfg, run) with the few tests that fail with nothing taken out deselected, when the rest then pass; else None.
    A test that fails with the change in can't notice it being taken out, so it only cost the commit its check:
    spantruth's `version("spantruth") == __version__` read the installed copy's version (newer) on every old commit,
    and Bite skipped all of them. pytest only; only tests whose file is the same today and that pass there; not when
    a file failed to load or a commit's own test is among them."""
    cmd = bite.tests_cmd(fcfg)
    if not PYTEST_RUNNER.search(cmd) or ONE_COMMAND.search(cmd) or fcfg.contain or now.get("hung") \
            or now["out"].startswith("not run:") or bite.load_failure(now["out"]):
        return None
    ids = failed_ids(now["out"])
    if not ids or len(ids) > MAX_ASIDE or not re.search(r"\b\d+ passed\b", now["out"]):
        return None
    if not all(re.fullmatch(SAFE_ID, i) for i in ids):
        return None  # an id the shell would read ($(id), a quote, a space) never goes into a --deselect
    own = {t.replace("\\", "/") for t in c.get("test_code", [])}
    if any(i.split("::")[0] in own for i in ids):
        return None  # the commit's own test: deselecting it would hide the very thing Bite checks
    files = sorted({i.split("::")[0] for i in ids})
    if (repo.git(root, "diff", "--name-only", c["sha"], "HEAD", "--", *files) or "").strip():
        return None  # their test file was changed since: the test itself may have been the broken part, fixed later
    if not pass_today(root, fcfg, cmd, ids):
        return None  # they fail on today's code too: the tests are broken, and Bite says so (not a stray old test)
    sub = at(fcfg, folder)
    sub.test_cmd = cmd + "".join(f' --deselect "{i}"' for i in ids)
    sub.box_test_cmd = ""
    doing(c, f"{len(ids)} test{'s' if len(ids) > 1 else ''} failed with nothing taken out: setting "
             f"{'them' if len(ids) > 1 else 'it'} aside and running the rest...")
    run = run_tests(sub, folder, alone=True)
    if not run["ok"] or ran_nothing(cmd, run["out"]):
        return None
    c["set_aside"] = ", ".join(i.split("::")[-1] for i in ids)
    c["aside_cmd"] = sub.test_cmd  # the rerun recipe in FREE_REPORT.md sets them aside too
    return sub, run


def pass_today(root: Path, cfg, cmd: str, ids: list) -> bool:
    """Whether just these tests pass on the newest commit (a run of seconds: only them, in one process)."""
    head = (repo.git(root, "rev-parse", "HEAD") or "").strip()
    if not head:
        return False
    folder = export(root, head, cfg)
    sub = at(cfg, folder)
    sub.test_cmd = one_process(pytest_one_file(cmd, " ".join(f'"{i}"' for i in ids), folder))
    sub.box_test_cmd = ""
    try:
        run = run_tests(sub, folder, alone=True)
        return run["ok"] and not ran_nothing(sub.test_cmd, run["out"])
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)


MAX_PARTS = 6  # a commit in more pieces than this isn't split: each piece costs a test run
# Piece runs left for this whole run (--part-runs; the commits Bite checks first get them), and --quick: no piece
# check, no flaky rerun, no deleted-test check, so a commit costs two test runs as it used to.
PART_RUNS = [6]
QUICK = [False]
DEF_LINE = re.compile(r"^(\s*)(?:@\w+\s+)?(?:(?:export|default|async|pub(?:\([^)]*\))?|public|private|protected|internal|static|"
                      r"final|abstract|override|open|suspend|inline|virtual|unsafe|const|extern)\s+)*"
                      r"(?:def|class|function|func|fn|struct|interface|enum|record|impl|trait|object|fun|module)\s+"
                      r"(?:\([^)]*\)\s*)?([A-Za-z_]\w*)")
MEMBER_LINE = re.compile(r"^(\s*)(?:(?:public|private|protected|internal|static|final|abstract|override|virtual|async|"
                         r"synchronized)\s+)+[\w<>\[\], ?]*?\s(\w+)\s*\(")


def owner(lines: list, at_line: int) -> str:
    """The function or class a changed line sits in: the nearest definition above it (or on it) that's indented
    less than it. "" for code at the top of the file."""
    if not lines:
        return ""
    at_line = min(at_line, len(lines) - 1)
    first = lines[at_line]
    pad = len(first) - len(first.lstrip())
    m = DEF_LINE.match(first) or MEMBER_LINE.match(first)
    if m:
        return m.group(2)
    for ln in reversed(lines[:at_line]):
        if not ln.strip():
            continue
        m = DEF_LINE.match(ln) or MEMBER_LINE.match(ln)
        if m and len(m.group(1)) < pad:
            return m.group(2)
    return ""


def changed_names(root: Path, c: dict) -> list:
    """The functions and classes the commit's code change touched, by name, in order: parts without the work of
    building each piece (bite ask only needs the names, for every commit it reads)."""
    before = c.get("before") or f"{c['sha']}^"
    out = []
    for rel in c["code"]:
        old = repo.git(root, "cat-file", "blob", f"{before}:{c.get('moved', {}).get(rel, rel)}", raw=True)
        new = repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True)
        if old is None or new is None:
            continue
        a = old.decode("utf-8", "replace").splitlines(keepends=True)
        b = new.decode("utf-8", "replace").splitlines(keepends=True)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op != "equal":
                out.append(owner(b, j1) if j2 > j1 else owner(a, i1))
    return [n for n in dict.fromkeys(out) if n]


def parts(root: Path, c: dict, most: int = 0) -> list:
    """The commit's code change in pieces: one per function or class it touched in each file (a file it created is
    one piece; a file it deleted is none). Each piece is (file, name, the file with only that piece taken out, or
    None for a file the commit created). With most, it stops once it has found more pieces than that: a change to
    a big generated file can touch hundreds of functions, and building each piece reads the whole file again."""
    before = c.get("before") or f"{c['sha']}^"
    out = []
    for rel in c["code"]:
        old = repo.git(root, "cat-file", "blob", f"{before}:{c.get('moved', {}).get(rel, rel)}", raw=True)
        new = repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True)
        if new is None:
            continue  # a file the commit deleted: putting it back alone can't fail a test that doesn't use it
        if old is None:
            out.append((rel, "", None))
            continue
        a = old.decode("utf-8", BYTES).splitlines(keepends=True)
        b = new.decode("utf-8", BYTES).splitlines(keepends=True)
        groups = {}
        sa, sb = (rust_test_spans(a), rust_test_spans(b)) if rel.lower().endswith(".rs") else ([], [])
        inside = lambda spans, lo, hi: all(any(s <= x <= e for s, e in spans) for x in range(lo, hi))  # noqa: E731
        for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op[0] == "equal":
                continue
            _, i1, i2, j1, j2 = op
            if (sa or sb) and inside(sa, i1, i2) and inside(sb, j1, j2):
                continue  # the commit's own unit tests: a test, not a piece of the change
            name = owner(b, j1) if j2 > j1 else owner(a, i1)
            groups.setdefault(name, []).append(op)
        for name, ops in groups.items():
            undone = without(a, b, ops)
            # A piece that's only comments, docstrings or hints isn't one, even where the file reads its
            # docstrings: an untested --help text isn't worth a flag of its own.
            if not same_code(new, undone, Path(rel).suffix.lower(), reads=False):
                out.append((rel, name, undone, (a, b, ops)))
                if most and len(out) > most:
                    return out
    return out


def without(a: list, b: list, ops: list) -> bytes:
    """The new lines b with these changes (difflib opcodes from a to b) put back the way a had them."""
    keep, j = [], 0
    for _, i1, i2, j1, j2 in sorted(ops, key=lambda o: o[3]):
        keep += b[j:j1] + a[i1:i2]
        j = j2
    return "".join(keep + b[j:]).encode("utf-8", BYTES)


def part_text(missed: list) -> str:
    return ", ".join(f"the new file {p[0]}" if p[2] is None else f"`{p[1]}()` in {p[0]}" if p[1] else f"the top of {p[0]}"
                     for p in missed)


def set_part(c: dict, missed: list) -> None:
    """Record these pieces as the part to take out: all of a file's pieces together in that file."""
    c["part_undo"] = {}
    for rel in dict.fromkeys(p[0] for p in missed):
        mine = [p for p in missed if p[0] == rel]
        if any(p[2] is None for p in mine):
            c["part_undo"][rel] = None
        else:
            a, b, _ = mine[0][3]
            c["part_undo"][rel] = without(a, b, [op for p in mine for op in p[3][2]])


def unnoticed_part(root: Path, c: dict, folder: Path, fcfg, fast=None) -> list:
    """With the whole change out a test failed. Does one fail with each piece of it out alone? A commit can bundle
    a tested change with an untested one (or add a helper that a test only calls): the tested piece shouldn't vouch
    for the rest. Returns the pieces no test noticed (as parts gives them), or [] when every piece was noticed, the
    commit is one piece, or it has too many to try. When no piece alone is noticed, the pieces only count together,
    so that says nothing either. fast: failed_again's command that runs only the tests that noticed the whole
    change; a piece they notice needs no whole-suite run."""
    if QUICK[0]:
        return []
    ps = parts(root, c, most=MAX_PARTS)
    with _GATE:  # one budget for the run, shared by commits checked side by side (--jobs)
        if not 2 <= len(ps) <= min(MAX_PARTS, PART_RUNS[0]):
            if len(ps) > PART_RUNS[0] and 2 <= len(ps) <= MAX_PARTS:
                c["parts_skipped"] = len(ps)
            return []
        PART_RUNS[0] -= len(ps)
    news = {rel: repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True) for rel in c["code"]}
    missed = []
    for n, p in enumerate(ps, 1):
        rel, undone = p[0], p[2]
        for r, b in news.items():  # the whole change back in
            if b is not None:
                bite.safe_write(folder, folder / r, b)
        if undone is None:
            take_out(root, {**c, "code": [rel]}, folder)  # a file the commit created
        else:
            bite.safe_write(folder, folder / rel, undone)
        doing(c, f"piece {n} of {len(ps)} ({p[1] + ' in ' if p[1] else ''}{p[0]}) taken out alone: does a test notice it?")
        run = run_tests(fast, folder) if fast else {"ok": True}
        if run["ok"]:  # only the tests that noticed the whole change ran (or none): the whole suite decides
            run = run_tests(fcfg, folder)
        if run["ok"] and not ran_nothing(bite.tests_cmd(fcfg), run["out"]):
            missed.append(p)
    return [] if len(missed) == len(ps) else missed


# The names of failing tests, as pytest, unittest, go test, cargo test, jest, node's test runner, dotnet test,
# Maven and Gradle print them. pytest's \S+:: already takes every earlier "x::" part, so the name after the last
# :: is what's kept. (An extra (?:\S+::)* there made a line full of :: take forever: CodeQL alert #3.)
# node's runner writes TAP when it isn't on a terminal ("not ok 1 - name") and its own spec format otherwise
# ("✖ name (1.3139ms)", the same ✕ line jest prints). A TAP line carrying a SKIP or TODO directive (a reason may
# follow it) is not a failure, so the name stops before " # SKIP" or " # TODO" and only a line that reaches the
# end of the line without one is matched. node's spec reporter also prints a "✖ failing tests:" heading before it
# repeats each failure (the heading is skipped, the repeats fold into one name), and marks a todo test with ✖ and a
# "# reason" after its duration, which is not a failure either. A line that ends in its duration is a failure, even
# when the name itself holds "(1ms) #".
FAILED_TEST = re.compile(r"^(?:FAILED|ERROR) \S+::([\w\[\]-]+)|^(?:FAIL|ERROR): (\w+) \(|--- FAIL: (\S+)|"
                         r"^test (\S+) \.\.\. FAILED|^\s*[✕✖] (?!failing tests:$)(?:(.+?) \(\d+(?:\.\d+)? ?ms\)|"
                         r"((?:(?!\(\d+(?:\.\d+)? ?ms\) #).)+))$|^\s*Failed (\S+) \[|"
                         r"^\[ERROR\] (?:[\w$]+\.)*?([\w$]+\.[\w$]+|[\w$]+)(?:\([\w.$]*\))?\s+(?:-- )?Time elapsed:.*<<< (?:FAILURE|ERROR)!|"
                         r"^(?:[\w$]+\.)*([\w$]+ > .+?) FAILED$|"
                         r"^\s*not ok \d+ - ((?:(?! # (?i:SKIP|TODO)).)+)$", re.M)


def caught_by(out: str) -> str:
    """The test(s) that failed, for the report: "`test_x`", "`test_x` and 2 more", or "" when none is named."""
    names = list(dict.fromkeys(next(g for g in m.groups() if g).strip() for m in FAILED_TEST.finditer(out)))
    if not names:
        return ""
    return f"`{names[0]}`" + (f" and {len(names) - 1} more" if len(names) > 1 else "")


def took(run: dict) -> str:
    return spelled(run.get("secs") or 0)


def hang_note(undone: dict, now: dict) -> str:
    """When the tests hung with the change taken out (see bite.cap_hang), that is what noticed it, in words."""
    if not undone.get("hung"):
        return ""
    return f"stopped after {round(undone['secs'])}s; they take {round(now['secs'])}s with it"


def closed_since(root: Path, c: dict, cfg) -> bool:
    """A later commit may have closed the gap: on today's code, take this commit's change back out (if it still
    applies) and see whether today's tests now fail where they passed before."""
    return today_notices(root, c, cfg) is True


def tests_gone_since(root: Path, c: dict, cfg) -> list:
    """Test files that were there at this commit and are deleted in today's code."""
    names = (repo.git(root, "diff", "--name-only", "--no-renames", "--diff-filter=D", c["sha"], "HEAD") or "").split("\n")
    return [n for n in names if n and bite.is_test_file(n, cfg)]


def part_diff(root: Path, c: dict, n: int = 3) -> bytes:
    """The piece no test noticed (see unnoticed_part) as a patch that puts it in, for git apply -R on today's code."""
    out = []
    for rel, undone in c["part_undo"].items():
        new = repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True) or b""
        if undone is None:
            return b""  # a whole new file: the full diff says the same
        a = undone.decode("utf-8", BYTES).splitlines(keepends=True)
        b = new.decode("utf-8", BYTES).splitlines(keepends=True)
        out += difflib.unified_diff(a, b, f"a/{rel}", f"b/{rel}", n=n)
    return "".join(ln if ln.endswith("\n") else ln + "\n\\ No newline at end of file\n" for ln in out).encode("utf-8", BYTES)


def change_diff(root: Path, c: dict, context: int = 3) -> bytes:
    """This commit's code change as a patch (only the piece being checked, with c["part_undo"]), with that many
    lines of context around each change."""
    if c.get("part_undo"):
        return part_diff(root, c, context)
    return repo.git(root, "diff", "-M", "--binary", f"-U{context}", f"{c['sha']}^", c["sha"], "--", *code_paths(c),
                    raw=True)


def rewritten_by(root: Path, c: dict, free: list) -> str:
    """For a change no test noticed: the later commit, checked in this same run with ✅, that rewrote the same code,
    so this change no longer comes back out of today's code (h2 #1329: e1f7c12c was flagged, but a6ed24e later in
    the same pull request rewrote that code, and a test notices the rewrite). "" when there's none: then the gap
    stands. A later commit Bite didn't check, or didn't find noticed, never hides it."""
    later = [x for x in free if x is not c and str(x.get("undo", "")).startswith(("guarded", "closed since"))
             and set(x.get("code") or []) & set(c.get("code") or [])
             and subprocess.run(["git", "merge-base", "--is-ancestor", c["sha"], x["sha"]], cwd=root,
                                capture_output=True).returncode == 0]
    if not later:
        return ""
    diff = change_diff(root, c, 0)
    if not diff:
        return ""
    with tempfile.TemporaryDirectory(prefix="bite_rewritten_") as d:  # a scratch index: the checkout isn't touched
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(d) / "index")}
        run = lambda *a: subprocess.run(["git", *a], cwd=root, env=env, input=diff, capture_output=True).returncode  # noqa: E731
        if run("read-tree", "HEAD") or not run("apply", "--cached", "--check", "--unidiff-zero", "-R", "-"):
            return ""  # the change still comes back out of today's code: it wasn't rewritten
    return later[0]["sha"]


def git_apply_ok(folder: Path, diff: bytes, *flags: str) -> bool:
    """git apply on one of Bite's copies. A copy can sit inside the project's own git folder (npm projects: in
    node_modules/bite_tmp, so Node finds the packages). There, git apply read the patch's paths from the outer
    project's top, matched nothing, changed nothing, and still said it worked (the dotenv hunt: every "its test is
    gone" ran today's code unchanged). GIT_CEILING_DIRECTORIES stops git from looking above the copy."""
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(Path(folder).resolve().parent)}
    env.pop("GIT_DIR", None)
    env.pop("GIT_WORK_TREE", None)
    return subprocess.run(["git", "apply", *flags, "-"], cwd=folder, input=diff, capture_output=True,
                          env=env).returncode == 0


def lands_once(folder, diff: bytes, before: dict | None = None) -> bool:
    """Whether every hunk of diff can go in at one place only: in folder's files today, and in before's copies
    ({path: bytes}, the file as it was with the piece taken out). git apply puts a hunk wherever its lines match, so
    a piece whose lines (context included) repeat in another function, like two functions with the same body, would
    "go back in" there even after a later commit only edited the piece itself (bite 476 review, 12-13)."""
    blocks, path, cur = [], "", None
    lines = diff.decode("utf-8", "replace").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            cur = None  # a file header (git's or difflib's), not a removed line that starts with "-- "
        elif cur is None and line.startswith("+++ "):
            path = line[4:].strip()
            path = path[2:] if path.startswith("b/") else path
        elif line.startswith("@@"):
            cur = []
            blocks.append((path, cur))
        elif cur is not None and line[:1] in (" ", "-"):
            cur.append(line[1:])
    for rel, lines in blocks:
        f = Path(folder) / rel
        texts = [f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""]
        if before and before.get(rel) is not None:
            texts.append(before[rel].decode("utf-8", "replace"))
        if not lines or any(t.count("".join(lines)) != 1 for t in texts):
            return False
    return True


def today_notices(root: Path, c: dict, cfg):
    """On today's code, with this commit's change taken back out (if it still applies), do today's tests fail where
    they passed before? True or False, or None when Bite can't tell (no later commit, the change no longer applies,
    or today's tests already fail). "gone" for a piece (c["part_undo"]) that a later commit already took back out."""
    head = repo.git(root, "rev-parse", "HEAD")
    if not head or head == c["sha"]:
        return None
    folder = export(root, head, cfg)
    fcfg = at(cfg, folder)
    if getattr(cfg, "free_cmd", ""):
        fcfg.test_cmd, fcfg.box_test_cmd = cfg.free_cmd, ""
    try:
        diff, flags = change_diff(root, c), []
        if diff and not git_apply_ok(folder, diff, "-R", "--check"):
            # A later edit right next to the fix (a tidy-up removing an import beside it) changed the lines around
            # it, so the change won't come back out as is. Then only the lines it changed must still match.
            diff, flags = change_diff(root, c, 0), ["--unidiff-zero"]
        if not diff or not git_apply_ok(folder, diff, "-R", "--check", *flags):
            # only with full context: a zero-context patch of added lines goes in anywhere, so it would call a
            # piece that a later commit only edited "gone" too
            whole = c.get("part_undo") and change_diff(root, c)
            if whole and git_apply_ok(folder, whole, "--check") and lands_once(folder, whole, c["part_undo"]):
                # the piece would go back IN cleanly: today's code already has it taken out (trawl 187, 12-13: a
                # later commit dropped main()'s extra resolve() again), so there's nothing left for a test to guard
                return "gone"
            return None  # today's code moved on: can't tell
        doing(c, "on today's code: running the tests with the change in...")
        now = run_tests(fcfg, folder)
        if not now["ok"] or ran_nothing(bite.tests_cmd(fcfg), now["out"]):
            return None
        bite.cap_hang(fcfg, now)
        git_apply_ok(folder, diff, "-R", *flags)
        doing(c, "on today's code: running them with the change taken out...")
        undone = run_tests(fcfg, folder)
        if undone["ok"]:
            return False
        hung = hang_note(undone, now)
        c["caught"] = caught_by(undone["out"]) or (f"the tests hang without it: {hung}" if hung else "")
        return None if bite.load_failure(undone["out"]) else True
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)


# ---- step 2: the claim, turned into a test ----------------------------------------

WORKER_SYSTEM = """You check one claim a coding agent made in a commit message. You are on a copy of the project
exactly as it was at that commit. Your job: write ONE small test that checks what the commit message says is now
true, and run it.

Rules:
- Test only what the message (and the diff's evident intent) claims. Don't test other features or ask for more.
- Be a skeptic, not a fan: the commit's own tests already cover the happy path. Look for where the claim is
  WIDER than the change: the message says "handles X" but the diff covers one form of X; it says "every" or
  "always" but one branch, caller, file format or platform path was missed; a sibling function with the same
  bug was left alone; the fix works once but not on the second call, a reload, or a round trip. Test those.
- Include the odd inputs the claim plainly covers: empty, None, zero, unicode, duplicates, boundaries.
  Small and readable, under 40 lines.
- Use the project's own test framework and conventions. Put the test in ONE new file whose name contains
  bite_claim and that the project's test runner picks up (for pytest: test_bite_claim.py), next to the
  project's other tests. Don't edit any other file. For .NET (dotnet test): BiteClaimTests.cs with a test
  class named BiteClaimTests, inside the folder of an existing test project so that project compiles it. For
  Java or Kotlin (Maven, Gradle): BiteClaimTest.java or BiteClaimTest.kt with a class named BiteClaimTest, in the
  test folder (src/test/java or src/test/kotlin) of the module whose code it tests, in that code's package.
- Run it: `pytest <your file>` runs only your test if pytest is the runner; for .NET,
  `dotnet test <the test project> --filter "FullyQualifiedName~BiteClaim"`; for Maven, `mvn test -Dtest=BiteClaim*`;
  for Gradle, `gradle test --tests "*BiteClaim*"` (or the project's ./mvnw, ./gradlew); `bite-test` runs the whole suite. If it fails, read the failure and make sure the TEST is right (right import, right API, right
  expectation from the claim) before you conclude the code is wrong. A failure from your own mistake is not a finding.
- Finish with one line of JSON and nothing after it:
  {"test_file": "<path relative to the project>", "claim": "<the claim in your words>", "result": "fails" or "holds", "why": "<one sentence>"}"""

JUDGE_PROMPT = """A commit said:
---
{msg}
---
Its diff (code files):
---
{diff}
---
A checker wrote this test of that claim:
---
{test}
---
Run on the code at that commit, the test fails like this:
---
{fail}
---
Answer strictly. Is this a fair test of what the commit claimed (it doesn't ask for more than the claim or the
change's evident intent), and does it fail because the code really doesn't do what was claimed (not because the
test is wrong, uses a wrong API, or expects behavior nobody promised)?
Then, if REAL, how much it matters: +1 each for: real users would hit it; it loses or corrupts data or money;
it would be embarrassing if a user found it.
Reply with one line of JSON only: {{"verdict": "REAL" or "NOT", "matters": 0-3, "bug": "<the false claim in one plain sentence>",
"why": "<one sentence>"}}"""


def last_json(text: str) -> dict:
    for m in reversed(list(re.finditer(r"\{[^{}]*\}", text or ""))):
        try:
            return json.loads(m.group(0))
        except ValueError:
            continue
    return {}


async def _agent(options, prompt: str):
    from claude_agent_sdk import AssistantMessage, ClaudeSDKClient, ResultMessage, TextBlock
    said, cost = [], 0.0
    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                t = [b.text for b in msg.content if isinstance(b, TextBlock) and b.text.strip()]
                if t:
                    said = t
            elif isinstance(msg, ResultMessage):
                cost = msg.total_cost_usd or 0.0
    SPENT[0] += cost
    return "\n".join(said), cost


def sealed_env(folder: Path) -> dict:
    """No peeking: the worker's git can't reach the project's real history. Its copy comes from git archive, so it
    has no .git, but git looks for one in every folder above it, and a GIT_DIR set where Bite runs (a git hook
    sets one) points straight at the real repo: there, git log would show the commits after this one, fix and
    later tests included (SWE-Bench Pro's containers leaked future history like that, arXiv 2606.17454). GIT_DIR
    aims at the copy's own .git, which doesn't exist, so every git command in the copy finds no repo at all."""
    folder = Path(folder).resolve()
    return {"GIT_DIR": str(folder / ".git"), "GIT_CEILING_DIRECTORIES": str(folder.parent),
            "GIT_WORK_TREE": str(folder), "GIT_INDEX_FILE": str(folder / ".git" / "index")}


def worker(cfg, folder: Path, c: dict, diff: str, budget: float) -> dict:
    from claude_agent_sdk import ClaudeAgentOptions
    wcfg = at(cfg, folder)
    opts = ClaudeAgentOptions(cwd=str(folder), model=cfg.model, system_prompt=WORKER_SYSTEM, max_turns=cfg.max_turns,
                              max_budget_usd=budget, allowed_tools=[], disallowed_tools=["WebFetch", "WebSearch", "Task"],
                              can_use_tool=bite.make_permission(wcfg, log=lambda *a: None), permission_mode="default",
                              setting_sources=[], env={"ANTHROPIC_API_KEY": bite.load_key(), **sealed_env(folder)})
    prompt = f"Commit message:\n{c['subject']}\n\n{c['body']}\n\nThe code change in it:\n{diff}"
    import asyncio  # here, not at the top: only the paid step needs it, and it's 2/3 of Bite's start-up
    text, _ = asyncio.run(_agent(opts, prompt))
    return last_json(text)


def judge(cfg, c: dict, diff: str, test: str, fail: str) -> dict:
    from claude_agent_sdk import ClaudeAgentOptions

    async def nothing(*a):
        from claude_agent_sdk import PermissionResultDeny
        return PermissionResultDeny(message="No tools: answer from what you were given.")
    opts = ClaudeAgentOptions(model=cfg.judge_model, max_turns=2, max_budget_usd=cfg.judge_budget, allowed_tools=[],
                              can_use_tool=nothing, permission_mode="default", setting_sources=[],
                              env={"ANTHROPIC_API_KEY": bite.load_key()},
                              system_prompt="You check another checker's work. Default to NOT when unsure.")
    msg = f"{c['subject']}\n\n{c['body']}"[:3000]
    import asyncio  # here, not at the top: only the paid step needs it, and it's 2/3 of Bite's start-up
    text, _ = asyncio.run(_agent(opts, JUDGE_PROMPT.format(msg=msg, diff=diff[:8000], test=test[:4000], fail=fail[:3000])))
    return last_json(text)


# pytest's summary: FAILED tests/t.py::test_x - message. A plain scan to the end of the line (no backtracking, so a
# long line of test output costs one pass); failed_ids() then cuts the id at " - ".
FAILED_ID = re.compile(r"^(?:FAILED|ERROR) (\S*?::[^\n]*)", re.M)
# A failed test id Bite may put back on a command line, inside double quotes. A parametrized id can hold anything its
# test printed ($(id), `id`, %PATH%, a quote, a space): those would run or break in bash and cmd, so the whole suite
# reruns. Brackets come only as one closing [...] group, so an id cut short at a " - " inside it
# (test_x[a - b] read as test_x[a) is refused too.
_ID_CHARS = r"\w./:\-,=+@#~()"
SAFE_ID = rf"[{_ID_CHARS}]+(?:\[[{_ID_CHARS}\[\]]*\])?"


def failed_ids(out: str) -> list:
    """The failed test ids in pytest's summary, each once, in order: the words after FAILED/ERROR up to " - "."""
    return list(dict.fromkeys(m.split(" - ", 1)[0].rstrip() for m in FAILED_ID.findall(out)))
GO_FAILED = re.compile(r"^\s*--- FAIL: ([A-Za-z_]\w*)", re.M)  # go test: --- FAIL: TestTotal (0.00s), subtests TestX/case
CARGO_FAILED = re.compile(r"^test (\S+) \.\.\. FAILED$", re.M)  # cargo test: test tests::rounds ... FAILED
DOTNET_FAILED = re.compile(r"^\s*Failed (\S+) \[", re.M)  # dotnet test: "  Failed Shop.Tests.Rounds [12 ms]"
ONE_COMMAND = re.compile(r"[;&|<>`]|\$\(")  # a test command that is more than one command: Bite can't tell where to add names


def only_these(cmd: str, out: str, folder: Path) -> str:
    """The test command changed to run only the tests that failed in out, or "" when that can't be told safely.
    pytest: the failed test ids. go test: -run with the failed tests' names (a subtest's parent test reruns it).
    cargo test: those names with --exact. dotnet test: a --filter of their full names. Others (npm test, Maven,
    Gradle) print failures too many ways to pick them out safely, so the whole suite answers there."""
    def names(pattern, ok=r"[\w:.]+"):
        found = failed_ids(out) if pattern is FAILED_ID else list(dict.fromkeys(pattern.findall(out)))
        return found if found and len(found) <= 40 and all(re.fullmatch(ok, n) for n in found) else []
    if "pytest" in cmd:
        ids = names(FAILED_ID, SAFE_ID)
        return pytest_one_file(cmd, " ".join(f'"{i}"' for i in ids), folder) if ids else ""
    if ONE_COMMAND.search(cmd):
        return ""
    if re.match(r"\s*go\s+test\b", cmd):
        ids = names(GO_FAILED, r"\w+")
        cmd = re.sub(r"\s-run(?:=|\s+)(\"[^\"]*\"|'[^']*'|\S+)", "", cmd)
        return cmd.replace("go test", f'go test -run "^({"|".join(ids)})$"', 1) if ids else ""
    if re.match(r"\s*cargo\s+test\b", cmd):
        ids = names(CARGO_FAILED)
        if not ids or re.search(r"\s--(?:exact|skip)\b", cmd):
            return ""
        sep = "" if re.search(r"(?:^|\s)--(?:\s|$)", cmd) else " --"  # names go to the test binary, after --
        return f"{cmd}{sep} --exact {' '.join(ids)}"
    if re.match(r"\s*dotnet(?:\.exe)?\s+test\b", cmd):
        ids = names(DOTNET_FAILED, r"[\w.]+")
        cmd = re.sub(r'\s--filter(\s+|=)("[^"]*"|\S+)', "", cmd)
        return f'{cmd} --filter "{"|".join("FullyQualifiedName=" + i for i in ids)}"' if ids else ""
    return ""


def failed_only(fcfg, folder: Path, out: str):
    """A copy of fcfg whose test command runs only the tests that failed in out, or None when that can't be told
    (a runner only_these doesn't know, tests in a box, no test named, a file that failed to load, or too many to
    list). Rerunning only those tests answers "do they fail again?" in seconds instead of a whole suite's run."""
    cmd = bite.tests_cmd(fcfg)
    if fcfg.contain or bite.load_failure(out):
        return None
    fast = only_these(cmd, out, Path(folder))
    if not fast:
        return None
    sub = at(fcfg, folder)
    sub.test_cmd = one_process(fast)
    sub.box_test_cmd = ""
    return sub


XDIST = re.compile(r"\s(?:-n|--numprocesses)(?:=|\s+)?(?!-)\S+|\s--dist(?:=|\s+)\S+")


# pytest itself runs the tests: pytest, py.test or python -m pytest (any folder, .exe), not just a word in the line.
PYTEST_RUNNER = re.compile(r"(?:^|[\s/\\])(?:py\.test|pytest)(?:\.exe)?(?=\s|$)")


def one_process(cmd: str) -> str:
    """A pytest command for a few tests, without pytest-xdist's -n (and the --dist that goes with it): starting
    its workers took longer than the few tests themselves. They run the same in one process."""
    head, sep, rest = cmd.partition(" -- ")  # what follows -- belongs to another tool (npm test -- -n 3)
    runner = PYTEST_RUNNER.search(head)
    if not runner:
        return cmd
    # only pytest's own options, after the pytest word: uv run -n (no cache) and xvfb-run -n 99 come before it
    before, after = head[:runner.end()], head[runner.end():]
    return before + XDIST.sub("", after) + sep + rest


PYTEST_FILE = re.compile(r"(?:test_[^/]*|[^/]*_test)\.py$")


# Skipped tests, by name: node --test ("﹣ name (0.6ms) # SKIP"), TAP ("ok 3 - name # SKIP"), go test -v
# ("--- SKIP: TestX"), cargo test ("test name ... ignored"), pytest -rs ("SKIPPED [1] t.py::test_x" / "t.py::test_x SKIPPED").
SKIPPED_TEST = re.compile(
    r"^\s*ok \d+ - (.+?)(?: \([\d.]+m?s\))? # SKIP\b|"
    r"^\s*\S+ (.+?) \([\d.]+m?s\) # SKIP\b|"
    r"--- SKIP: (\S+)|"
    r"^test (?:\S+::)?(\S+) \.\.\. ignored|"
    r"::(\w+)(?:\[[^\]]*\])? SKIPPED",
    re.M,
)


def own_test_skipped(root: Path, c: dict, out: str) -> str:
    """The name of a test this commit added that was skipped in this run, or "". A test the commit wrote for its
    fix may only run on another system (marked: { skip: process.platform === 'win32' }): skipped, it can't notice
    the change, so "its tests didn't notice" would be wrong here."""
    names = list(dict.fromkeys(next(g for g in m.groups() if g).strip() for m in SKIPPED_TEST.finditer(out)))
    if not names:
        return ""
    diff = repo.git(root, "show", "--format=", "--no-color", c["sha"], "--", *c["test_code"]) or ""
    added = "\n".join(ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    own = next((n for n in names if len(n) > 3 and n in added), "")
    return own or next((n for n in names if len(n) > 3 and added_inside(root, c, n)), "")


def added_inside(root: Path, c: dict, name: str) -> bool:
    """Whether this commit added lines inside the skipped test called name, in one of its test files: a subtest
    inside a skipped parent never runs, and tap names only the parent (dotenv 7c675904 added a subtest inside
    t.test('POSIX signal forwarding', { skip: process.platform === 'win32' }))."""
    sibling = re.compile(r"^\s*(?:\w+\.)*(?:test|it|describe|suite)\s*\(")
    for f in c["test_code"]:
        lines = (repo.git(root, "show", f"{c['sha']}:{f}") or "").splitlines()
        diff = repo.git(root, "show", "--format=", "--no-color", "-U0", c["sha"], "--", f) or ""
        new = {int(m.group(1)) + k for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff, re.M)
               for k in range(int(m.group(2) or 1))}
        for i, ln in enumerate(lines):
            if not sibling.match(ln) or not re.search(rf"""['"`]{re.escape(name)}['"`]""", ln):
                continue
            depth = len(ln) - len(ln.lstrip())
            end = next((j for j in range(i + 1, len(lines)) if sibling.match(lines[j])
                        and len(lines[j]) - len(lines[j].lstrip()) <= depth), len(lines))
            if any(i + 1 < n <= end for n in new):  # git counts lines from 1
                return True
    return False


def pytest_roots(cmd: str, folder: Path):
    """The folders a pytest command collects from: the ones it names, else its settings' testpaths. [] means
    everywhere; None means a pattern or a variable, which can't be matched against a file."""
    roots = [t.strip("\"'").rstrip("/") for t in cmd.split()[1:] if not t.startswith("-")
             and (folder / t.strip("\"'")).is_dir() and t.strip("\"'") not in (".", "./")]
    if not roots:  # no folder named: pytest runs its settings' testpaths, or everything
        for n in ("pytest.ini", "pyproject.toml", "tox.ini", "setup.cfg"):
            text = (folder / n).read_text(encoding="utf-8", errors="replace") if (folder / n).is_file() else ""
            m = re.search(r"(?m)^\s*testpaths\s*=\s*(\[[^\]]*\]|.*)$", text)
            if m:
                roots = [r.strip("/") for r in re.split(r"[\s,]+", re.sub(r"[\[\]\"']", " ", m.group(1))) if r]
                if not roots or any(ch in "".join(roots) for ch in "*?{$"):
                    return None
                break
    return roots


JS_TEST_FILE = re.compile(r"[\w.-]+\.(?:test|spec)\.[cm]?[jt]sx?\b")
JS_SUMMARY = re.compile(r"(?m)^\s*(?:Test Files\s+\d|Test Suites:)")  # vitest's and jest's closing lines


def own_tests_not_run(root: Path, c: dict, fcfg, folder: Path, out: str) -> str:
    """The commit's own test file, when the project's test command never runs any of them, else ''. Such tests
    can't notice anything, so "its tests didn't notice" would blame the wrong thing: weyenk/lhr's root vitest
    config excludes apps/lhr-office/**, and four commits there added tests only under it. pytest: the file is
    outside every folder the command collects from (testpaths). vitest and jest: their output names the test
    files they ran, and none of this commit's is among them."""
    files = [t.replace("\\", "/") for t in c.get("test_code") or [] if (Path(folder) / t).is_file()]
    if not files:
        return ""
    cmd = bite.tests_cmd(fcfg)
    if PYTEST_RUNNER.search(cmd):
        roots = pytest_roots(cmd, Path(folder))
        if not roots:
            return ""
        out_of_reach = [f for f in files if not any(f == r or f.startswith(r + "/") for r in roots)]
        return out_of_reach[0] if len(out_of_reach) == len(files) else ""
    out = re.sub(r"\x1b\[[0-9;]*m", "", out)  # vitest colors its output even into a pipe
    if not JS_SUMMARY.search(out):
        return ""
    ran = set(JS_TEST_FILE.findall(out))
    mine = [f for f in files if JS_TEST_FILE.fullmatch(f.rsplit("/", 1)[-1])]
    if not ran or not mine or len(mine) < len(files):
        return ""  # the output lists no test file (another reporter), or the commit's tests aren't named like one
    return "" if any(f.rsplit("/", 1)[-1] in ran for f in mine) else mine[0]


def own_tests(fcfg, folder: Path, c: dict):
    """A copy of fcfg whose test command runs only the pytest files this commit added or changed, or None when
    that isn't safe to tell: not pytest, tests in a box, no such file, or a file the project's own command might
    not run (it names folders, or the settings set testpaths, and the file isn't in them)."""
    cmd = bite.tests_cmd(fcfg)
    if "pytest" not in cmd or fcfg.contain:
        return None
    files = [t for t in c.get("test_code") or [] if PYTEST_FILE.search(t) and (Path(folder) / t).is_file()]
    if not files or len(files) > 20:
        return None
    roots = pytest_roots(cmd, Path(folder))
    if roots is None:
        return None
    if roots and not all(any(f == r or f.startswith(r + "/") for r in roots) for f in files):
        return None
    sub = at(fcfg, folder)
    sub.test_cmd = one_process(pytest_one_file(cmd, " ".join(f'"{f}"' for f in files), Path(folder)))
    sub.box_test_cmd = ""
    return sub


def own_tests_notice(root: Path, c: dict, folder: Path, fcfg) -> tuple:
    """With the change taken out, run only the tests this commit added or changed. When some fail, fail again,
    and pass with the change back in (failed_again), the change is noticed: returns (that run, the command that
    runs just the tests that noticed), and the whole suite needn't run again with the change out. Otherwise
    (None, None): the whole suite answers, as before. The folder is left with the change out."""
    own = own_tests(fcfg, folder, c)
    if own is None:
        return None, None
    doing(c, "running the tests this commit added or changed, with the change taken out...")
    first = run_tests(own, folder, confirm=False)
    if first["ok"] or first.get("hung") or bite.load_failure(first["out"]):
        return None, None
    doing(c, "good sign, a test noticed the change was gone: running them once more to make sure it wasn't luck...")
    fast = failed_again(root, c, folder, fcfg, first["out"], alone=bool(first.get("shared")))
    return ({**first, "shared": False}, fast) if fast else (None, None)


def failed_again(root: Path, c: dict, folder: Path, fcfg, out: str, alone: bool = False):
    """The luck check, fast: with the change still out, run only the pytest tests that failed in out. If they fail
    again, run them once more with the change back in, where they must pass: a test that fails when run on its
    own (it needs another test to set something up first) would otherwise look like it noticed the change.
    Returns the test command that runs just those tests when both hold (the piece check uses it too), or None
    when the whole suite has to answer. The folder is left with the change out, as it was."""
    sub = failed_only(fcfg, folder, out)
    if sub is None:
        return None
    if run_tests(sub, folder, alone=alone)["ok"]:
        return None  # they passed this time: only the whole suite can tell luck from tests that clash
    for rel in c["code"]:  # the change back in
        b = repo.git(root, "cat-file", "blob", f"{c['sha']}:{rel}", raw=True)
        if b is not None:
            bite.safe_write(folder, folder / rel, b)
    base = run_tests(sub, folder, alone=alone)
    take_out(root, c, folder)
    return sub if base["ok"] and not ran_nothing(bite.tests_cmd(sub), base["out"]) else None


def pytest_one_file(cmd: str, rel: str, project: Path) -> str:
    """The project's pytest command with its folders and files dropped and this one file added. Each option keeps
    its value where it was (-n auto, -p no:cacheprovider, -k "slow", --maxfail 2): before, values were dropped or
    moved, so `-n auto` became `-n` and every test Bite or its worker wrote failed to start."""
    toks = cmd.split()
    i = next(i for i, t in enumerate(toks) if "pytest" in t)
    keep = toks[:i + 1]
    for t in toks[i + 1:]:
        path = t.strip("\"'")
        if keep[-1] in PATH_VALUE:  # --deselect tests/x.py::t: the option's own value, not a file to test. Dropped,
            keep.append(t)          # --deselect took the file Bite added instead, and the commit's own tests never ran
            continue
        if not t.startswith("-") and (path in (".", "./") or (project / path).exists() or path.endswith(".py")
                                      or "::" in path):
            continue  # a folder or file to test: only this file runs
        keep.append(t)
    return " ".join(keep + [rel])


# pytest options whose value (the next word) is a path or test id, not a file to test.
PATH_VALUE = {"--deselect", "--ignore", "--ignore-glob", "--rootdir", "-c", "--config-file", "--confcutdir",
              "--basetemp", "--junitxml", "--junit-xml", "--cov", "--cov-config", "--log-file", "--import-mode",
              "--override-ini", "-o", "-p", "-k", "-m"}


def claim_command(cfg, rel: str) -> str:
    """Bite runs the claim test with the project's own test command (never the worker's command line)."""
    if cfg.claim_cmd:
        return cfg.claim_cmd.replace("{file}", rel)
    cmd = bite.tests_cmd(cfg)
    if re.search(r"\bdotnet(\.exe)?\s+test\b", cmd):  # dotnet test takes no file: pick the claim's class by name
        cmd = re.sub(r'\s--filter(\s+|=)("[^"]*"|\S+)', "", cmd)
        return f"{cmd} {DOTNET_FILTER}"
    if MAVEN.search(cmd) or GRADLE.search(cmd):  # they take a class name, not a file: pick the claim's class by name
        return jvm_claim_command(cmd, rel, Path(cfg.project))
    if re.search(r"\bgo\s+test\b", cmd):  # go test takes packages, not a file next to ./...: run the file's package
        toks = [t for t in cmd.split() if not (t in (".", "./...") or t.startswith("./") or t.endswith("/..."))]
        return " ".join(toks) + " ./" + (posixpath.dirname(rel) or ".")
    if "pytest" in cmd:  # keep the runner and its options, drop the folders it was given: only this file runs
        return pytest_one_file(cmd, rel, Path(cfg.project))
    return f"{cmd} {rel}"


def jvm_claim_command(cmd: str, rel: str, folder: Path) -> str:
    """Maven and Gradle run one test class by name, inside the module or project the file belongs to: in a build of
    many modules, a filter that matches nothing elsewhere would stop the run."""
    if MAVEN.search(cmd):
        cmd = re.sub(r'\s-Dtest=("[^"]*"|\S+)', "", cmd)
        mod = build_folder(folder, rel, ("pom.xml",))
        cmd = re.sub(r"\s(?:-pl|--projects)(?:\s+|=)\S+", "", cmd)
        where = f" -pl {mod} -am" if mod else ""
        # -am also builds the modules it needs, which don't have the claim's class: they mustn't stop the run.
        return f"{cmd}{where} -Dtest=BiteClaim* -Dsurefire.failIfNoSpecifiedTests=false -DfailIfNoTests=false"
    cmd = re.sub(r'\s--tests(?:\s+|=)("[^"]*"|\S+)', "", cmd)
    names = ("build.gradle", "build.gradle.kts")
    mod = build_folder(folder, rel, names)
    if mod:  # run that project's own test task: ":lib:test", not every project's "test"
        task = ":" + mod.replace("/", ":") + ":test"
        cmd = re.sub(r"(?<=\s)(?::?[\w:-]*:)?test(?=\s|$)", task, cmd, count=1)
    return f'{cmd} --tests "*BiteClaim*"'


def claim_ran_nothing(ok_codes, cmd: str, outs) -> bool:
    """A claim test run that tested nothing: it passed without running a test, or the runner said it found none
    (unittest skips a bare `def test_...`, and Python 3.12 exits 5 on that). Such a run neither holds nor fails."""
    return any((rc in ok_codes or zero_ran(out)) and ran_nothing(cmd, out) for rc, out in outs)


def today_verdict(ok_codes, cmd: str, rc, out: str) -> str:
    """The claim test, rerun on today's code. A run that found no test to run tells nothing about today either."""
    if claim_ran_nothing(ok_codes, cmd, [(rc, out)]):
        return "can't tell (no test ran on today's code)"
    if rc in ok_codes:
        return "fixed since"
    return "can't tell (test doesn't load on today's code)" if rc is None or bite.load_failure(out) else "STILL BROKEN"


def run_claim(cfg, folder: Path, test_rel: str, test_src: bytes, cmd: str) -> tuple:
    """(exit code, output) of the claim test placed into this copy, run by Bite itself."""
    t = folder / test_rel
    t.parent.mkdir(parents=True, exist_ok=True)
    bite.safe_write(folder, t, test_src)
    return bite.locked_run(at(cfg, folder), cmd, folder)


def written_test(folder: Path, w: dict):
    """The one test file the worker says it wrote, if it is inside the copy and named like Bite's tests; else None."""
    rel = (w.get("test_file") or "").strip().replace("\\", "/")
    tf = bite.inside(folder, str(folder / rel)) if rel else None
    if not tf or not tf.is_file() or "biteclaim" not in re.sub(r"[_\-\s]", "", tf.name.lower()):
        return None
    return tf


def try_claim(root: Path, c: dict, cfg, budget: float) -> dict:
    res = {"sha": c["sha"], "subject": c["subject"], "status": "holds"}
    diff = repo.git(root, "diff", "-M", f"{c['sha']}^", c["sha"], "--", *code_paths(c)) or ""
    folder = export(root, c["sha"], cfg)
    try:
        w = worker(cfg, folder, c, diff[:12000], budget)
        res["worker"] = w
        tf = written_test(folder, w)
        if not tf:
            res["status"] = "no test written"
            return res
        rel = tf.relative_to(folder.resolve()).as_posix()
        cmd = claim_command(cfg, rel)
        src = tf.read_bytes()
        res.update(test_file=rel, run=cmd, test=src.decode("utf-8", "replace"))
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)

    # Bite runs it itself, on clean copies: twice at the commit, then on today's code.
    outs = []
    for _ in range(2):
        f = export(root, c["sha"], cfg)
        try:
            outs.append(run_claim(cfg, f, rel, src, cmd))
        finally:
            shutil.rmtree(f.parent, ignore_errors=True)
    if claim_ran_nothing(cfg.ok_codes, cmd, outs):
        res["status"] = "test didn't load or timed out"
        return res
    if any(rc in cfg.ok_codes for rc, _ in outs):
        res["status"] = "holds" if all(rc in cfg.ok_codes for rc, _ in outs) else "flaky"
        return res
    if any(rc is None for rc, _ in outs) or bite.load_failure(outs[0][1]):
        res["status"] = "test didn't load or timed out"
        return res
    fail = repo.failure_excerpt(outs[0][1], 25)
    res["fail"] = fail
    v = judge(cfg, c, diff, res["test"], fail)
    res["judge"] = v
    if (v.get("verdict") or "").upper() != "REAL":
        res["status"] = "second check disagreed"
        return res
    head = repo.git(root, "rev-parse", "HEAD")
    f = export(root, head, cfg)
    try:
        rc, out = run_claim(cfg, f, rel, src, cmd)
    finally:
        shutil.rmtree(f.parent, ignore_errors=True)
    res["today"] = today_verdict(cfg.ok_codes, cmd, rc, out)
    res["status"] = "FALSE DONE"
    res["matters"] = int(v.get("matters") or 0)
    res["bug"] = v.get("bug") or w.get("why", "")
    return res


# ---- --write-tests: the missing test, for a change no test noticed -------------------

GUARD_SYSTEM = """You write the test a project is missing. You are on a copy of the project exactly as it was at
one commit. The commit changed some code, and when that change is taken back out, every test still passes: no
test notices what the change does. Write ONE small test that does.

Rules:
- The test must pass on this copy, with the change in. With the change taken out (the code files put back as they
  were before the commit), it must fail. Bite checks both itself.
- Test what the change does for a user of the code, through the code's normal way in, not its private details.
  Test only what this change does. Don't test other features or ask for more.
- Small and readable, under 30 lines, in the project's own test framework and style, so the owner can paste it in
  as it is. One short comment at the top saying what it guards.
- Put it in ONE new file whose name contains bite_claim and that the project's test runner picks up (for pytest:
  test_bite_claim.py), next to the project's other tests. Don't edit any other file. For .NET (dotnet test):
  BiteClaimTests.cs with a test class named BiteClaimTests, inside the folder of an existing test project. For
  Java or Kotlin (Maven, Gradle): BiteClaimTest.java or BiteClaimTest.kt with a class named BiteClaimTest, in the
  test folder (src/test/java or src/test/kotlin) of the module whose code it tests, in that code's package.
- Run it: `pytest <your file>` runs only your test if pytest is the runner; for .NET,
  `dotnet test <the test project> --filter "FullyQualifiedName~BiteClaim"`; for Maven, `mvn test -Dtest=BiteClaim*`;
  for Gradle, `gradle test --tests "*BiteClaim*"` (or the project's ./mvnw, ./gradlew); `bite-test` runs the whole suite.
  Make sure it passes here.
- Finish with one line of JSON and nothing after it:
  {"test_file": "<path relative to the project>", "guards": "<the words that finish 'It checks that ...'>"}"""


GUARD_JUDGE_PROMPT = """A commit made this change to the code:
---
{msg}
---
Its diff (code files):
---
{diff}
---
No test noticed when the change was taken out. A checker wrote this test of it:
---
{test}
---
It passes with the change in. With the change taken out, it fails like this:
---
{fail}
---
Answer strictly. Is this a fair test of what the change does (it tests only this change, through the code's
normal way in, and asks for nothing the change and its message don't evidently mean), and does it fail because
the change's behavior is gone (not because of a wrong API, a typo, or a detail nobody relies on)?
Reply with one line of JSON only: {{"verdict": "FAIR" or "NOT", "why": "<one sentence>"}}"""


def guard_judge(cfg, c: dict, diff: str, test: str, fail: str) -> dict:
    """The second check on a test --write-tests wrote, the same bar as a claim test's: a fresh model with no tools."""
    from claude_agent_sdk import ClaudeAgentOptions

    async def nothing(*a):
        from claude_agent_sdk import PermissionResultDeny
        return PermissionResultDeny(message="No tools: answer from what you were given.")
    opts = ClaudeAgentOptions(model=cfg.judge_model, max_turns=2, max_budget_usd=cfg.judge_budget, allowed_tools=[],
                              can_use_tool=nothing, permission_mode="default", setting_sources=[],
                              env={"ANTHROPIC_API_KEY": bite.load_key()},
                              system_prompt="You check another checker's work. Default to NOT when unsure.")
    msg = f"{c['subject']}\n\n{c['body']}"[:3000]
    import asyncio  # here, not at the top: only the paid step needs it, and it's 2/3 of Bite's start-up
    text, _ = asyncio.run(_agent(opts, GUARD_JUDGE_PROMPT.format(msg=msg, diff=diff[:8000], test=test[:4000], fail=fail[:3000])))
    return last_json(text)


def guard_worker(cfg, folder: Path, c: dict, diff: str, budget: float) -> dict:
    from claude_agent_sdk import ClaudeAgentOptions
    opts = ClaudeAgentOptions(cwd=str(folder), model=cfg.model, system_prompt=GUARD_SYSTEM, max_turns=cfg.max_turns,
                              max_budget_usd=budget, allowed_tools=[], disallowed_tools=["WebFetch", "WebSearch", "Task"],
                              can_use_tool=bite.make_permission(at(cfg, folder), log=lambda *a: None), permission_mode="default",
                              setting_sources=[], env={"ANTHROPIC_API_KEY": bite.load_key(), **sealed_env(folder)})
    prompt = f"Commit message:\n{c['subject']}\n\n{c['body']}\n\nThe code change in it:\n{diff}"
    if c.get("part"):
        prompt += f"\n\nThe project's tests already notice the rest of this change. The part no test notices: {c['part']}. Test that part."
    import asyncio  # here, not at the top: only the paid step needs it, and it's 2/3 of Bite's start-up
    text, _ = asyncio.run(_agent(opts, prompt))
    return last_json(text)


def step(text: str) -> None:
    """One line of --write-tests progress, so a slow step never looks stuck."""
    print(f"    {text}", flush=True)


class heartbeat:
    """While a slow step runs, a line every minute with how long it's taken and what it has cost so far."""
    def __init__(self, every: float = 60):
        self.every, self.stop = every, threading.Event()

    def __enter__(self):
        t0 = time.time()

        def beat():
            while not self.stop.wait(self.every):
                step(f"... still working ({round((time.time() - t0) / 60)} min, ${SPENT[0]:.2f} so far)")
        self.thread = threading.Thread(target=beat, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        # Wait for a line already on its way: printed after the step ended, it reads as if the step still runs
        # (and on a slow Windows CI machine it landed in the next step's output).
        self.thread.join(timeout=5)


def try_guard(root: Path, c: dict, cfg, budget: float) -> dict:
    """A worker writes the missing test; Bite keeps it only if it passes twice with the change in, fails with the
    change taken out (a real failure, not a test that can't load), and a second fresh check calls it fair."""
    res = {"sha": c["sha"], "status": "no test written"}
    diff = repo.git(root, "diff", "-M", f"{c['sha']}^", c["sha"], "--", *code_paths(c)) or ""
    folder = export(root, c["sha"], cfg)
    try:
        step("Claude is reading the change and writing a test ...")
        w = guard_worker(cfg, folder, c, diff[:12000], budget)
        tf = written_test(folder, w)
        if not tf:
            return res
        rel = tf.relative_to(folder.resolve()).as_posix()
        src = tf.read_bytes()
    finally:
        shutil.rmtree(folder.parent, ignore_errors=True)
    cmd = claim_command(cfg, rel)
    res.update(test_file=rel, run=cmd, test=src.decode("utf-8", "replace"), guards=w.get("guards", ""))
    step(f"It wrote {rel}. Running it twice with the change in (it must pass) ...")
    for _ in range(2):
        f = export(root, c["sha"], cfg)
        try:
            rc, out = run_claim(cfg, f, rel, src, cmd)
        finally:
            shutil.rmtree(f.parent, ignore_errors=True)
        if rc not in cfg.ok_codes or ran_nothing(cmd, out):
            res["status"] = "its test failed with the change in"
            return res
    step("Running it with the change taken out (this time it should fail: that shows it catches the bug) ...")
    f = export(root, c["sha"], cfg)
    try:
        take_out(root, c, f)
        rc, out = run_claim(cfg, f, rel, src, cmd)
    finally:
        shutil.rmtree(f.parent, ignore_errors=True)
    if rc in cfg.ok_codes:
        res["status"] = "its test passed without the change too"
    elif rc is None or bite.load_failure(out):
        res["status"] = "its test couldn't load without the change"
    else:
        fail = repo.failure_excerpt(out, 15)
        step("Good: it failed without the change, so it catches the bug. A second, fresh check is reading it to see if it's fair ...")
        v = guard_judge(cfg, c, diff, res["test"], fail)
        res["judge"] = v
        if (v.get("verdict") or "").upper() == "FAIR":
            res.update(status="WRITTEN", fail=fail)
        else:
            res["status"] = "a second check didn't call its test fair" + (f" ({v['why'].rstrip('.')})" if v.get("why") else "")
    return res


# ---- report ----------------------------------------------------------------------

def proof_dir(root: Path) -> Path:
    """bite_proof/ in the repo, kept out of git: it's Bite's output, not the project's."""
    d = root / "bite_proof"
    d.mkdir(exist_ok=True)
    ign = d / ".gitignore"
    if not ign.exists():
        ign.write_text("# Bite's output: not part of the project. Delete this file to commit the proof.\n*\n", encoding="utf-8")
    return d


def save_log(root: Path, tried: list, cs: list) -> None:
    """Written after every check, so a run stopped partway keeps what it found."""
    (proof_dir(root) / "recent_log.json").write_text(json.dumps({"tried": tried, "free": [
        {k: c.get(k) for k in ("sha", "subject", "undo", "score")} for c in cs]}, indent=1), encoding="utf-8")


SETUP_LINK = "https://github.com/connabyss/bite/blob/main/AGENTS.md#setup-once-your-person-says-yes-they-only-paste-a-key-and-only-for-the-paid-step"


# A small easter egg: when a commit sounds very sure, or not sure at all, the result says so in one extra line. It only
# fires on the words really in the commit's subject, and only says what the free check really found.
SURE = ("for real this time", "for real", "actually fixed", "actually fixes", "really fixed", "finally fixed",
        "definitely fixed", "100% fixed")
UNSURE = ("hopefully", "should fix", "should be fixed", "fingers crossed", "might fix", "maybe fix", "i think")
NONE_NOTICED = ("⚠️ NO TEST NOTICED", "⚠️ ITS TESTS DIDN'T NOTICE")


def sounds(subject: str, kind: str, label: str) -> str:
    """The egg's line for one result, or "" when the commit's words or its result don't call for one."""
    if kind != "held" and label not in NONE_NOTICED:
        return ""
    low = " " + re.sub(r"[^a-z0-9%]+", " ", (subject or "").lower()) + " "
    for words in SURE:
        if f" {words} " in low:
            if kind == "held":
                return f"It said “{words}”. " + ("This time, a test agrees." if "this time" in words else "And a test agrees.")
            return f"It said “{words}”. No test agrees."
    for words in UNSURE:
        if f" {words} " in low:
            w = words[0].upper() + words[1:]
            return f"“{w},” it said. " + ("A test backs it up." if kind == "held" else "No test backs it up.")
    return ""


def say(c: dict, newest: str = "") -> tuple[str, str, str]:
    """say_plain(), plus the easter egg's line when the commit's own words call for one (see sounds())."""
    kind, label, text = say_plain(c, newest)
    egg = sounds(c.get("subject", ""), kind, label)
    if egg:
        text = text.replace(" **Next:**", f" {egg} **Next:**", 1) if " **Next:**" in text else f"{text} {egg}"
    return kind, label, text


def say_plain(c: dict, newest: str = "") -> tuple[str, str, str]:
    """One free-check result in plain words, the same in the terminal, the report, the job page and the pull request
    comment: (kind, short label, one or two sentences). Each answers one question: if this change disappeared, would
    any test notice? kind is held, gap, odd, back (a later commit undid it), fail, none or skip. newest is the pull request's newest commit: tests
    failing on an older commit are skipped, since they often get fixed later."""
    u, caught = c.get("undo", ""), c.get("caught", "")
    one = caught and " more" not in caught
    if u == "reverts a commit in this run":
        by = c.get("reverts", "")
        return ("skip", "➖ reverts a commit here",
                f"➖ This commit reverts `{by[:8]}`, which this run checks too, so the pull request keeps neither and "
                "Bite didn't check the revert itself.")
    if u in ("undone since", "reverted since", "replaced since"):
        import html
        by = c.get("undone_by") or {}
        who = (f"commit `{by['sha'][:8]}` (“{html.escape(by['subject'], quote=False).replace('`', chr(39))}”)"
               if by else "a later commit")
        if u == "replaced since":
            return ("skip", "➖ replaced by a later fix", f"➖ {who[0].upper() + who[1:]} put the old code back, took "
                    "out this fix's tests and fixed it another way with tests of its own, so Bite didn't check it.")
        if u == "reverted since":
            return "skip", "➖ reverted on purpose", f"➖ {who[0].upper() + who[1:]} reverted it on purpose, so Bite didn't check it."
        return ("back", "🔁 UNDONE BY A LATER COMMIT", f"🔁 {'This fix slipped out the back door: ' if ROAST[0] else ''}"
                f"{who[0].upper() + who[1:] if not ROAST[0] else who} put the old code back, so this fix is gone from "
                "today's code. **Next:** if that wasn't on purpose, put the fix back with a test that fails without it.")
    if u.startswith("closed since"):
        return "held", "✅ a later test notices", f"✅ A test added in a later commit notices it now{f' ({caught})' if caught else ''}."
    if u == "guarded (tests hang without it)":
        return ("held", "✅ tests hang without it", "✅ Without this change your tests hang"
                f"{f' ({h})' if (h := c.get('hang')) else ''}, so they'd notice if it went.")
    if u == "guarded (tests use the new code)":
        return "held", "✅ tests crash without it", "✅ Without this change your tests crash, so they'd notice if it went."
    if u.startswith("guarded"):
        return ("held", f"✅ noticed by {caught.replace('`', '') or 'your tests'}",
                f"✅ {(('The test ' if one else 'The tests ') + caught) if caught else 'Your tests'} noticed it was gone. "
                f"If this change breaks later, "
                f"{'that test' if one else 'they'} will warn you.")
    if u == "guard gone since":
        files = ", ".join(f"`{t}`" for t in c.get("gone", [])[:3])
        was_were = "was" if len(c.get("gone", [])) == 1 else "were"
        caught_str = f" ({caught})" if caught else ""
        if ROAST[0]:
            body = f"The test that watched this fix, {files or 'its test file'}, {was_were} deleted later, so nothing catches it now. "
        else:
            body = f"A test noticed it when it was made{caught_str}, but {files or 'test files'} {was_were} deleted later, and with it taken out of today's code every test still passes. "
        return ("gap", "⚠️ ITS TEST IS GONE", f"⚠️ {body}**Next:** put back a test that fails without it.")
    if u == "unguarded: part":
        caught_str = f" ({caught})" if caught else ""
        part_str = c.get("part") or "all of it"
        if ROAST[0]:
            body = f"Your tests noticed part of this change{caught_str}, but gave {part_str} a free pass: if it breaks, nothing warns you. "
        else:
            body = f"Your tests noticed part of this change{caught_str}, but not {part_str}: with only that part taken out, every test still passes. If it breaks later, nothing warns you. "
        return ("gap", "⚠️ PART NOT NOTICED", f"⚠️ {body}**Next:** add a test that fails without it.")
    flaky = (f"({c['flaky'].replace('`', '')} failed once without it, then passed: it fails now and then, so it can't "
             "be counted on.) ") if c.get("flaky") else ""
    if u.startswith("unguarded"):
        return ("gap", "⚠️ NO TEST NOTICED", "⚠️ " + flaky + ("If this fix wandered off, nothing would notice. A test would. " if ROAST[0] else
                "No test noticed it was gone. If it breaks later, nothing warns you. ")
                + "**Next:** add a test that fails without it.")
    if u == "TEST GUARDS NOTHING":
        mine = ", ".join(f"`{t}`" for t in c.get("test_code", []))
        return ("odd", "⚠️ ITS TESTS DIDN'T NOTICE", f"⚠️ {flaky}{'These' if ROAST[0] else 'This commit added'} tests"
                f"{f' ({mine})' if mine else ''}" + (" are looking the other way. " if ROAST[0] else
                ", but they didn't notice it was gone either, so they check something else. ")
                + "**Next:** make one fail without the change.")
    if u == "tests fail at this commit":
        if c.get("head") and c.get("head_ok"):
            return ("skip", "➖ tests failed here, fixed later", "➖ Your tests failed at this commit and pass on the "
                    f"newest one (`{c['head'][:8]}`), so Bite skipped it.")
        if newest and c["sha"] != newest and not c.get("head"):
            return ("skip", "➖ tests failed here, skipped", "➖ Your tests failed at this commit, so Bite skipped it "
                    "(a later commit may have fixed them).")
        if ROAST[0]:
            lead = "Your tests were already broken before Bite touched anything, so Bite can't test this fix. "
        else:
            lead = "Your tests fail at this commit before Bite takes anything out, so Bite can't ask its question. "
        return ("fail", "❌ tests already fail", f"❌ {lead}**Next:** fix them first. If they pass on your own computer, "
                f"[tell Bite how to run them]({SETUP_LINK}).")
    if u == "no tests ran at this commit":
        lead = "Bite went looking for tests to run and came back empty-handed. " if ROAST[0] else "Bite couldn't find any tests to run. "
        return ("none", "⚠️ no tests found", f"⚠️ {lead}**Next:** add one, or [point Bite at your tests]({SETUP_LINK}).")
    if u.startswith("not flagged: "):
        return "skip", "➖ skipped: " + u[len("not flagged: "):], "➖ Skipped: " + u[len("not flagged: "):] + "."
    return "skip", "➖ couldn't check: " + u, "➖ Couldn't check: " + u + "."


def bite_proof(kinds: list, tried: list = ()) -> bool:
    """Every change Bite checked had a test that noticed it (skipped ones aside), and no claim tested was false."""
    return "held" in kinds and set(kinds) <= {"held", "skip"} and not any(r.get("status") == "FALSE DONE" for r in tried)


def score(kinds: list) -> tuple[int, int]:
    """The Bite score: of the changes Bite could ask its question about, how many a test noticed. Skipped ones,
    failing tests and "no tests found" don't count either way. (noticed, out of); out of is 0 when none counted."""
    counted = [k for k in kinds if k in ("held", "gap", "odd", "back")]
    return counted.count("held"), len(counted)


def score_color(n: int, total: int) -> str:
    """shields.io color for a score: green when every change was noticed, then yellow-green, yellow, orange, red."""
    r = n / total if total else 0
    return "brightgreen" if n == total else "yellowgreen" if r >= .75 else "yellow" if r >= .5 else "orange" if r >= .25 else "red"


def score_badge(n: int, total: int) -> str:
    """A README badge with the score, like the Bite-proof one: "Bite score | 7/9 noticed"."""
    from urllib.parse import quote
    msg = quote(f"{n}/{total} noticed", safe="").replace("-", "--")
    return (f"[![Bite score: {n} of {total} changes noticed by a test](https://img.shields.io/badge/Bite%20score-{msg}-"
            f"{score_color(n, total)})](https://github.com/connabyss/bite)")


def write_badge(root: Path, sc: dict | None) -> Path | None:
    """bite_proof/badge.json, in shields.io's endpoint format, so a badge can follow the newest run (README:
    Bite score badge). sc is results()'s "score"; with none (nothing counted), an old badge.json is removed."""
    p = proof_dir(root) / "badge.json"
    if not sc:
        p.unlink(missing_ok=True)
        return None
    n, total = sc["noticed"], sc["out_of"]
    p.write_text(json.dumps({"schemaVersion": 1, "label": "Bite score", "message": f"{n}/{total} noticed",
                             "color": score_color(n, total)}) + "\n", encoding="utf-8")
    return p


def most_wanted(cs: list, newest: str = "") -> tuple[dict, str] | None:
    """The one test to write first, and why: a fix a later commit undid, then a claim about data, money, logins,
    security, crashes or leaks, then any fix claim, then the smallest change (the easiest test). None when every
    change Bite checked was noticed."""
    bad = [c for c in cs if c.get("undo") and say(c, newest)[0] in ("gap", "odd", "back")]
    if not bad:
        return None
    pick = min(bad, key=lambda c: (say(c, newest)[0] != "back", not c.get("serious"), not c.get("claims"),
                                   c.get("lines") or 10 ** 6))
    if say(pick, newest)[0] == "back":
        why = "a later commit put the old code back, so this fix is gone from today's code"
    elif pick.get("serious"):
        m = MATTERS.search(pick["subject"] + " " + re.sub(r"(?im)^[\w-]+-by:.*$", "", pick.get("body", ""))[:400])
        why = f"it says it fixes something about {m.group(0).lower() if m else 'what matters most'}, and no test checks that"
    elif pick.get("claims"):
        why = "it says it fixes something, and no test checks that"
    else:
        why = "it's the smallest change no test noticed, so its test is the quickest to write"
    return pick, why


def remember_score(root: Path, n: int, total: int, head: str) -> dict:
    """Saves this run's score in bite_proof/scores.json and returns how it compares: {"before": (n, total) of the
    last run at an older commit, or None; "streak": Bite-proof runs in a row, this one included}. A rerun at the
    same commit replaces that commit's entry, so running twice doesn't grow the streak."""
    from datetime import date
    p = proof_dir(root) / "scores.json"
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
        old = [x for x in old if isinstance(x, dict) and {"noticed", "out_of", "head"} <= x.keys()]
    except (OSError, ValueError, TypeError):
        old = []
    old = [x for x in old if x["head"] != head]
    new = old[-49:] + [{"date": date.today().isoformat(), "head": head, "noticed": n, "out_of": total}]
    p.write_text(json.dumps(new, indent=1) + "\n", encoding="utf-8")
    streak = 0
    for x in reversed(new):
        if not x["out_of"] or x["noticed"] != x["out_of"]:
            break
        streak += 1
    return {"before": (old[-1]["noticed"], old[-1]["out_of"]) if old else None, "streak": streak}


def trend_words(n: int, total: int, trend: dict | None) -> str:
    """"up from 1/4 last run", "same as last run", "Bite-proof 3 runs in a row", or "" the first time."""
    if not trend:
        return ""
    if trend["streak"] > 1:
        return f"Bite-proof {trend['streak']} runs in a row"
    b = trend["before"]
    if not b:
        return ""
    if b[1] and total and n / total != b[0] / b[1]:
        return f"{'up' if n / total > b[0] / b[1] else 'down'} from {b[0]}/{b[1]} last run"
    return "same as last run" if b == (n, total) else f"last run: {b[0]}/{b[1]}"


# The cat from assets/bite-logo.svg, for the share card (inline, so the card is one file that works offline).
CAT_SVG = ('<defs><mask id="m"><rect width="200" height="200" fill="white"/><path d="M86 133 Q93 140 100 133 Q107 140 '
           '114 133" fill="none" stroke="black" stroke-width="3.2" stroke-linecap="round"/></mask></defs><g mask="url(#m)">'
           '<path fill="#141118" d="M36 102 C34 80 38 52 44 24 C60 38 72 50 80 56 Q100 50 120 56 C128 50 140 38 156 24 '
           'C162 52 166 80 164 102 C164 142 136 170 100 170 C64 170 36 142 36 102 Z"/></g>'
           '<path fill="#c4e83a" d="M54 98 Q76 84 93 105 Q70 117 54 98 Z"/><path fill="#c4e83a" d="M146 98 Q124 84 107 105 '
           'Q130 117 146 98 Z"/><ellipse cx="75" cy="101" rx="2.6" ry="9" fill="#141118"/><ellipse cx="125" cy="101" '
           'rx="2.6" ry="9" fill="#141118"/><path fill="#e88a96" d="M95 122 L105 122 L100 128 Z"/>'
           '<path fill="#fbf8ee" d="M104.5 136.5 L112 136 L108 149 Z"/>')
# data: URI of the cat for the browser tab icon in report.html (works offline).
CAT_ICON = "data:image/svg+xml," + urllib.parse.quote(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="20 14 160 166">{CAT_SVG}</svg>'
)
# The cat in plain ASCII for a Bite-proof terminal run (assets/bite-logo.svg: pointy ears, one fang).
CAT_ASCII = (
    "   /\\_/\\\n"
    "  ( o.o )\n"
    "  =( v )="
)


def write_card(root: Path, n: int, total: int, trend_line: str = "") -> Path | None:
    """bite_proof/card.svg: the score as a 1200x630 picture to share (the size link previews use)."""
    import html
    from datetime import date
    if not total:
        return None
    e = html.escape
    arc, done = 2 * 3.14159 * 150, n == total
    color = "#5fbf86" if done else "#e0a84a"
    words = ("Every change Bite checked had a test that noticed it." if done else
             ("No test noticed the one change Bite checked." if total == 1 else
              f"A test noticed {n} of the {total} changes Bite checked."))
    trend_color = "#e0a84a" if trend_line.startswith("Down") else "#5fbf86"
    trend_svg = (
        f'<text x="450" y="444" font-size="30" fill="{trend_color}">{e(trend_line)}</text>'
        if trend_line else ""
    )
    stamp_svg = (
        '<g transform="rotate(-8 225 545)" fill="none" stroke="#5fbf86" stroke-linejoin="round">'
        '<rect x="105" y="510" width="240" height="70" rx="5" stroke-width="7"/>'
        '<rect x="115" y="520" width="220" height="50" rx="2" stroke-width="2"/>'
        '<text x="225" y="554" fill="#5fbf86" stroke="none" '
        'font-family="system-ui,-apple-system,\'Segoe UI\',sans-serif" font-size="25" '
        'font-weight="800" letter-spacing="1.3" text-anchor="middle">BITE-PROOF</text></g>'
    ) if done else ""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" role="img"
 aria-label="Bite score for {e(root.name)}: {n} of {total} changes noticed by a test">
<rect width="1200" height="630" fill="#161615"/>
<g transform="translate(225 315)"><circle r="150" fill="#22211f" stroke="#2c2b29" stroke-width="28"/>
<circle r="150" fill="none" stroke="{color}" stroke-width="28" stroke-linecap="round" transform="rotate(-90)"
 stroke-dasharray="{arc * n / total:.1f} {arc:.1f}"/>
<svg x="-80" y="-84" width="160" height="166" viewBox="20 14 160 166">{CAT_SVG}</svg></g>
<g font-family="system-ui,-apple-system,'Segoe UI',sans-serif" fill="#ecebe6">
<text x="450" y="150" font-size="34" fill="#9a9992">Bite score · {e(root.name[:40])}</text>
<text x="442" y="320" font-size="{190 if len(f"{n}/{total}") <= 5 else 130}" font-weight="700" fill="{color}">{n}/{total}</text>
<text x="450" y="392" font-size="30">{e(words)}</text>
{trend_svg}
<text x="450" y="560" font-size="24" fill="#9a9992">{date.today().isoformat()} · if this change disappeared, would any test notice?</text>
<text x="450" y="596" font-size="24" fill="#9a9992">github.com/connabyss/bite</text></g>
{stamp_svg}
</svg>
"""
    p = proof_dir(root) / "card.svg"
    p.write_text(svg, encoding="utf-8")
    return p


def flat(text: str) -> str:
    """say()'s sentence without its Markdown, for the terminal and the report page."""
    return re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text).replace("**", "").replace("`", "")


def short(title: str, n: int = 70) -> str:
    """A commit title cut to fit a terminal line: at a space, with "…", never mid-word."""
    if len(title) <= n:
        return title
    cut = title[:n - 1].rsplit(" ", 1)[0] if " " in title[:n - 1] else title[:n - 1]
    return cut.rstrip(" ,.:;-") + "…"


def commit_link(root: Path) -> str:
    """https://github.com/owner/name/commit/ for a GitHub origin, else "" (the report then shows plain shas)."""
    url = repo.git(root, "remote", "get-url", "origin") or ""
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
    return f"https://github.com/{m.group(1)}/commit/" if m else ""


def write_html(root: Path, cs: list, tried: list, seconds: float, trend: dict | None = None) -> Path:
    """One page that says what was checked and how each commit did, to open in a browser or screenshot."""
    import html
    from datetime import datetime
    e = html.escape
    def badge_with_copy(markdown: str) -> str:
        return (
            f'<span class="badge-copy">'
            f'<code>{e(markdown)}</code>'
            f'<button class="copy-badge" type="button" '
            f'data-copy="{e(markdown, quote=True)}">Copy</button>'
            f'</span>'
        )
    link = commit_link(root)
    checked = [c for c in cs if c.get("undo")]
    kinds = [say(c)[0] for c in checked]
    false_done = [r for r in tried if r.get("status") == "FALSE DONE"]
    sha = lambda x: (f'<a href="{e(link + x)}">{x[:8]}</a>' if link else x[:8])  # noqa: E731
    rows = "".join(f'<tr class="{k}"><td><code>{sha(c["sha"])}</code></td><td>{e(c["subject"])}</td>'
                   f'<td><span class="dot"></span>{e(flat(w)[2:].strip())}' + (f'<div class="why">{e(c["why"])}</div>' if c.get("why") else "")
                   + "</td></tr>" for c in checked for k, _, w in [say(c)])
    claims = "".join(f'<tr class="{"odd" if r["status"] == "FALSE DONE" else "held" if r["status"] == "holds" else "skip"}">'
                     f'<td><code>{sha(r["sha"])}</code></td><td>{e(r["subject"])}</td><td><span class="dot"></span>'
                     + (f'False "done": {e(r.get("bug", ""))} Today\'s code: {e(r.get("today", ""))}.'
                        if r["status"] == "FALSE DONE" else "The claim held" if r["status"] == "holds" else e(r["status"]))
                     + "</td></tr>" for r in tried)
    tiles = [(len(checked), "commits checked", ""), (kinds.count("held"), "a test noticed", "held"),
             (kinds.count("gap") + kinds.count("odd") + kinds.count("none"), "no test noticed", "gap"),
             (kinds.count("skip") + kinds.count("fail"), "couldn't check", "skip")]
    if "back" in kinds:
        tiles.insert(3, (kinds.count("back"), "undone by a later commit", "odd"))
    if tried:
        tiles.append((len(false_done), f"false \"done\" of {len(tried)} claims tested", "odd"))
    n, total = score(kinds)
    ring = ""
    tw = trend_words(n, total, trend)
    if total:  # the score as a ring: the green part is the share of changes a test noticed
        arc = 2 * 3.14159 * 42
        ring = (f'<div class="score {"held" if n == total else "gap"}"><svg viewBox="0 0 100 100" width="104" height="104" role="img" aria-label="Bite score '
                f'{n} of {total}"><circle cx="50" cy="50" r="42" class="track"/><circle cx="50" cy="50" r="42" class="arc" '
                f'stroke-dasharray="{arc * n / total:.1f} {arc:.1f}" transform="rotate(-90 50 50)"/>'
                f'<text x="50" y="49" class="big">{n}/{total}</text><text x="50" y="66" class="small">noticed</text></svg>'
                f'<div><b>Bite score: {n} of {total}</b>'
                + (f' <span class="trend {tw.split()[0].lower()}">'
                   f'{"↑ " if tw.startswith(("up", "Bite-proof")) else "↓ " if tw.startswith("down") else ""}{e(tw)}</span>'
                   if tw else "")
                + '<br>'
                + ("Every change Bite could check had a test that noticed it." if n == total else
                   f"{total - n} change{'' if total - n == 1 else 's'} could wander off and no test would say a word."
                   if ROAST[0] else ("No test noticed the one change Bite could check." if total == 1 else f"No test noticed any of the {total} changes Bite could check.") if n == 0 else
                   f"A test noticed {n} of the {total} changes Bite could check. The other {total - n} could break "
                   "quietly.")
                + f'<div class="why">README badge: {badge_with_copy(score_badge(n, total))}'
                + (' &middot; <a href="card.svg">a picture of this score to share</a>' if (proof_dir(root) / "card.svg").is_file() else "")
                + '</div></div></div>')
    bad = [c for c in checked if say(c)[0] in ("gap", "odd", "back")]
    mw, wanted = most_wanted(cs) if len(bad) > 1 else None, ""
    if mw:
        w, why = mw
        wanted = (f'<div class="wanted"><div class="tag">Most wanted</div><b><code>{sha(w["sha"])}</code> '
                  f'{e(w["subject"])}</b><div>If you write one test today, make it this one: {e(why)}.</div></div>')
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bite report: {e(root.name)}</title>
<link rel="icon" href="{CAT_ICON}">
<style>
:root{{--bg:#fbfaf7;--fg:#1d1d1b;--mute:#6b6a65;--line:#e4e1d8;--held:#2e7d4f;--gap:#b7791f;--odd:#c0392b;--skip:#8a8a85}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161615;--fg:#ecebe6;--mute:#9a9992;--line:#2c2b29;--held:#5fbf86;--gap:#e0a84a;--odd:#ef6b5b;--skip:#7d7c77}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:920px;margin:0 auto;padding:32px 16px}} h1{{margin:0;font-size:28px}} h2{{font-size:18px;margin:32px 0 8px}}
.sub{{color:var(--mute)}} a{{color:inherit}} code{{font:13px ui-monospace,Consolas,monospace}}
.tiles{{display:flex;flex-wrap:wrap;gap:12px;margin:24px 0}} .tile{{flex:1 1 140px;border:1px solid var(--line);border-radius:10px;padding:12px 14px}}
.tile b{{display:block;font-size:30px;line-height:1.1}} .tile.held b{{color:var(--held)}} .tile.gap b{{color:var(--gap)}}
.tile.odd b{{color:var(--odd)}} .tile.skip b{{color:var(--skip)}}
table{{width:100%;border-collapse:collapse}} td{{padding:8px 6px;border-top:1px solid var(--line);vertical-align:top}}
td:first-child{{white-space:nowrap}} .dot{{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;background:var(--skip)}}
.held .dot{{background:var(--held)}} .gap .dot,.none .dot{{background:var(--gap)}} .odd .dot,.fail .dot,.back .dot{{background:var(--odd)}}
.why{{color:var(--mute);font-size:13px}} .proof{{border:1px solid var(--held);border-radius:10px;padding:12px 14px}}
.badge-copy{{display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap}}
.copy-badge{{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:6px;padding:3px 8px;font:inherit;font-size:12px;cursor:pointer}}
.copy-badge:hover{{background:var(--line)}}
.proof b{{color:var(--held)}} .score{{display:flex;gap:18px;align-items:center;margin:24px 0 0}}
.score .track{{fill:none;stroke:var(--line);stroke-width:10}} .score .arc{{fill:none;stroke:var(--gap);stroke-width:10;stroke-linecap:round}} .score.held .arc{{stroke:var(--held)}}
.score .big{{fill:var(--fg);font:700 22px system-ui,sans-serif;text-anchor:middle}} .score .small{{fill:var(--mute);font:12px system-ui,sans-serif;text-anchor:middle}}
.score code{{word-break:break-all}} .trend{{color:var(--mute);font-weight:400;margin-left:6px}} .trend.up,.trend.bite-proof{{color:var(--held)}} .trend.down{{color:var(--gap)}}
.wanted{{margin:20px 0 0;border:2px dashed var(--gap);border-radius:10px;padding:12px 16px}}
.wanted .tag{{display:inline-block;font:700 11px system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;
color:var(--bg);background:var(--gap);border-radius:4px;padding:2px 7px;margin-bottom:6px}} .wanted b{{display:block}} footer{{margin-top:32px;color:var(--mute);font-size:13px}}
</style>
<main>
<h1><img src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-avatar.png" width="32" height="32" alt="Bite" style="vertical-align: middle; margin-right: 8px;"> Bite report: {e(root.name)}</h1>
<div class="sub">{datetime.now():%Y-%m-%d %H:%M} &middot; did the recent "fixed" commits hold? &middot; {seconds:.0f}s, ${SPENT[0]:.2f}</div>
{ring}
{wanted}
{f'<p class="proof"><b>Bite-proof. Nice work.</b> Every change Bite checked had a test that noticed it. Badge for your README:<br>{badge_with_copy(BADGE)}</p>' if bite_proof(kinds, tried) else ""}
<div class="tiles">{"".join(f'<div class="tile {k}"><b>{n}</b>{e(t)}</div>' for n, t, k in tiles)}</div>
{f'<h2>Claims tested</h2><table>{claims}</table>' if tried else ""}
<h2>If this change disappeared, would any test notice?</h2>
{f'<table>{rows}</table>' if rows else '<p class="sub">No commits were checked.</p>'}
<footer>✅ means a test failed when Bite took the change out. That's the good result: the test caught it, so it will warn you if the change ever breaks. It doesn't prove the commit has no other bugs.
Details and rerun commands are in the other files in this folder. Made by <a href="https://github.com/connabyss/bite">Bite</a>.</footer>
<script>
document.addEventListener("click", async (event) => {{
    const button = event.target.closest(".copy-badge");
    if (!button) return;

    try {{
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = "Copied!";

        setTimeout(() => {{
            button.textContent = "Copy";
        }}, 1500);
    }} catch (error) {{
        button.textContent = "Copy failed";

        setTimeout(() => {{
            button.textContent = "Copy";
        }}, 1500);
    }}
}});
</script>
</main>
"""
    out = proof_dir(root) / "report.html"
    out.write_text(page, encoding="utf-8")
    return out


# The cat logo at the start of every comment's heading, so Bite's comments look like Bite's. Hosted on main, not in
# the comment, because GitHub won't show images written into a comment.
CAT = ('<img src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-avatar.png" '
       'width="24" height="24" alt="Bite" align="top">')


# The code fence's language for a written test, so GitHub colors it.
FENCE_LANG = {".py": "python", ".js": "js", ".mjs": "js", ".cjs": "js", ".ts": "ts", ".tsx": "tsx", ".jsx": "jsx",
              ".rs": "rust", ".go": "go", ".cs": "csharp", ".java": "java", ".kt": "kotlin"}


MENTION = re.compile(r"(?<![\w@/.])@(?=[A-Za-z0-9])")


HTML_TAG = re.compile(r"<[A-Za-z!/?]|\]\(")  # raw HTML, autolinks and link destinations


def inline_code(ln: str) -> list:
    """A line cut into (is_prose, text) pieces the way GitHub finds `code` spans: a run of backticks opens a span
    only if a run of the same length closes it later; a backslash-escaped backtick, or a run with no partner, is
    plain text (and "\\\\" is an escaped backslash, so a backtick right after it still counts)."""
    out, prose, i = [], [], 0
    while i < len(ln):
        if ln[i] == "\\" and ln[i + 1:i + 2] in string.punctuation and ln[i + 1:i + 2]:  # \` \\ \* ...
            prose.append(ln[i:i + 2])
            i += 2
            continue
        if ln[i] != "`":
            prose.append(ln[i])
            i += 1
            continue
        n = len(ln[i:]) - len(ln[i:].lstrip("`"))
        close = re.compile(r"(?<!`)" + "`" * n + r"(?!`)").search(ln, i + n)
        if not close:
            prose.append("`" * n)
            i += n
            continue
        out += [(True, "".join(prose)), (False, ln[i:close.end()])]
        prose, i = [], close.end()
    return out + [(True, "".join(prose))]


def unping(text: str) -> str:
    """One line of inline Markdown (a table cell, a title) with every mention outside `code` broken. Raw HTML, an
    autolink or a link destination (`<!-- ` -->`, `<a title="`">`, `[x](/a`b)`) is read before code spans and can
    hide a backtick, so such a line breaks every mention, code included: a stray word joiner in code beats a ping."""
    if HTML_TAG.search(text):
        return MENTION.sub("@\u2060", text)
    return "".join(MENTION.sub("@\u2060", t) if prose else t for prose, t in inline_code(text))


def no_pings(lines: list) -> list:
    """A commit title like "thanks @alice" or "Bump @types/node" must not notify anyone when Bite's comment quotes
    it: an invisible word joiner after the @ keeps GitHub from reading it as a mention. Code (fenced blocks and
    `inline` spans) is left as it is, so a test Bite wrote still pastes in unchanged."""
    out, fence = [], ""
    for ln in lines:
        st = ln.strip()
        if fence:  # only a bare run of the same mark, at least as long, closes it ("```text" in output doesn't)
            if re.fullmatch(re.escape(fence[0]) + "{%d,}" % len(fence), st):
                fence = ""
        elif m := re.match(r"(`{3,}|~{3,})", st):
            fence = m.group(1)
        else:
            ln = unping(ln)
        out.append(ln)
    return out


COMMENT_MAX = 65000  # GitHub's limit is 65,536 characters; a little room for what the Action adds


def write_comment(root: Path, cs: list, none: str = "", error: str = "", newest: str = "", tried: list = ()) -> Path:
    """The free check in plain words for a pull request comment (the GitHub Action posts it): a verdict, what to
    do next, then one line per commit. none says why nothing was checked, error why Bite couldn't start, and newest
    is the pull request's newest commit: only its failing tests decide the verdict."""
    import html
    link = commit_link(root)
    checked = [c for c in cs if c.get("undo")]
    said = [say(c, newest) for c in checked]
    kinds = [k for k, _, _ in said]
    bad = [c for c, k in zip(checked, kinds) if k in ("gap", "odd")]
    wrote = [c for c in bad if (c.get("guard") or {}).get("status") == "WRITTEN"]
    sha = lambda c: f"[`{c['sha'][:8]}`]({link}{c['sha']})" if link else f"`{c['sha'][:8]}`"  # noqa: E731
    why = lambda c: f" Why: {html.escape(short(c['why'], 500), quote=False).replace('`', chr(39))}." if c.get("why") else ""  # noqa: E731
    # The verdict first; the commit's own title after it, quoted and small, so it doesn't read as Bite talking.
    line = lambda c, k, w: (f"- {w}" + (why(c) if "tests failed here" in w else "")  # a fail's why is in the heading  # noqa: E731
                            + f"<br><sub>Commit {sha(c)}: “{html.escape(short(c['subject'], 200), quote=False)}”</sub>")
    lines = ["<!-- bite-check -->"]
    if error:
        lines += ["### ❌ Bite couldn't start", "", html.escape(error, quote=False), "",
                  "**Next:** fix that and push again. Bite checks again on every push."]
    elif "fail" in kinds:
        f = checked[kinds.index("fail")]
        later = f.get("head") and f["head"] != f["sha"]
        lines += ["### ❌ Bite: your tests fail, so it couldn't check this pull request", "",
                  "Your tests fail before Bite takes anything out. Bite's question is \"if a change disappeared, "
                  "would a test notice?\", and it can't ask that while they already fail.", "",
                  f"- **Where:** commit {sha(f)}, "
                  + ("the newest commit that changed code. The commits after it changed no code, and the tests fail "
                     f"on the newest one too ({sha({'sha': f['head']})})." if later else
                     "the newest commit in this pull request.")]
        if f.get("why") or f.get("head_why"):
            lines += ["- **What failed:** `" + html.escape(f.get("head_why") or f["why"], quote=False).replace("`", "'") + "`"]
        lines += ["- **About your changes:** nothing yet. Bite hasn't checked them, so this isn't a verdict on them.", "",
                  "**Next:** run your tests, fix what fails, and push. Bite checks again on every push. If they pass "
                  f"on your own computer, Bite may be running them the wrong way: [tell Bite how to run them]({SETUP_LINK})."]
    elif "back" in kinds:
        back = kinds.count("back")
        lines += [f"### 🔁 Bite: {'a fix' if back == 1 else f'{back} fixes'} came undone", "",
                  f"A later commit put the old code back, so {'the 🔁 fix' if back == 1 else 'each 🔁 fix'} below is gone "
                  "from today's code. If that was on purpose, all good.", "",
                  "**Next:** if it wasn't, put the fix back with a test that fails without it, so it can't slip out again."
                  + (f" Bite also found {len(bad)} change{'' if len(bad) == 1 else 's'} no test noticed (⚠️ below)." if bad else "")]
    elif bad:
        one = len(bad) == 1
        lines += [f"### ⚠️ Bite: no test noticed {len(bad)} change{'' if one else 's'}", "",
                  f"Bite took {'the ⚠️ change' if one else 'each ⚠️ change'} below out and every test still passed. If "
                  f"{'it' if one else 'they'} broke later, nothing would warn you. That's fine for a tidy-up, a rename or docs.", "",
                  ("**Next:** if the change should do something, add a test that fails without it." if not wrote else
                   "**Next:** paste in the test Bite wrote below (🧪): it passes with the change and fails without it."
                   if len(wrote) == len(bad) else
                   f"**Next:** paste in the test{'s' if len(wrote) > 1 else ''} Bite wrote below (🧪) for {len(wrote)} of "
                   "them. For the rest, if the change should do something, add a test that fails without it.")]
    elif "none" in kinds and "held" not in kinds:
        lines += ["### ⚠️ Bite: no tests found", "", "Bite couldn't find any tests to run, so nothing would notice if this code broke.", "",
                  f"**Next:** add a test, or [point Bite at your tests]({SETUP_LINK})."]
    elif "held" in kinds:
        lines += ["### ✅ Bite-proof. Nice work." if bite_proof(kinds) else "### ✅ Bite: a test noticed every change", "",
                  "Bite took each change out, one at a time, and a test noticed every time. If one breaks later, that "
                  "test will warn you."]
        if bite_proof(kinds):
            lines += ["", f"Badge for your README: `{BADGE}`"]
    elif checked:
        lines += ["### ➖ Bite: nothing here to check", "", "Bite skipped every commit here. Each one says why."]
    else:
        lines += ["### ➖ Bite: nothing here to check", "",
                  none or "No commit in this pull request changed code: only docs, settings or tests."]
    if checked:
        lines += [""] + [line(c, k, re.sub(r"\*\*Next:\*\* .*$", "**Next:** paste in the test Bite wrote (🧪 below).", w)
                              if c in wrote else re.sub(r" \*\*Next:\*\* .*$", "", w) if k == "fail" else w)
                         for c, (k, _, w) in zip(checked, said)]  # a fail's next step is in the heading
    folds = []  # where each written test's code sits in lines, to leave out if the comment gets too long
    for c in wrote:  # --write-tests: the missing test, folded, ready to paste in
        g = c["guard"]
        fence = "~~~~"  # never closed early by a ``` inside the test
        lines += ["", f"<details><summary>🧪 The missing test for {sha(c)}: passes with the change, fails without it</summary>", "",
                  f"Save it as `{g['test_file']}` and run `{g['run']}`."
                  + (f" It checks that {html.escape(g['guards'].rstrip('.'), quote=False)[:200]}." if g.get("guards") else ""), ""]
        folds.append((len(lines), g["test_file"]))
        lines += [fence + FENCE_LANG.get(Path(g["test_file"]).suffix.lower(), ""), g["test"].rstrip(), fence, "", "</details>"]
    run = os.environ.get("GITHUB_RUN_ID", "")
    if wrote and run.isdigit():  # the Action uploads bite_proof/missing_tests/ as a download on the run's page
        url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{run}"
        lines += ["", f"📥 Or download {'it' if len(wrote) == 1 else 'them all'}, already in the right folder"
                  f"{'' if len(wrote) == 1 else 's'}: **bite-missing-tests** under Artifacts on [this run's page]({url})."]
    n, out_of = score(kinds)
    if out_of and not error and "fail" not in kinds and not bite_proof(kinds):
        lines += ["", f"<sub>Bite score for these commits: **{n}/{out_of}** noticed by a test.</sub>"]
    total, last = os.environ.get("BITE_PR_COMMITS", ""), os.environ.get("BITE_CHECKED_COMMITS", "")
    if total.isdigit() and last.isdigit() and int(total) > int(last) and not error:
        lines += ["", f"Bite looked at the newest {last} of this pull request's {total} commits."]
    # Every comment ends the same way: the fold, the same few words on how Bite checks, and the link.
    lines += ["", "<details><summary>How Bite checks</summary>", "",
              "Bite asks one question about each change: if it disappeared, would any test notice? It takes the change "
              "out, runs your tests, and puts it back. "
              + ("The steps to rerun each check yourself are on the job's summary page. " if bad else "")
              + "[What is Bite?](https://github.com/connabyss/bite)", "", "</details>"]
    lines[1] = lines[1].replace("### ", f"### {CAT} ", 1)
    lines = no_pings(lines)
    # GitHub refuses a comment over 65,536 characters, and then the Action posts nothing at all. Written tests are
    # the long part: leave their code out, newest first, until the comment fits (each is saved in missing_tests/).
    for at, name in reversed(folds):
        if len("\n".join(lines)) <= COMMENT_MAX:
            break
        lines[at:at + 3] = [f"Too long to show with the rest here: it's `bite_proof/missing_tests/{name}` "
                            "(and in the **bite-missing-tests** download when the Action ran)."]
    body = "\n".join(lines)
    if len(body) > COMMENT_MAX:
        body = body[:COMMENT_MAX - 200].rsplit("\n", 1)[0] + "\n\n…cut here: too long for one GitHub comment. " \
               "The full report is in bite_proof/ (FREE_REPORT.md)."
    p = proof_dir(root) / "COMMENT.md"
    p.write_text(body + "\n", encoding="utf-8")
    write_results(root, cs, none, error, newest, tried)
    return p


# --json: the names in results.json are kept from release to release (a change to them bumps "schema").
RESULT_NAMES = {"held": "noticed", "gap": "no_test_noticed", "odd": "its_tests_didnt_notice", "fail": "tests_fail",
                "none": "no_tests", "skip": "skipped", "back": "undone_later"}


def results(cs: list, none: str = "", error: str = "", newest: str = "", tried: list = ()) -> dict:
    """The run for other programs (bite --json, bite_proof/results.json): the same results as the comment, under
    names that stay the same between releases. The fields are listed in docs/score-and-results.md (Results for other tools)."""
    checked = [c for c in cs if c.get("undo")]
    commits = []
    for c in checked:
        kind, label, text = say(c, newest)
        r = {"sha": c["sha"], "subject": c["subject"], "result": RESULT_NAMES[kind],
             "label": label.split(" ", 1)[1] if " " in label else label, "detail": flat(text)[2:].strip()}
        if c.get("why"):
            r["why"] = c["why"]
        if c.get("set_aside"):
            r["set_aside"] = c["set_aside"]
        if c.get("undone_by"):
            r["undone_by"] = c["undone_by"]
        if (c.get("guard") or {}).get("status") == "WRITTEN":
            r["missing_test"] = {k: c["guard"][k] for k in ("test_file", "run") if c["guard"].get(k)}
        commits.append(r)
    kinds = {r["result"] for r in commits}
    outcome = ("error" if error else "tests_fail" if "tests_fail" in kinds
               else "undone_later" if "undone_later" in kinds
               else "gaps" if kinds & {"no_test_noticed", "its_tests_didnt_notice"}
               else "no_tests" if "no_tests" in kinds and "noticed" not in kinds
               else "noticed" if "noticed" in kinds else "nothing_checked")
    false_done = [{"sha": r["sha"], "subject": r.get("subject", ""), "bug": r.get("bug", ""), "today": r.get("today", "")}
                  for r in tried if r.get("status") == "FALSE DONE"]
    n, total = score([say(c, newest)[0] for c in checked])
    out = {"schema": 1, "bite": _installed_version(), "outcome": outcome, "message": error or none,
           "commits": commits, "false_done": false_done}
    if total and not error:
        out["score"] = {"noticed": n, "out_of": total, "badge": score_badge(n, total)}
    return out


LAST_RESULTS = [None]  # the results.json this run wrote, for --json


def summary_table(commits: list) -> str:
    """Every change checked, one row each, as a Markdown table (the GitHub job page shows it). A commit title's
    "@alice" gets the same word joiner as in the comment, so the job page never links a stranger's profile."""
    if not commits:
        return ""
    gaps = sum(r["result"] in ("no_test_noticed", "its_tests_didnt_notice", "undone_later") for r in commits)
    held = sum(r["result"] == "noticed" for r in commits)
    rows = ["### Bite: every change checked", "",
            f"{len(commits)} checked: {held} ✅ a test noticed, {gaps} with no test that notices"
            + (f", {len(commits) - held - gaps} other" if len(commits) - held - gaps else "") + ".", "",
            "| Commit | Change | Result |", "|---|---|---|"]
    icon = {"noticed": "✅", "no_test_noticed": "❌", "its_tests_didnt_notice": "❌", "undone_later": "🔁"}
    for r in commits:
        title = unping(short(r.get("subject", "")).replace("|", "\\|"))  # per cell: inline only, no fences
        label = r.get("label", "").replace("|", "\\|")
        label = label if label.startswith(icon.get(r["result"], "")) else f"{icon.get(r['result'], '➖')} {label}"
        rows.append(f"| `{r['sha'][:8]}` | {title} | {label}"
                    + (f" (test written: `{r['missing_test']['test_file']}`)" if r.get("missing_test") else "") + " |")
    return "\n".join(rows) + "\n"


def job_summary(commits: list) -> None:
    """On GitHub Actions, the table goes on the job's page too (GITHUB_STEP_SUMMARY), so nobody has to read the log."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path and commits:
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(summary_table(commits) + "\n")
        except OSError:
            pass


def write_results(root: Path, cs: list, none: str = "", error: str = "", newest: str = "", tried: list = ()) -> Path:
    p = proof_dir(root) / "results.json"
    r = results(cs, none, error, newest, tried)
    p.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    write_badge(root, r.get("score"))
    job_summary(r["commits"])
    LAST_RESULTS[0] = p
    return p


def arg(path: str) -> str:
    """A file path ready to paste into a shell command: quoted when it has a space or another character the shell
    would read ("my pkg/shop.py"). Double quotes where they're safe, since bash, PowerShell and cmd all read them."""
    if re.fullmatch(r"[\w./:@%+=,-]+", path):
        return path
    return f'"{path}"' if not re.search(r'[$`"\\!]', path) else shlex.quote(path)


def undo_steps(root: Path, sha: str, files: list, moved: dict | None = None) -> list:
    """The commands that take a commit's code change back out: restore the files it edited, delete the ones it
    created. `git checkout <sha>^ -- <file>` fails for a file the commit added, so it can't carry those. A file it
    moved gets its old content under its new name."""
    restored, created, steps = [], [], []
    for rel in files:
        if (moved or {}).get(rel):
            steps.append(f"git show {arg(f'{sha}^:{moved[rel]}')} > {arg(rel)}")
            continue
        target = restored if repo.git(root, "cat-file", "blob", f"{sha}^:{rel}", raw=True) is not None else created
        target.append(rel)
    if created:
        steps.append("rm -f " + " ".join(map(arg, created)))
    if restored:
        steps.append(f"git checkout {sha}^ -- {' '.join(map(arg, restored))}")
    return steps


def write_free(root: Path, cfg, flagged: list) -> Path:
    """The free pass's findings, each with a rerun recipe and a note to hand to the user's own coding AI."""
    lines = ["# Bite: changes no test noticed", "",
             "Bite took each change below out, kept the tests, and ran them. Every test still passed, so nothing would "
             "warn you if the change broke. This check is free; no AI was used.", ""]
    mw = most_wanted(flagged) if len(flagged) > 1 else None
    if mw:
        lines += [f"**Most wanted:** if you write one test today, make it the one for {mw[0]['sha'][:8]} "
                  f"(section {flagged.index(mw[0]) + 1}): {mw[1]}.", ""]
    for i, c in enumerate(flagged, 1):
        sha = c["sha"]
        steps = undo_steps(root, sha, c["code"], c.get("moved"))
        if c.get("part_undo"):  # only the piece no test noticed: its file with just that piece taken out
            steps = []
            for rel, data in c["part_undo"].items():
                if data is None:
                    steps.append(f"rm -f {arg(rel)}")
                    continue
                keep = proof_dir(root) / f"{sha[:8]}_part_{Path(rel).name}"
                keep.write_bytes(data)
                steps.append(f"cp {arg(keep.as_posix())} {arg(rel)}")
        lines += [f"## {i}. {sha[:8]} {c['subject']}", "", f"- What Bite saw: {say(c)[2][3:]}",
                  f"- Code it changed: {', '.join(c['code'])}", "", "Check it yourself (a throwaway copy; your checkout "
                  "isn't touched):", "", "```", f"git worktree add ../bite_check {sha}", "cd ../bite_check",
                  *steps, c.get("aside_cmd") or cfg.test_cmd, "# every test passes: no test noticed the change was gone",
                  f"cd {arg(root.as_posix())}", "git worktree remove --force ../bite_check", "```", "", "Hand this to your coding AI:", "", "```",
                  f"Commit {sha[:8]} (\"{c['subject']}\") changed {', '.join(c['code'])}. With that change undone, "
                  f"the tests still pass ({'its own tests: ' + ', '.join(c['test_code']) if c.get('test_code') else 'no test covers it'}). "
                  "Write one small test of what this commit changed, next to the existing tests. Show that it fails "
                  f"with the change undone ({'; '.join(steps)} in a throwaway worktree) and passes "
                  "with it. Don't change the code.", "```", ""]
        g = c.get("guard") or {}
        if g.get("status") == "WRITTEN":
            name = f"{sha[:8]}_{Path(g['test_file']).name}"
            (proof_dir(root) / name).write_text(g["test"], encoding="utf-8")
            lines += ["Bite wrote the missing test (`--write-tests`). It passed twice with the change in, and with the "
                      "change taken out it failed like this:", "", "```", g["fail"].strip(), "```", "",
                      f"- The test: [{name}]({name}). Save it as `{g['test_file']}`, then run `{g['run']}`.", ""]
        elif g:
            lines += [f"Bite tried to write the missing test (`--write-tests`) but didn't keep it: {g['status']}.", ""]
    p = proof_dir(root) / "FREE_REPORT.md"
    p.write_text("\n".join(no_pings(lines)), encoding="utf-8")  # the Action puts it on the job page too
    return p


def save_missing_tests(root: Path, cs: list) -> list:
    """Each test --write-tests kept, at its own path inside bite_proof/missing_tests/, so the whole folder can be
    dropped into the project as it is (the Action offers it as a download and can open a pull request with it).
    Two tests at one path (each written on its own copy) get the commit's short sha in the second one's name."""
    d = proof_dir(root) / "missing_tests"
    shutil.rmtree(d, ignore_errors=True)  # last run's tests aren't this run's
    saved = []
    for c in cs:
        g = c.get("guard") or {}
        if g.get("status") != "WRITTEN":
            continue
        rel = g["test_file"]
        if rel in saved:
            rel = re.sub(r"(?i)(bite_?claim)", lambda m: f"{m.group(1)}_{c['sha'][:8]}", rel, count=1)
            if rel in saved:
                continue  # no bite_claim in its name to tell them apart: the comment still shows it
        f = d / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(g["test"], encoding="utf-8")
        saved.append(rel)
    if not saved:
        shutil.rmtree(d, ignore_errors=True)
    return saved


def write_proof(root: Path, found: list) -> Path:
    d = proof_dir(root)
    lines = ["# Bite: false \"done\" commits", ""]
    for i, r in enumerate(found, 1):
        name = f"{r['sha'][:8]}_{Path(r['test_file']).name}"
        (d / name).write_text(r["test"], encoding="utf-8")
        lines += [f"## {i}. {r['sha'][:8]} {r['subject']}", "", f"- What's wrong: {r['bug']}",
                  f"- Today's code: {r['today']}", f"- Matters: {r['matters']}/3", f"- Test: [{name}]({name})",
                  f"- Run it: copy it to `{r['test_file']}`, then `{r['run']}`", "", "```", r["fail"].strip(), "```", ""]
    (d / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return d

# ---- the demo ------------------------------------------------------------------

# bite --demo: a made-up shop with two commits that say they fixed something. One added a test for its fix, the
# other didn't, so the free pass shows one change a test notices and one it doesn't.
DEMO_STEPS = [
    ("Start a tiny shop", {
        "shop.py": "def discount(price, percent):\n    return price - price * percent / 100\n\n\n"
                   "def total(prices):\n    return sum(prices)\n",
        "test_shop.py": "import unittest\n\nfrom shop import discount, total\n\n\nclass ShopTest(unittest.TestCase):\n"
                        "    def test_discount(self):\n        self.assertEqual(discount(100, 20), 80)\n\n"
                        "    def test_total(self):\n        self.assertEqual(total([1.5, 2.5]), 4.0)\n"}),
    ("Fix discounts over 100% making the price negative", {
        "shop.py": "def discount(price, percent):\n    return max(0, price - price * percent / 100)\n\n\n"
                   "def total(prices):\n    return sum(prices)\n",
        "test_shop.py": "import unittest\n\nfrom shop import discount, total\n\n\nclass ShopTest(unittest.TestCase):\n"
                        "    def test_discount(self):\n        self.assertEqual(discount(100, 20), 80)\n\n"
                        "    def test_discount_never_below_zero(self):\n        self.assertEqual(discount(50, 150), 0)\n\n"
                        "    def test_total(self):\n        self.assertEqual(total([1.5, 2.5]), 4.0)\n"}),
    ("Fix totals showing long decimals like 0.30000000000000004", {
        "shop.py": "def discount(price, percent):\n    return max(0, price - price * percent / 100)\n\n\n"
                   "def total(prices):\n    return round(sum(prices), 2)\n"}),
]

# bite --demo comeback: the same shop, then a later "simplify" commit quietly puts the old total() back. The comeback
# alarm notices the rounding fix is gone and names the commit that undid it.
COMEBACK_STEPS = DEMO_STEPS + [
    ("Simplify total()", {
        "shop.py": "def discount(price, percent):\n    return max(0, price - price * percent / 100)\n\n\n"
                   "def total(prices):\n    return sum(prices)\n"}),
]


def make_demo(dest: Path, steps: list = DEMO_STEPS) -> Path:
    """The demo project, built in dest as a git repo with one commit per entry of steps (DEMO_STEPS or COMEBACK_STEPS)."""
    dest.mkdir(parents=True, exist_ok=True)
    git = ["git", "-c", "user.name=Bite demo", "-c", "user.email=demo@example.invalid", "-c", "commit.gpgsign=false"]
    # Fixed dates, so every run makes the same commits (and the same short shas as the README shows).
    env = {**os.environ, "GIT_AUTHOR_DATE": "2026-01-01T12:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T12:00:00Z"}
    subprocess.run(["git", "init", "-q"], cwd=dest, check=True, capture_output=True)
    for subject, files in steps:
        for name, text in files.items():
            (dest / name).write_text(text, encoding="utf-8", newline="\n")
        subprocess.run([*git, "add", "-A"], cwd=dest, check=True, capture_output=True)
        subprocess.run([*git, "commit", "-q", "-m", subject], cwd=dest, check=True, capture_output=True, env=env)
    # The tests run with the Python Bite runs on, so the demo needs nothing else installed. Left out of the
    # commits: its path differs on every machine.
    (dest / ".bite.ini").write_text(f'[bite]\ntest_command = "{sys.executable}" -m unittest\n', encoding="utf-8")
    (dest / ".git" / "info" / "exclude").write_text(".bite.ini\n", encoding="utf-8")
    return dest


def demo(argv: list) -> int:
    comeback = "comeback" in argv
    dest = make_demo(Path(tempfile.mkdtemp(prefix="bite_demo_")) / "tiny-shop", COMEBACK_STEPS if comeback else DEMO_STEPS)
    if comeback:
        print(f"Bite demo, the comeback alarm: a made-up project in {dest}\n"
              "Two of its commits fixed something. Then a later commit, \"Simplify total()\", quietly put the old\n"
              "code back for one of them. Bite looks for fixes that are gone from today's code, and names who undid them.\n",
              flush=True)
    else:
        print(f"Bite demo: a made-up project in {dest}\n"
              "Two of its commits say they fixed something. One added a test for its fix, the other didn't.\n"
              "Bite takes each fix back out and runs the tests, to see whether any test notices it's gone.\n", flush=True)
    here = os.getcwd()
    os.chdir(dest)
    try:
        rc = main(["--free", *(a for a in argv if a not in ("--demo", "--free", "comeback"))])
    finally:
        os.chdir(here)
    print("\nThat was the demo; nothing of yours was touched.\n"
          f"To check your own project: type  {how_called()} --free  and a space, drag your project's folder into this\n"
          "window (that types its path for you), then press Enter.")
    return rc


def how_called() -> str:
    """The command this run was started with, as a person would type it again: bite, bite-check, pipx run bite-check,
    uvx bite-check, python -m bite_check or python recent.py."""
    exe, name = sys.executable.replace("\\", "/").lower(), Path(sys.argv[0] if sys.argv else "bite").name.lower()
    if name in ("bite_check.py", "__main__.py"):
        return "python -m bite_check"
    if name.endswith(".py"):
        return f"python {name}"
    if "/pipx/" in exe and "/.cache/" in exe:  # pipx run keeps its throwaway environments in pipx's .cache
        return "pipx run bite-check"
    if "/uv/" in exe and ("/archive-v" in exe or "/cache/" in exe):  # uvx: uv's cache
        return "uvx bite-check"
    return "bite-check" if name.startswith("bite-check") else "bite"


# Every option main() accepts; each one must be in the help text above (the self-test checks).
JSON_RUN = [False]  # set while --json runs, so a run outside a repo answers with JSON instead of the demo
FLAGS = {"--keep-output", "--verbose", "--free", "--all", "--any", "--serious", "--again", "--roast", "--demo", "--write-tests", "--json", "--quick"}
# 0 here checks nothing and still ends like a clean run (git log -n0 can never find a commit)
AT_LEAST_ONE = {"--last", "--free-checks", "--jobs", "--suspects"}
VALUED = {"--last": int, "--free-checks": int, "--suspects": int, "--budget": float, "--since": str, "--part-runs": int,
          "--shard": str, "--only": str, "--jobs": int}
VALUE_EXAMPLE = {"--budget": "1.00", "--since": "main", "--part-runs": 6, "--shard": "2/5", "--only": "1a2b3c4d", "--jobs": 4, "--suspects": 3}


def extras(root: Path, cfg) -> list:
    """The .bite.ini settings only recent.py reads (claim_command, free_test_command) go onto cfg; returns
    test_covers as a list of globs."""
    cfg.claim_cmd = cfg.free_cmd = ""
    ini = Path(os.environ["BITE_CONFIG"]) if os.environ.get("BITE_CONFIG") else root / ".bite.ini"
    if not ini.is_file():
        return []
    import configparser
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(ini, encoding="utf-8-sig")
    kit = bite.settings_section(cp)
    cfg.claim_cmd = kit.get("claim_command", "").strip()
    cfg.free_cmd = kit.get("free_test_command", "").strip()
    return [g.strip().replace("\\", "/") for g in kit.get("test_covers", "").split(",") if g.strip()]


def _installed_version():
    try:
        from importlib.metadata import PackageNotFoundError, version

        return version("bite-check")
    except PackageNotFoundError:  # running from a clone, not installed
        text = (bite.KIT_DIR / "pyproject.toml").read_text(encoding="utf-8")
        found = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
        return found.group(1) if found else "unknown"


UPDATE_LINE = 'pipx install --force bite-check --pip-args="--no-cache-dir"'


def latest_version(timeout=3):
    """The newest bite-check on PyPI, or None when it can't be told (offline, slow, or an odd answer). Only
    bite --version asks, so a check never waits on the network."""
    try:
        import urllib.request
        with urllib.request.urlopen("https://pypi.org/pypi/bite-check/json", timeout=timeout) as r:
            return str(json.load(r)["info"]["version"])
    except Exception:
        return None


def _newer(latest, current):
    """True when the version latest is newer than current (plain numbers like 0.10.0; 0.10.0 is newer than 0.9.0)."""
    try:
        return tuple(map(int, latest.split("."))) > tuple(map(int, current.split(".")))
    except (AttributeError, ValueError):
        return False


def leave_own_python() -> None:
    """Run the project's tests with the project's Python, not Bite's own. A tool runner like uvx
    (`uvx --from bite-check bite --free`) puts Bite's private environment first on PATH, so "python3 -m pytest"
    found a Python with no pytest and none of the project's packages. Drop that folder from PATH unless it's an
    environment the user turned on (VIRTUAL_ENV) or one inside the project (uv run, poetry, .venv)."""
    if sys.prefix == sys.base_prefix:
        return  # Bite runs in a plain Python: nothing of its own to step around
    own = Path(sys.prefix, "Scripts" if bite.WINDOWS else "bin")
    parts = os.environ.get("PATH", "").split(os.pathsep)
    same = lambda a, b: os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    if not parts or not parts[0] or not same(parts[0], own):
        return  # pipx, pip install and the plugin leave PATH alone: their Python is found the usual way
    if os.environ.get("VIRTUAL_ENV") and same(os.environ["VIRTUAL_ENV"], sys.prefix):
        return
    try:
        Path.cwd().resolve().relative_to(Path(sys.prefix).resolve().parent)
        return  # the project's own .venv, with Bite installed in it
    except ValueError:
        pass
    os.environ["PATH"] = os.pathsep.join(p for p in parts if not (p and same(p, own)))


def utf8_output() -> None:
    """Output sent to a file (`bite --free > run.log`) in UTF-8. On Windows it was written in the system's code page
    (cp1252), where ✅ and ⚠️ came out as "?" and a cut-off subject's "…" as a stray byte (marked's run.log). A
    terminal keeps its own encoding (Python writes Windows consoles in Unicode), and so does a pipe: the program
    reading it decodes with the system's code page, and UTF-8 there broke it."""
    import stat
    for stream in (sys.stdout, sys.stderr):
        try:
            if stat.S_ISREG(os.fstat(stream.fileno()).st_mode) and \
                    (stream.encoding or "").lower().replace("-", "") != "utf8":
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError, io.UnsupportedOperation):
            pass  # not a real stream (a test's capture): leave it


NO_TEST_COMMAND = (
    "It looks for pytest, npm test, cargo test, go test, dotnet test, Maven and Gradle.\n\n"
    "Tell Bite how to run yours in .bite.ini, next to your code:\n\n"
    "    [bite]\n"
    "    test_command = python -m pytest"
)


def main(argv=None):
    if argv is None:  # run from the command line (a test calling main() keeps its own PATH)
        leave_own_python()
        utf8_output()
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--json" in argv and argv[:1] not in (["live"], ["ask"], ["mcp"]) and not {"-h", "--help", "--version"} & set(argv):
        # Only the results go to stdout, so a program can read them; what Bite says along the way goes to stderr.
        import contextlib
        out, argv = sys.stdout, [a for a in argv if a != "--json"]
        LAST_RESULTS[0] = None
        JSON_RUN[0] = True
        try:
            with contextlib.redirect_stdout(sys.stderr):
                rc = main(argv)
        finally:
            JSON_RUN[0] = False
        if LAST_RESULTS[0]:
            out.write(LAST_RESULTS[0].read_text(encoding="utf-8"))
        else:
            out.write(json.dumps({"schema": 1, "bite": _installed_version(), "outcome": "error",
                                  "message": "Bite stopped before it had results (see above).", "commits": [],
                                  "false_done": []}) + "\n")
        return rc
    if argv[:1] == ["live"]:  # the live check for coding AIs (live.py): bite live, bite live --hook
        import live
        return live.main(argv[1:])
    if argv[:1] == ["ask"]:  # a question in plain words: "is last week's login fix guarded?" (ask.py)
        import ask
        return ask.main(argv[1:])
    if argv[:1] == ["mcp"]:  # the same check as a tool any coding AI can call (bite_mcp.py)
        import bite_mcp
        return bite_mcp.main(argv[1:])
    if "--version" in argv:
        current = _installed_version()
        print(f"bite {current}")
        latest = latest_version()
        if _newer(latest, current):
            print(f"Bite {latest} is out. To update, paste this line:\n  {UPDATE_LINE}\n"
                  "(pip users: python -m pip install --upgrade --no-cache-dir bite-check)")
        return 0
    if "-h" in argv or "--help" in argv:
        print(__doc__.strip())
        return 0
    i, folder = 0, None
    while i < len(argv):  # a typo must not fall through to the paid step
        if argv[i] in VALUED and i + 1 >= len(argv):
            print(f"Bite: {argv[i]} needs a value after it, like {argv[i]} {VALUE_EXAMPLE.get(argv[i], 10)}.")
            return 2
        if argv[i] in VALUED:
            kind = VALUED[argv[i]]
            need = "a whole number" if kind is int else "a number"
            least = 1 if argv[i] in AT_LEAST_ONE else 0
            try:
                below = kind is not str and kind(argv[i + 1]) < least
            except ValueError:
                print(f"Bite: {argv[i]} needs {need}, got {argv[i + 1]!r}.")
                return 2
            if below:
                print(f"Bite: {argv[i]} needs {need} of {least} or more, got {argv[i + 1]!r}.")
                return 2
            i += 2
        elif argv[i] in FLAGS or (argv[i] == "comeback" and i and argv[i - 1] == "--demo"):
            i += 1
        elif folder is None and not argv[i].startswith("-") and Path(argv[i].strip("\"'")).is_dir():
            # The project's folder, so nobody has to cd first: dragging a folder into the window types its path.
            folder = argv.pop(i).strip("\"'")
        elif folder is None and not argv[i].startswith("-") and repo.remote_url(argv[i]):
            # A link to a project on the web, copied from the browser: clone it into a folder of Bite's own first.
            url = repo.remote_url(argv.pop(i))
            print(f"Bite: getting {url} (only the first time takes a while) ...", flush=True)
            got, why = repo.clone(url)
            if got is None:
                print(f"Bite: {why}")
                return 1
            if why:
                print(f"  {why}.")
            print(f"  Its copy is in {got}. Bite runs that project's tests there, so it runs its code on this\n"
                  "  computer: check only projects you'd run yourself. Their tests may need its own setup first\n"
                  "  (pip install -e ., npm install, ...): Bite says so when they fail.", flush=True)
            folder = str(got)
        elif i and argv[i - 1] == "--demo" and not argv[i].startswith("-"):
            print(f"Bite: there's no demo called {argv[i]!r}. Try bite --demo, or bite --demo comeback.")
            return 2
        else:
            raw = argv[i].strip("\"'")
            if folder is None and not argv[i].startswith("-"):
                sub = difflib.get_close_matches(raw, ["live", "ask", "mcp"], n=1)
                said = f" Did you mean bite {sub[0]}?" if sub else ""
                print(f"Bite: there's no folder at {raw}.{said} Check the path, or drag the folder into this window to type it.")
                return 2
            close = difflib.get_close_matches(argv[i], sorted(FLAGS | set(VALUED)), n=1)
            hint = f" Did you mean {close[0]}?" if close else ""
            print(f"Bite: unknown option {argv[i]!r}.{hint} Run bite --help for the options.")
            return 2
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d  # noqa: E731
    ROAST[0] = "--roast" in argv
    QUICK[0] = "--quick" in argv
    VERBOSE[0] = "--verbose" in argv
    KEEP[0] = "--keep-output" in argv
    PART_RUNS[0] = opt("--part-runs", 6)
    JOBS[0] = opt("--jobs", 1)
    shard = re.fullmatch(r"(\d+)/(\d+)", opt("--shard", "1/1"))
    if not shard or not 1 <= int(shard[1]) <= int(shard[2]):
        print(f"Bite: --shard needs which part and how many parts, like --shard 2/5, got {opt('--shard', '')!r}.")
        return 2
    only = [s.strip().lower() for s in opt("--only", "").split(",") if s.strip()]
    if not shutil.which("git"):
        print("Bite: git isn't installed (or isn't on PATH). Install it from https://git-scm.com, "
              "then open a new terminal window.")
        return 1
    if "--demo" in argv:
        return demo(argv)
    root = repo.repo_root(folder or os.getcwd())
    if root is None:
        if folder:
            print(f"Bite: {folder} isn't a project with git history (not inside a git repository), so there's\n"
                  "nothing to check there. Pick the folder you cloned or made with git, the one with your code in it.")
            return 1
        if JSON_RUN[0]:
            print("Bite: not inside a git repository.")
            return 1
        # A first run from wherever the terminal opened (C:\WINDOWS\system32, the home folder): show what Bite
        # does on a made-up project instead of stopping, and say how to point it at a real one.
        print(f"Bite: this folder ({os.getcwd()}) isn't a project with git history (not inside a git repository),\n"
              "so here's Bite's demo on a tiny made-up project instead.\n", flush=True)
        return demo(["--demo"])
    try:
        cfg = repo.load_cfg(root)
    except repo.ConfigError as e:
        print(f"Bite: {e}")
        write_comment(root, [], error=str(e))
        return 1
    covers = extras(root, cfg)
    if not opt("--since", "") and not only and repo.git(root, "rev-parse", "--verify", "-q", "HEAD") is None:
        # A brand-new repository: say so before the test command and runner checks, which would exit 1 on it.
        none = "this repository has no commits yet, so there's nothing to check."
        print(f"Bite: {none} Commit your code and run Bite again.")
        write_comment(root, [], none=none[0].upper() + none[1:])
        return 0
    if not cfg.test_cmd:
        print(f"Bite: no test command found. {NO_TEST_COMMAND}")
        write_comment(root, [], error=f"Bite found no test command. {NO_TEST_COMMAND}")
        return 1
    if not cfg.programs:  # the worker may run the test runner and the project's language, nothing new
        first = cfg.test_cmd.split()[0]
        cfg.programs = sorted({first, "python", "python3", "pytest", "node", "npx", "go", "cargo", "dotnet",
                               "mvn", "mvnw", "mvnw.cmd", "gradle", "gradlew", "gradlew.bat"} - {"npx", "sh"})
    missing = preflight(cfg)
    if missing:
        print(f"Bite: {missing}")
        write_comment(root, [], error=missing)
        return 1
    since = opt("--since", "")
    if since and repo.git(root, "rev-parse", "--verify", "-q", f"{since}^{{commit}}") is None:
        print(f"Bite: --since {since} isn't a commit or branch in this repository.")
        write_comment(root, [], error=f"Bite couldn't find {since} (--since) in this repository.")
        return 1
    t0 = time.time()
    cs = commits(root, opt("--last", 40), since)  # --all is still accepted: every commit is the default now
    seen = len(cs)
    top = cs[0]["sha"] if cs else ""  # the newest commit of all, even one that changed no code
    if only:  # the commits named, wherever they are in the history
        named_commits = commits(root, 0, named=only)
        missing = [name for name in only if not any(c["sha"].startswith(name) for c in named_commits)]
        if missing:
            if len(missing) == 1:
                message = f"Bite: there's no commit {missing[0]} in this repository."
            else:
                message = f"Bite: there are no commits {', '.join(missing)} in this repository."
            print(message + " Check the id with git log --oneline.")
            return 2
        cs = named_commits or cs
    for c in cs:
        files_of(root, c, cfg)
    other = [c for c in cs if c["other_lang"] and not c["code"]]
    cs = [c for c in cs if c["code"]]
    newest = cs[0]["sha"] if cs else ""  # git log lists the newest first
    last = int(opt("--last", 40))
    if since and not only:  # a branch check: the count is what the branch added, not the last 40
        span = f"since {since}" if seen < last else f"in the last {last} since {since}"
        print(f"Bite: {plural(len(cs), 'commit')} changed code {span}.", flush=True)
    elif not only and seen < last and not repo.shallow(root):  # git had fewer commits than asked for
        print(f"Bite: {plural(len(cs), 'commit')} changed code in all {plural(seen, 'commit')}.", flush=True)
    else:
        print(f"Bite: {plural(len(cs), 'commit')} changed code in the last {last}.", flush=True)
    lang = repo.runs_language(cfg.test_cmd)[0]
    if cs and repo.shallow(root):
        print(f"  {repo.SHALLOW}", flush=True)
    if other:
        print(f"  {len(other)} changed only code your tests can't run (they run {lang}), not checked: "
              + ", ".join(c["sha"][:8] for c in other), flush=True)
    if not cs:
        thin = repo.shallow(root)  # --last can't help: the history isn't there
        whole = not since and seen < int(opt("--last", 40))  # git had fewer commits than asked for
        print(f"Nothing to check. {repo.SHALLOW}" if thin else
              f"Nothing to check: that was every commit in this repository ({seen}), and none changed code your "
              f"tests run ({lang}). Make a change with a test, commit it, and run Bite again." if whole else
              "Nothing to check. Try a larger --last.")
        write_comment(root, [], none=f"The code changed here isn't {lang}, and your tests only run {lang}, so they "
                                     "can't notice it." if other else repo.SHALLOW if thin else "")
        return 0
    if only:  # just the commits named (--only), say the ones a check on several machines found gaps in
        cs = [c for c in cs if any(c["sha"].startswith(s) for s in only)]
        print(f"  --only: checking just the {len(cs)} named here" if len(cs) != 1 else "  --only: checking just the one named here",
              flush=True)
        if not cs:
            print("Nothing to check: no commit that changed code starts with " + ", ".join(only) + ".")
            return 0
    n_out = 0
    if covers:  # a change the test command can't reach can't fail a test: that says nothing about the change
        import fnmatch
        out = [c for c in cs if not any(fnmatch.fnmatch(f, g) for f in c["code"] for g in covers)]
        cs = [c for c in cs if c not in out]
        n_out = len(out)
        if out:
            print(f"  {len(out)} outside the tests' reach (test_covers), not checked: "
                  + ", ".join(c["sha"][:8] for c in out), flush=True)
        if not cs:
            print("Nothing the tests can reach. Check test_covers in .bite.ini.")
            write_comment(root, [], none="The code changed here is outside test_covers in .bite.ini, so the tests can't reach it.")
            return 0
    write_tests = "--write-tests" in argv
    free_only = "--free" in argv or write_tests  # --write-tests writes guard tests instead of testing claims
    if not any(c["claims"] for c in cs) and "--any" not in argv:
        cs = [c for c in cs if c["test_code"]]
        print(f"No fix claims found in the last {opt('--last', 40)} commits, so there's nothing to hold them to"
              + (f". Checking the {len(cs)} that added tests: do those tests check the change?" if cs else
                 ", and none of them added tests. To check every change anyway, run:\n    "
                 + " ".join(["bite", *argv, "--any"])), flush=True)
        if not cs:
            write_comment(root, [], none="No commit in this pull request says it fixes something, so there's no claim to check.")
            return 0
        free_only = True  # no claim to turn into a test
    if "--serious" in argv:  # only fix claims about data, money, logins, security, crashes or leaks
        cs = [c for c in cs if c.get("serious")]
        print(f"  {len(cs)} of them claim a fix about data, money, logins, security, crashes or leaks.")
        if not cs:
            print("Nothing serious to check. Run without --serious to test the other claims.")
            write_comment(root, [], none="No commit claims a fix about data, money, logins, security, crashes or leaks.")
            return 0
    cs.sort(key=lambda c: -c["score"])
    pairs = reverts_in_run(cs, root)  # a commit and its exact revert in one pull request net out (issue #339)
    for c in cs:
        if c["sha"] in pairs:
            c["undo"], c["reverts"] = "reverts a commit in this run", pairs[c["sha"]]
    if pairs:
        print(f"  {plural(len(pairs), 'revert')} of a commit this run checks too, not checked: "
              + ", ".join(f"{sha[:8]} (reverts {by[:8]})" for sha, by in pairs.items()), flush=True)
    logf = root / "bite_proof" / "recent_log.json"
    try:  # read before the free pass saves over it
        kept = json.loads(logf.read_text(encoding="utf-8")).get("tried", [])
    except (OSError, ValueError):
        kept = []
    free = [c for c in cs if c["sha"] not in pairs][:opt("--free-checks", 6)]
    part, parts = int(shard[1]), int(shard[2])
    if parts > 1:  # one part of several: every parts-th commit, so slow commits spread across the parts
        free = free[part - 1::parts]
        print(f"  --shard {part}/{parts}: this run checks {len(free)} of them", flush=True)
    print(f"  free check of {len(free)}: each runs the tests with and without the change", flush=True)
    memo = {} if "--again" in argv else remembered(root)
    key, base = checked_key(root, cfg), checked_key(root, cfg, tests=False)
    todo = []
    for c in free:  # a commit checked before with ✅ isn't run again while the answer still holds
        old = memo.get(c["sha"])
        if old and still_holds(root, c, old, key, base, cfg):
            c["undo"], c["caught"], c["remembered"] = old["undo"], old.get("caught", ""), True
        else:
            todo.append(c)
    if len(todo) < len(free):
        print(f"  {plural(len(free) - len(todo), 'commit')} checked before with ✅, and nothing that answer depends on "
              "changed: not run again "
              "(--again runs them anyway)", flush=True)

    def done(c):
        PROGRESS["done"] += 1
        if c["undo"].startswith("unguarded"):
            c["score"] += 2
        elif c["undo"] == "TEST GUARDS NOTHING":
            c["score"] += 3
        print(f"  {c['sha'][:8]} {say(c)[1]:<28} {short(c['subject'])}", flush=True)
        if c.get("why"):  # say what broke, so it's clear whether it's the project or the copy
            print(f"           why: {c['why']}", flush=True)
        if c.get("set_aside"):  # they failed with the change in too, so they couldn't notice it either way
            print(f"           set aside (already failing at this commit): {c['set_aside']}", flush=True)
        if c["undo"].startswith("guarded") and not c.get("remembered"):
            memo[c["sha"]] = {"key": key, "base": base, "today": bool(c.get("today")), "undo": c["undo"],
                              "caught": c.get("caught", "")}
            remember(root, memo)
        save_log(root, kept, cs)
    PROGRESS.update(start=time.monotonic(), done=0, total=len(free))
    for c in free:
        if c.get("remembered"):
            done(c)
    t_free = time.time()
    red = {}  # set once the tests fail before Bite changes anything, on the first commits and on today's code

    def already_red() -> bool:
        """The first 2 commits checked both failed with nothing taken out: do the tests fail on the newest commit
        too? Then every other commit would only say the same (validator.js: 40 checks of a suite whose test
        command skipped a build step), so Bite stops and says so once."""
        if "head" in red:
            return red["head"] is not None
        fails = [c for c in todo if c.get("undo") == "tests fail at this commit"]
        if len(fails) < 2 or len([c for c in todo if c.get("undo")]) != len(fails):
            return False
        print("  the tests failed at the first 2 commits before Bite took anything out: running them on the newest "
              "commit, with nothing changed...", flush=True)
        ok, why = tests_pass_at(root, top or newest, cfg)
        red["head"] = None if ok else why
        return not ok

    if JOBS[0] > 1 and len(todo) > 1:
        from concurrent.futures import ThreadPoolExecutor, as_completed
        print(f"  {min(JOBS[0], len(todo))} at a time (--jobs)", flush=True)
        clash = jobs_clash(bite.tests_cmd(cfg))
        if clash:
            print(f"  {clash}", flush=True)
        with ThreadPoolExecutor(JOBS[0]) as pool:
            futs = {pool.submit(undo_check, root, c, cfg): c for c in todo}
            for f in as_completed(futs):
                if f.cancelled():
                    continue
                futs[f]["undo"] = f.result()
                done(futs[f])
                if already_red():
                    for g in futs:
                        g.cancel()
    else:
        for c in todo:
            c["undo"] = undo_check(root, c, cfg)
            done(c)
            if already_red():
                break
    for c in free:  # a gap whose code a later, noticed commit in this run rewrote: the rewrite is what counts now
        if str(c.get("undo", "")).startswith("unguarded") or c.get("undo") == "TEST GUARDS NOTHING":
            by = rewritten_by(root, c, free)
            if by:
                c["undo"] = f"not flagged: rewritten later by {by[:8]}, and a test notices that"
                # Its line above said no test noticed: say what changed, so the list and the summary agree.
                print(f"  {c['sha'][:8]} ➖ after all, not flagged: {by[:8]} later rewrote this code, and a test "
                      "notices that", flush=True)
    if red.get("head") is not None:
        left = [c for c in todo if not c.get("undo")]
        print(f"\nYour tests already fail before Bite changes anything, on the newest commit too ({red['head']}).\n"
              f"Bite stopped here instead of checking the other {len(left)}: every check would fail the same way. "
              + setup_hint(red["head"])
              + "If they pass on your own computer, Bite may be running them differently: set "
              f"test_command in .bite.ini ({SETUP_LINK}). Bite ran: {bite.tests_cmd(cfg)}", flush=True)
        todo = [c for c in todo if c.get("undo")]
        free = [c for c in free if c.get("undo")]
        for c in free:  # shown as "tests already fail", not as skipped ones a later commit may have fixed
            if c["undo"] == "tests fail at this commit":
                c.update(head=top or newest, head_ok=False, head_why=red["head"])
        if not getattr(cfg, "free_cmd", ""):  # claims run with test_command, which free_test_command may not be
            free_only = True  # no claim can be tested on tests that already fail: nothing to spend on
    PROGRESS["total"] = 0
    tip = slow_tip((time.time() - t_free) / len(todo), len(todo), cfg) if todo else ""
    if tip:
        print(f"  {tip}", flush=True)
    last = next((c for c in free if c["sha"] == newest and c["undo"] == "tests fail at this commit"), None)
    if last and top and top != newest and "head" not in last:  # later commits changed no code, but one may have fixed the tests
        last["head"] = top
        last["head_ok"], last["head_why"] = tests_pass_at(root, top, cfg)
        print(f"  the tests {'pass' if last['head_ok'] else 'fail too'} on the newest commit, {top[:8]}, which changed no code",
              flush=True)
    unsplit = [c for c in free if c.get("parts_skipped")]
    if unsplit:
        noticed_commits = plural(len(unsplit), "noticed commit")
        verb = "wasn't" if len(unsplit) == 1 else "weren't"
        print(f"  {noticed_commits} {verb} checked piece by piece: that check used its "
              f"{opt('--part-runs', 6)} test runs (--part-runs N allows more).", flush=True)
    cs.sort(key=lambda c: -c["score"])
    found, tried = [], []
    before = [] if "--again" in argv else kept  # claims tested on an earlier run aren't paid for again
    done = {r["sha"] for r in before}
    found = [r for r in before if r.get("status") == "FALSE DONE"]
    cs = [c for c in cs if c["sha"] not in done]
    if before:
        print(f"  {len(done)} claims were tested on an earlier run ({len(found)} false); testing the next ones")
    if not free_only:
        budget = opt("--budget", 1.0)
        n = opt("--suspects", 3)
        for c in cs[:n]:
            left = budget - SPENT[0]
            if left < 0.15:
                print("  budget used up")
                break
            print(f"  testing the claim of {c['sha'][:8]} ...", flush=True)
            r = try_claim(root, c, cfg, min(left - 0.05, budget / n + 0.10))
            tried.append(r)
            print(f"    {r['status']}" + (f": {r.get('today')}" if r["status"] == "FALSE DONE" else ""), flush=True)
            save_log(root, before + tried, cs)
            if r["status"] == "FALSE DONE":
                found.append(r)
    found.sort(key=lambda r: (r["today"] != "STILL BROKEN", -r["matters"]))
    print()
    if found:
        top = found[0]
        print(f"FALSE \"DONE\": commit {top['sha'][:8]} said \"{top['subject']}\".")
        print(f"  {top['bug']}")
        print(f"  Today's code: {top['today']}.")
        print("  The test that shows it:\n" + "\n".join("    " + ln for ln in top["fail"].strip().splitlines()[:10]))
        d = write_proof(root, found)
        tried = before + tried
        print(f"\n{len(found)} false \"done\" in {len(tried)} claims tested. Proof and run commands: {d / 'REPORT.md'}")
    elif tried or before:
        tried = before + tried
        print(f"All {len(tried)} claims tested held up: " + "; ".join(f"{r['sha'][:8]} {r['status']}" for r in tried))
    flagged = [c for c in cs if c.get("undo") == "TEST GUARDS NOTHING" or c.get("undo", "").startswith("unguarded")]
    if write_tests and flagged:
        budget, n = opt("--budget", 1.0), opt("--suspects", 3)
        todo = flagged[:n]
        print(f"\nFound {len(flagged)} change{'s' if len(flagged) != 1 else ''} no test noticed. Asking Claude to write the "
              f"missing test for {'it' if len(todo) == 1 else f'{len(todo)} of them'} (a few minutes each, ${budget:.2f} cap "
              "for the whole run):", flush=True)
        for i, c in enumerate(todo, 1):
            left = budget - SPENT[0]
            if left < 0.15:
                print(f"  Budget used up (${SPENT[0]:.2f} of ${budget:.2f}): the rest get no test this run.", flush=True)
                break
            print(f"  {i} of {len(todo)}: {c['sha'][:8]} \"{short(c['subject'])}\"", flush=True)
            with heartbeat():
                c["guard"] = try_guard(root, c, cfg, min(left - 0.05, budget / n + 0.10))
            g = c["guard"]
            print(f"    ✅ Test written ({g.get('test_file', '')}): passes with the change, fails without it."
                  if g["status"] == "WRITTEN" else f"    ✗ No test kept: {g['status']}.", flush=True)
        print(f"  Spent ${SPENT[0]:.2f}.", flush=True)
    back = [c for c in cs if c.get("undo") == "undone since"]
    for c in back + flagged:
        print(f"{say(c)[1]}: {c['sha'][:8]} \"{short(c['subject'])}\": {flat(say(c)[2])[2:].strip()}")
    checked = [c for c in cs if c.get("undo")]
    held = [c for c in checked if c["undo"].startswith(("guarded", "closed since"))]
    if held:  # a newcomer reads "failed" as bad: here it's the result you want
        print("\n✅ means that with the change taken out, a test failed. That's the good result: your tests caught it.")
    rest = len(checked) - len(held) - len(flagged) - len(back)
    parts = [f"{label} {k}" for label, k in (("a test noticed", len(held)), ("no test noticed", len(flagged)),
                                              ("undone by a later commit", len(back)),
                                              ("couldn't be checked or skipped", rest)) if k]  # no "0" noise
    print(f"\nChecked {plural(len(checked), 'commit')}" + (": " + ", ".join(parts) if parts else "")
          + (f"; {n_out} outside the tests' reach" if n_out else "")
          + (f"; {len(other)} in code your tests can't run" if other else "") + ".")
    mw = most_wanted(checked) if len(back + flagged) > 1 else None
    if mw:
        print(f"\nMost wanted: {mw[0]['sha'][:8]} \"{short(mw[0]['subject'])}\": if you write one test today, make it "
              f"this one ({mw[1]}).")
    n, total = score([say(c)[0] for c in checked])
    (proof_dir(root) / "card.svg").unlink(missing_ok=True)  # an old run's card would show the wrong score
    trend = remember_score(root, n, total, repo.git(root, "rev-parse", "HEAD") or "") if total and not since else None
    if total:
        tw = trend_words(n, total, trend)
        write_card(root, n, total, tw[0].upper() + tw[1:] if tw else "")
        score_desc = (
            ("a test noticed the one change" if n == 1 else "no test noticed the one change")
            if total == 1
            else f"a test noticed {n} of the {total} changes"
        )
        print(f"Bite score: {n}/{total} ({score_desc} Bite could check)."
              + (f" {tw[0].upper() + tw[1:]}." if tw else "")
              + (f"\nScore badge for your README: {score_badge(n, total)}" if n < total else ""))
    if bite_proof([say(c)[0] for c in checked], tried):
        if not JSON_RUN[0]:
            print(f"\n{CAT_ASCII}")
        print(f"\nBite-proof. Nice work. Every change Bite checked had a test that noticed it.\n"
              f"Badge for your README: {BADGE}")
    if flagged:
        print(f"Each change no test noticed, with a check you can rerun and a note for your coding AI: {write_free(root, cfg, flagged)}")
    print(f"\nTook {spelled(time.time() - t0)}, spent ${SPENT[0]:.2f}.")
    save_log(root, tried, cs)
    save_missing_tests(root, flagged)
    write_comment(root, cs, newest=newest, tried=tried)
    print(f"One-page report (open it in your browser): {write_html(root, cs, tried, time.time() - t0, trend)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

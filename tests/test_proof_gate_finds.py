"""Bugs Proof Gate found when it replayed old pull requests (scorecard 12-14), each still failing on main.
Every test here was written by Proof Gate's model, checked to fail before the fix, and lightly tidied."""
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "bot"))

import bite  # noqa: E402
import night_fix  # noqa: E402
import night_shift  # noqa: E402
import night_sort  # noqa: E402
import night_suggest  # noqa: E402
import recent  # noqa: E402

PYTEST = ("python" if bite.WINDOWS else "python3") + " -m pytest -q"
SHA = "a" * 40


# ---------------------------------------------------------------- recent.py: pairing a revert with its commit

def test_ambiguous_short_revert_sha_is_not_paired_with_first_match():
    wrong, right = "a" * 7 + "1" * 33, "a" * 7 + "2" * 33
    cs = [{"sha": "b" * 40, "body": "This reverts commit " + "a" * 7 + ".", "code": ["shop.py"]},
          {"sha": wrong, "body": "", "code": ["shop.py"]},
          {"sha": right, "body": "", "code": ["shop.py"]}]
    assert recent.reverts_in_run(cs) == {}


def test_uppercase_revert_target_sha_is_paired():
    cs = [{"sha": "b" * 40, "body": "This reverts commit " + "A" * 40 + ".", "code": ["shop.py"]},
          {"sha": "a" * 40, "body": "", "code": ["shop.py"]}]
    assert recent.reverts_in_run(cs) == {"b" * 40: "a" * 40}


# ---------------------------------------------------------------- bite.py: guessing unittest vs pytest

def _guess(tmp_path, monkeypatch, files):
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(bite, "pytest_installed", lambda py: False)
    return bite.guess_test_command(tmp_path)


UNIT = "import unittest\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n"


def test_a_class_whose_base_only_contains_testcase_is_not_unittest(tmp_path, monkeypatch):
    assert _guess(tmp_path, monkeypatch, {"test_a.py": UNIT + (
        "\nclass NotTestCase:\n    def test_bad(self):\n        assert False\n\n"
        "class TestExtra(NotTestCase):\n    pass\n")}) == PYTEST


def test_a_deep_pytest_named_file_blocks_the_unittest_guess(tmp_path, monkeypatch):
    assert _guess(tmp_path, monkeypatch, {"test_a.py": UNIT,
                                          "sub/deep/feature_test.py": "def test_bad():\n    assert False\n"}) == PYTEST


def test_pytest_files_inside_a_virtualenv_are_not_counted(tmp_path, monkeypatch):
    assert _guess(tmp_path, monkeypatch, {"test_a.py": UNIT,
                                          ".venv/lib/x_test.py": "def test_x():\n    pass\n"}) != PYTEST


def test_import_unittest_comma_pytest_blocks_the_unittest_guess(tmp_path, monkeypatch):
    assert _guess(tmp_path, monkeypatch, {"test_a.py": UNIT.replace("import unittest", "import unittest, pytest")}) \
        == PYTEST


# ---------------------------------------------------------------- night shift: which handoff it reads

def test_an_expired_local_handoff_does_not_hide_the_one_on_the_issue(tmp_path, monkeypatch):
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc).timestamp()
    item = {"repo": "connabyss/bite", "pr": 375, "sha": SHA}

    class IssueGH:
        def pages(self, path, limit=10):
            body = night_shift.HANDOFF_MARK + "\n```json\n" + json.dumps(
                {"until": night_shift.iso(now + 3600), "merge": [item]}) + "\n```"
            return [{"user": {"login": "connabyss"}, "body": body}]

    monkeypatch.setattr(night_shift, "HERE", tmp_path)
    (tmp_path / night_shift.HANDOFF_FILE).write_text(
        json.dumps({"until": night_shift.iso(now - 3600), "merge": [item]}), encoding="utf-8")
    got = night_shift.read_handoff({"night_shift_issue": {"repo": "connabyss/bite", "number": 5}}, lambda r: IssueGH())
    assert got is not None and got["until"] > now


# ---------------------------------------------------------------- night_suggest.apply

def test_a_suggestion_past_the_last_real_line_is_refused():
    assert night_suggest.apply("a\nb\n", [{"start": 3, "end": 3, "text": "c\n"}]) is None
    assert night_suggest.apply("a\nb\n", [{"start": 2, "end": 2, "text": "c\n"}]) == "a\nc\n"


def test_a_blank_line_suggestion_replaces_the_line_instead_of_deleting_it():
    assert night_suggest.apply("a\nb\nc\n", [{"start": 2, "end": 2, "text": "\n"}]) == "a\n\nc\n"
    assert night_suggest.apply("a\nb\nc\n", [{"start": 2, "end": 2, "text": ""}]) == "a\nc\n"


def test_a_suggestion_that_arrives_after_the_first_pass_is_still_applied():
    class Fake:
        def __init__(self):
            self.file, self.head, self.gh, self.comments = "a = 1\nb = []\n", SHA, self, []

        def get(self, path):
            if path.endswith("/pulls/7"):
                return {"state": "open", "user": {"login": "connabyss"}, "base": {"ref": "main"},
                        "head": {"sha": self.head, "ref": "fix", "repo": {"full_name": "connabyss/bite"}}}
            if "/contents/" in path:
                return {"content": base64.b64encode(self.file.encode()).decode(), "sha": "blob1"}
            raise AssertionError(path)

        def pages(self, path, limit=10):
            return self.comments

        def call(self, method, path, data):
            self.file = base64.b64decode(data["content"]).decode()
            old, self.head = self.head, "b" * 40
            return {"commit": {"sha": self.head, "parents": [{"sha": old}]}, "content": {"sha": "blob2"}}

    gh, st = Fake(), {}
    item = {"repo": "connabyss/bite", "pr": 7, "sha": SHA}
    night_suggest.run(lambda r: gh, [item], st, "connabyss", set(), False, print, lambda: False)
    assert st["suggest_done"] == []  # nothing to apply yet: not done
    gh.comments = [{"user": {"login": "coderabbitai[bot]"}, "commit_id": SHA, "path": "x.py", "line": 2,
                    "start_line": None, "body": "```suggestion\nb = set()\n```", "side": "RIGHT"}]
    night_suggest.run(lambda r: gh, [item], st, "connabyss", set(), False, print, lambda: False)
    assert gh.file == "a = 1\nb = set()\n"


# ---------------------------------------------------------------- night_fix / night_sort

def test_an_unattended_suggestion_may_not_edit_the_tests_that_judge_it():
    pr_files = {"bite.py", "tests/test_x.py"}
    assert night_fix.allowed(["tests/test_x.py"], "suggest", pr_files) == "tests/test_x.py"
    assert night_fix.allowed(["bite.py"], "suggest", pr_files) is None


def test_a_fix_the_night_shift_cannot_try_is_held_not_left_as_fix_every_pass():
    from test_night_sort import CFG, GH, NOW, pr

    class RedLint(GH):
        def get(self, path):
            if "/check-runs" in path:
                return {"total_count": 1, "check_runs": [{"name": "ruff lint", "status": "completed",
                                                          "conclusion": "failure"}]}
            return super().get(path)

    st = {}
    night_sort.run(CFG, st, NOW, print, lambda r: RedLint({1: pr(1)}), lambda f, v: None, lambda: False,
                   night_shift.NEVER, "connabyss", lambda r: False)
    board = st["sorted"]["board"][0]
    assert (board["bucket"], board["needs"]) == ("hold", "claude")


def test_the_owner_answering_counts_whatever_the_case_of_the_login():
    review = {"id": 7, "user": {"login": "coderabbitai[bot]"}, "commit_id": "x", "submitted_at": "2026-12-10T23:13:49Z",
              "body": "<li><strong>Fix it.</strong> <!-- cr-comment:v1:abc123 --></li>"}
    later = {"user": {"login": "connabyss"}, "created_at": "2026-12-10T23:20:00Z", "body": "answered"}
    assert night_sort.coderabbit_notes([review], [later], {"Connabyss"}) == []

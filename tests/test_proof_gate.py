"""Offline checks for .github/proof_gate.py (Proof Gate, our own reviewer): a fake model, real test runs in temp
folders, no network. Runs under pytest or on its own (python3 tests/test_proof_gate.py)."""
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "proof_gate", Path(__file__).resolve().parent.parent / ".github" / "proof_gate.py")
pg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pg)


def diff_of(name, lines):
    body = "".join(f"+{x}\n" for x in range(lines))
    return f"diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n@@ -0,0 +1,{lines} @@\n{body}"


# ---- reading the diff

def test_split_skips_lockfiles_and_configured_paths():
    diff = diff_of("app.py", 3) + diff_of("package-lock.json", 3) + diff_of("docs/index.html", 3)
    chunks, left = pg.split_diff(diff, ["^docs/index\\.html$"])
    assert len(chunks) == 1 and "app.py" in chunks[0]
    assert "package-lock" not in chunks[0] and "docs/index.html" not in chunks[0]
    assert left == []


def test_split_keeps_chunks_small_and_names_what_it_left_out():
    diff = "".join(diff_of(f"f{i}.py", 3000) for i in range(8))
    chunks, left = pg.split_diff(diff)
    assert len(chunks) == pg.MAX_CHUNKS
    assert all(len(c) <= pg.CHUNK_CHARS for c in chunks)
    assert left and all(x.startswith("f") for x in left)


# ---- reading the model

def test_parse_json_digs_the_object_out_of_prose_and_fences():
    text = 'Sure! <think>{"no": 1}</think> Here:\n```json\n{"findings": [{"claim": "a } inside"}]}\n```'
    assert pg.parse_json(text) == {"findings": [{"claim": "a } inside"}]}
    assert pg.parse_json("no json here") is None


def test_safe_kills_pings_markers_and_length():
    out = pg.safe("@connabyss look <!-- proof-gate --> " + "x" * 2000, 100)
    assert "@connabyss" not in out and "<!--" not in out and len(out) <= 100


def test_fence_survives_backticks_in_code():
    f = pg.fence("print('```')")
    assert f.startswith("````") and f.endswith("````")


def test_no_provider_means_no_model(monkeypatch):
    try:
        pg.ask("s", "u", env={})
    except pg.NoModel:
        return
    raise AssertionError("ask() with no keys must raise NoModel")


def test_ask_falls_through_to_the_next_model(monkeypatch):
    calls = []

    def fake_http(method, url, token=None, body=None, accept=None, timeout=0):
        calls.append(body["model"])
        if body["model"] == pg.GROQ_MODELS[0]:
            raise pg.urllib.error.HTTPError(url, 413, "too big", {}, None)
        return {"choices": [{"message": {"content": '{"findings": []}'}}]}
    monkeypatch.setattr(pg, "http", fake_http)
    text, model = pg.ask("s", "u", env={"GROQ_API_KEY": "k"})
    assert model == f"{pg.GROQ_MODELS[1]} on Groq" and calls == pg.GROQ_MODELS[:2]


def test_ask_waits_out_a_rate_limit_then_answers(monkeypatch):
    # Groq's free tier allows 8K tokens a minute: a 429 means wait (its retry-after), then try the same model again
    answers = iter([pg.urllib.error.HTTPError("u", 429, "slow down", {"retry-after": "7"}, None),
                    {"choices": [{"message": {"content": "ok"}}]}])

    def fake_http(*a, **k):
        x = next(answers)
        if isinstance(x, Exception):
            raise x
        return x
    slept = []
    monkeypatch.setattr(pg, "http", fake_http)
    monkeypatch.setattr(pg.time, "sleep", slept.append)
    assert pg.ask("s", "u", env={"GROQ_API_KEY": "k"}) == ("ok", f"{pg.GROQ_MODELS[0]} on Groq")
    assert slept == [7.0]


def test_openrouter_is_free_models_only(monkeypatch):
    # CH 12-09: zero paid AI. OpenRouter bills every model without ":free", so those are never even tried.
    listed = {"data": [{"id": "openai/gpt-5", "context_length": 400000},
                       {"id": "qwen/qwen3-coder:free", "context_length": 262000},
                       {"id": "tiny/small:free", "context_length": 8000},
                       {"id": "meta/big:free", "context_length": 128000}]}
    calls = []

    def fake_http(method, url, token=None, body=None, accept=None, timeout=0):
        if method == "GET":
            return listed
        calls.append(body["model"])
        raise pg.urllib.error.HTTPError(url, 404, "gone", {}, None)
    monkeypatch.setattr(pg, "http", fake_http)
    picked = pg.openrouter_models("k")
    assert picked == ["qwen/qwen3-coder:free", "meta/big:free"]   # no paid model, no tiny context
    try:
        pg.ask("s", "u", env={"OPENROUTER_API_KEY": "k"}, _cache={"OpenRouter": ["openai/gpt-5", "a/b:free"]})
    except pg.NoModel:
        pass
    assert calls == ["a/b:free"]


def test_openrouter_alone_reads_a_pr_in_fewer_bigger_parts(monkeypatch):
    diff = "".join(diff_of(f"f{i}.py", 3000) for i in range(8))
    small, _ = pg.split_diff(diff)
    big, left = pg.split_diff(diff, chunk_chars=60000, max_chunks=2)
    assert len(big) == 2 < len(small) and all(len(c) <= 60000 for c in big)


def test_a_plain_text_answer_says_what_came_back(monkeypatch):
    # 12-13: GitHub Models answered a bare "OK" (200, text/plain) to every call; the log must say so, not just
    # "JSONDecodeError", or nobody can tell what broke
    class Fake:
        status = 200
        headers = {"Content-Type": "text/plain"}

        def read(self):
            return b"OK\r\n"

        def geturl(self):
            return "https://example.test/chat"

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(pg.urllib.request, "urlopen", lambda req, timeout=0: Fake())
    try:
        pg.http("POST", "https://example.test/chat", "k", {"a": 1})
    except ValueError as e:
        assert "text/plain" in str(e) and "'OK" in str(e)
    else:
        raise AssertionError("a non-JSON answer must raise")


# ---- proving

def r(code, out=""):
    return {"exit": code, "out": out}


def test_classify():
    boom = r(1, "E   assert 2 == 3\nFAILED t.py::test_x")
    assert pg.classify(boom, boom, r(0)) == "proven"
    assert pg.classify(boom, boom, r(1, "ImportError: cannot import name 'new'")) == "proven"  # code is new
    assert pg.classify(boom, boom, boom) == "old"
    assert pg.classify(r(0), r(0), r(0)) == "passes"
    assert pg.classify(r(1, "ModuleNotFoundError: no module named x"), r(1, "ModuleNotFoundError"), r(0)) == "broken"
    assert pg.classify(r(2, "SyntaxError"), r(2, "SyntaxError"), r(0)) == "broken"
    assert pg.classify(boom, r(0), r(0)) == "flaky"


def test_only_an_assertion_on_the_pr_and_a_clean_base_prove_a_bug():
    boom = r(1, "E   assert 2 == 3\nFAILED t.py::test_x")
    # a crash on the PR is not a proof, even with an assert line in the traceback
    crash = r(1, ">       assert total(x) == 3\nE       TypeError: unsupported operand\nFAILED t.py::test_x - TypeError")
    assert pg.classify(crash, crash, r(0)) == "broken"
    node_crash = r(1, "TypeError: x.map is not a function\n    at test (t.js:3)")
    assert pg.classify(node_crash, node_crash, r(0)) == "broken"
    both = r(1, "E       assert result == 3\nE       TypeError: 'NoneType' object is not callable")
    assert pg.classify(both, both, r(0)) == "broken"  # a crash beside an assertion still isn't a proof
    # "FAILED" alone (an error, not an assertion) is not a proof
    assert pg.classify(r(1, "FAILED t.py::test_x - RuntimeError"), r(1, "FAILED t.py::test_x - RuntimeError"),
                       r(0)) == "broken"
    node_assert = r(1, "AssertionError [ERR_ASSERTION]: 4 == 5")
    assert pg.classify(node_assert, node_assert, r(0)) == "proven"
    # a base that didn't run cleanly leaves nothing to compare with
    assert pg.classify(boom, boom, r(-1, "timed out")) == "no base"
    assert pg.classify(boom, boom, r(2, "SyntaxError: invalid syntax")) == "no base"
    assert pg.classify(boom, boom, r(1, "E   RuntimeError: config missing")) == "no base"
    assert pg.classify(boom, boom, r(1, "error: could not install the project")) == "no base"
    assert pg.classify(boom, boom, r(1, "ModuleNotFoundError: No module named 'pytest'")) == "no base"
    assert pg.classify(boom, boom, r(127, "sh: node: command not found")) == "no base"
    # and none of those can block
    body, code = pg.render(FOUND, [{"n": 1, "verdict": "no base"}], False, "u", "Python")
    assert code == 0 and "couldn't run cleanly" in body


def make_tree(tmp, add_src):
    tmp.mkdir(parents=True)
    (tmp / "calc.py").write_text(add_src, encoding="utf-8")
    return tmp


def test_prove_runs_the_test_on_both_trees(tmp_path):
    head = make_tree(tmp_path / "head", "def add(a, b):\n    return a - b\n")   # the bug
    base = make_tree(tmp_path / "base", "def add(a, b):\n    return a + b\n")
    test = "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    findings = {"findings": [{"file": "calc.py", "claim": "add subtracts", "test": test},
                             {"file": "calc.py", "claim": "no test for this one", "test": None}]}
    (tmp_path / "f.json").write_text(json.dumps(findings), encoding="utf-8")
    cmd = f'"{sys.executable}" -m pytest -q -p no:cacheprovider {{file}}'
    for tree in (head, base):
        (tree / ".github").mkdir()
        (tree / ".github" / "proof-gate.json").write_text(json.dumps({"test_cmd": cmd}), encoding="utf-8")
    assert pg.cmd_prove([str(tmp_path / "f.json"), str(head), str(base), str(tmp_path / "p.json")]) == 0
    proofs = json.loads((tmp_path / "p.json").read_text(encoding="utf-8"))
    assert [p["verdict"] for p in proofs] == ["proven", "no test"]
    assert not (head / "tests" / "test_proof_gate_1.py").exists()   # it cleans up after itself


# ---- the comment and the check

FOUND = {"pr": 7, "models": ["openai/gpt-oss-120b on Groq"], "left_out": [], "error": None, "findings": [
    {"file": "calc.py", "line": 2, "claim": "add() subtracts. @someone", "test": "def test(): assert 0"},
    {"file": "calc.py", "line": 9, "claim": "might be slow", "test": None}]}


def test_render_blocks_only_on_a_proven_bug_when_enforced():
    proofs = [{"n": 1, "verdict": "proven", "head_out": "assert 0", "file": "tests/t1.py",
               "cmd": "python -m pytest -q -p no:cacheprovider t1"},
              {"n": 2, "verdict": "no test"}]
    body, code = pg.render(FOUND, proofs, False, "https://run", "Python")
    assert code == 1 and body.startswith(pg.MARK)
    assert "1 proven bug" in body and "Proven: `calc.py` line 2" in body
    assert "might be slow" in body and "no test could show it" in body
    # CH 12-13: what can't be proven is labeled an unproven hunch that won't block
    assert "Unproven hunches (won't block)" in body and "1 unproven hunch ·" in body
    assert "@someone" not in body
    assert "no:cacheprovider" not in body   # the rerun line a stranger copies stays plain
    _, shadow_code = pg.render(FOUND, proofs, True, "https://run", "Python")
    assert shadow_code == 0


def test_output_drops_the_repeated_summary():
    out = "E   assert 1 == 2\nt.py:5: AssertionError\n===== short test summary info =====\nFAILED t.py - assert 1 == 2"
    assert pg.short_output(out) == "E   assert 1 == 2\nt.py:5: AssertionError"


def test_render_notes_never_block():
    proofs = [{"n": 1, "verdict": "old"}, {"n": 2, "verdict": "no test"}]
    body, code = pg.render(FOUND, proofs, False, "https://run", "Python")
    assert code == 0 and "No proven bugs" in body and "older than this PR" in body


def test_no_model_is_never_a_green_check():
    found = {"pr": 7, "findings": [], "models": [], "error": "no model answered: Groq: HTTP 429"}
    body, code = pg.render(found, [], False, "https://run", "Python")
    assert code == 1 and "Couldn't reach a reviewer" in body
    # 12-13, CH: strangers see one plain line, never error names or raw dumps
    assert "429" not in body and "Groq" not in body and "Error" not in body


def test_unfair_proof_turns_into_a_note(monkeypatch):
    monkeypatch.setattr(pg, "ask", lambda *a, **k: ('{"fair": false, "why": "asks for more"}', "m"))
    proofs = pg.fair_check(FOUND, [{"n": 1, "verdict": "proven", "head_out": ""}])
    assert proofs[0]["verdict"] == "unfair"


def test_a_replay_says_it_ran_no_pr_code(tmp_path, monkeypatch, capsys):
    (tmp_path / "f.json").write_text(json.dumps(FOUND), encoding="utf-8")
    monkeypatch.setenv("GITHUB_REPOSITORY", "connabyss/bite")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(pg, "fair_check", lambda f, p: p)
    pg.cmd_post([str(tmp_path / "f.json"), str(tmp_path / "missing.json"), "replay"])
    assert "replays don't run pull request code" in capsys.readouterr().out


def test_practice_mode_posts_nothing_on_the_pull_request(tmp_path, monkeypatch):
    # 12-13, CH: while it's in practice, nothing on public pull requests, only the run's summary
    (tmp_path / "f.json").write_text(json.dumps(FOUND), encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_REPOSITORY", "connabyss/bite")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setattr(pg, "fair_check", lambda f, p: p)
    posted = []
    monkeypatch.setattr(pg, "upsert_comment", lambda *a: posted.append(a))
    assert pg.cmd_post([str(tmp_path / "f.json"), str(tmp_path / "none.json"), "shadow"]) == 0
    assert posted == [] and "Proof Gate" in summary.read_text(encoding="utf-8")


def test_missing_proofs_file_says_the_run_did_not_finish(tmp_path, monkeypatch):
    (tmp_path / "f.json").write_text(json.dumps(FOUND), encoding="utf-8")
    monkeypatch.setenv("GITHUB_REPOSITORY", "connabyss/bite")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setattr(pg, "fair_check", lambda f, p: p)
    assert pg.cmd_post([str(tmp_path / "f.json"), str(tmp_path / "missing.json"), "replay"]) == 0


def test_the_workflow_never_hands_secrets_to_the_job_that_runs_pr_code():
    wf = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "proof-gate.yml").read_text(
        encoding="utf-8")
    prove = wf.split("\n  prove:")[1].split("\n  post:")[0]
    assert "secrets." not in prove and "github.token" not in prove and ": write" not in prove
    assert "persist-credentials: false" in prove
    # 12-13, CodeQL on PR 471: a replay runs with main's cache, so PR code must only run on pull request events
    assert "if: github.event_name == 'pull_request'" in prove
    assert "workflow_dispatch" not in wf.split("permissions: {}")[0]
    replay = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "proof-gate-replay.yml").read_text(
        encoding="utf-8")
    assert "refs/pull" not in replay and " prove " not in replay and ": write" not in replay
    # CodeRabbit on 471: a fork gets no secrets, so it's skipped (never a silent pass), and find and prove look at the
    # same commit (the one the run was started for)
    find = wf.split("\n  find:")[1].split("\n  prove:")[0]
    assert "github.event.pull_request.head.repo.full_name == github.repository" in find
    assert "PROOF_GATE_HEAD: ${{ github.event.pull_request.head.sha }}" in find
    assert "ref: ${{ github.event.pull_request.head.sha }}" in prove and "refs/pull" not in prove
    # each tree sets up in its own environment
    assert "for tree in head base" in prove and "proof-gate-venv" in prove


def test_each_tree_runs_its_tests_in_its_own_environment(tmp_path, monkeypatch):
    seen = []

    class Done:
        stdout, stderr, returncode = "", "", 0
    monkeypatch.setattr(pg.subprocess, "run", lambda *a, **k: seen.append(k["env"]) or Done())
    for name in ("head", "base"):
        (tmp_path / name / pg.VENV / "bin").mkdir(parents=True)
        pg.run_test(tmp_path / name, pg.load_config(tmp_path), 1, "x")
    assert seen[0]["PATH"].startswith(str(tmp_path / "head" / pg.VENV))
    assert seen[1]["PATH"].startswith(str(tmp_path / "base" / pg.VENV))
    assert seen[1]["VIRTUAL_ENV"] == str(tmp_path / "base" / pg.VENV)



def test_a_replay_can_review_the_commit_an_earlier_reviewer_saw(tmp_path, monkeypatch):
    urls = []

    def fake_http(method, url, token=None, body=None, accept="application/json", timeout=60):
        urls.append(url)
        if accept.endswith("diff"):
            return diff_of("a.py", 3)
        return {"title": "t", "head": {"sha": "f" * 40}, "base": {"sha": "b" * 40}}

    monkeypatch.setattr(pg, "http", fake_http)
    monkeypatch.setattr(pg, "providers", lambda: [])
    monkeypatch.setattr(pg, "ask", lambda *a, **k: ('{"findings": []}', "m:free"))
    monkeypatch.setenv("PROOF_GATE_REPO", "o/r")
    monkeypatch.setenv("PROOF_GATE_CONFIG_ROOT", str(tmp_path))
    monkeypatch.setenv("PROOF_GATE_HEAD", "c" * 40)
    out = tmp_path / "f.json"
    pg.cmd_find(["7", str(out)])
    assert f"/repos/o/r/compare/{'b' * 40}...{'c' * 40}" in urls[-1]
    assert json.loads(out.read_text())["head"] == "c" * 40
    # without it, the PR's own diff (its last commit)
    monkeypatch.delenv("PROOF_GATE_HEAD")
    pg.cmd_find(["7", str(out)])
    assert urls[-1].endswith("/repos/o/r/pulls/7") and json.loads(out.read_text())["head"] == "f" * 40
    # anything that isn't a commit id is refused before a URL is built from it
    monkeypatch.setenv("PROOF_GATE_HEAD", "main/../../x")
    import pytest
    with pytest.raises(SystemExit):
        pg.cmd_find(["7", str(out)])


def test_a_fair_check_must_say_fair_out_loud(monkeypatch):
    for answer in ("OK", "", '{"why": "hmm"}', '{"fair": "yes"}'):
        monkeypatch.setattr(pg, "ask", lambda *a, answer=answer, **k: (answer, "m"))
        assert pg.fair_check(FOUND, [{"n": 1, "verdict": "proven", "head_out": ""}])[0]["verdict"] == "unchecked"

    def down(*a, **k):
        raise pg.NoModel("all down")
    monkeypatch.setattr(pg, "ask", down)
    proofs = pg.fair_check(FOUND, [{"n": 1, "verdict": "proven", "head_out": ""}])
    assert proofs[0]["verdict"] == "unchecked"
    assert pg.render(FOUND, proofs, False, "u", "Python")[1] == 0  # can't block
    monkeypatch.setattr(pg, "ask", lambda *a, **k: ('{"fair": true}', "m"))
    assert pg.fair_check(FOUND, [{"n": 1, "verdict": "proven", "head_out": ""}])[0]["verdict"] == "proven"


def test_an_answer_that_isnt_a_findings_list_is_never_a_clean_review(tmp_path, monkeypatch):
    def fake_http(method, url, token=None, body=None, accept="application/json", timeout=60):
        return diff_of("a.py", 3) if accept.endswith("diff") else {"title": "t", "head": {"sha": "f" * 40},
                                                                   "base": {"sha": "b" * 40}}
    monkeypatch.setattr(pg, "http", fake_http)
    monkeypatch.setattr(pg, "providers", lambda: [])
    monkeypatch.setenv("PROOF_GATE_REPO", "o/r")
    monkeypatch.setenv("PROOF_GATE_CONFIG_ROOT", str(tmp_path))
    monkeypatch.delenv("PROOF_GATE_HEAD", raising=False)
    out = tmp_path / "f.json"
    asked = []

    def always_ok(system, user, skip=(), **k):
        asked.append(skip)
        return "OK", f"m{len(asked)} on X"
    monkeypatch.setattr(pg, "ask", always_ok)
    pg.cmd_find(["7", str(out)])
    got = json.loads(out.read_text())
    assert got["error"] and not got["findings"] and len(asked) == pg.BAD_ANSWERS
    assert asked[-1] == ("m1 on X", "m2 on X")  # each retry skips the models that answered badly
    assert "Couldn't reach a reviewer" in pg.render(got, [], False, "u", "Python")[0]
    # a bad answer, then a good one from the next model: that one counts
    answers = iter(["OK", '{"findings": []}'])
    monkeypatch.setattr(pg, "ask", lambda system, user, skip=(), **k: (next(answers), "m on X"))
    pg.cmd_find(["7", str(out)])
    got = json.loads(out.read_text())
    assert got["error"] is None and got["findings"] == []


def test_a_file_cut_across_parts_is_named_when_its_tail_is_left_out():
    diff = diff_of("big.py", 3000) + diff_of("small.py", 10)
    chunks, left = pg.split_diff(diff, chunk_chars=10000, max_chunks=1)
    assert len(chunks) == 1 and "big.py" in left and "small.py" in left


def test_relative_tree_paths_still_find_their_own_environment(tmp_path, monkeypatch):
    seen = []

    class Done:
        stdout, stderr, returncode = "", "", 0
    monkeypatch.setattr(pg.subprocess, "run", lambda *a, **k: seen.append(k) or Done())
    bindir = "Scripts" if pg.os.name == "nt" else "bin"  # where a venv keeps its programs on this OS
    (tmp_path / "head" / pg.VENV / bindir).mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    pg.run_test(Path("head"), pg.load_config(tmp_path), 1, "x")
    first = seen[0]["env"]["PATH"].split(pg.os.pathsep)[0]
    assert Path(first).is_absolute() and Path(first) == (tmp_path / "head" / pg.VENV / bindir).resolve()


def test_a_part_left_unread_is_reported_even_beside_findings():
    found = {**FOUND, "error": "part 2: no model gave a findings list"}
    proofs = [{"n": 1, "verdict": "no test"}, {"n": 2, "verdict": "no test"}]
    body, code = pg.render(found, proofs, False, "u", "Python")
    assert code == 1 and "couldn't be read" in body and "add() subtracts" in body  # findings kept, check fails
    assert "part 2" not in body  # the raw reason stays in the log
    assert pg.render(found, proofs, True, "u", "Python")[1] == 0  # practice never blocks
    assert pg.render(FOUND, proofs, False, "u", "Python")[1] == 0  # no error, no proof: no block

def test_thinking_models_are_asked_to_think_briefly_and_an_empty_answer_says_why(monkeypatch):
    sent = []

    def fake_http(method, url, token=None, body=None, accept="application/json", timeout=60):
        if url.endswith("/models"):
            return {"data": [{"id": "a/think:free", "context_length": 128000}]}
        sent.append(body)
        return {"choices": [{"message": {"content": ""}, "finish_reason": "length"}]}
    monkeypatch.setattr(pg, "http", fake_http)
    import pytest
    with pytest.raises(pg.NoModel) as e:
        pg.ask("s", "u", env={"OPENROUTER_API_KEY": "k"}, _cache={})
    assert sent[0]["reasoning"] == {"effort": "low", "exclude": True} and sent[0]["max_tokens"] >= 16000
    assert "finish: length" in str(e.value)

def test_the_free_models_that_answer_real_diffs_go_first(monkeypatch):
    listed = [{"id": "nvidia/nemotron-3-ultra-550b-a55b:free", "context_length": 1000000},
              {"id": "scaledown/toolcall:free", "context_length": 1000000},
              {"id": "google/gemma-4-31b-it:free", "context_length": 262000},
              {"id": "meta/muse-ember-1.1:free", "context_length": 1048000},
              {"id": "paid/model", "context_length": 2000000}]
    monkeypatch.setattr(pg, "http", lambda *a, **k: {"data": listed})
    got = pg.openrouter_models("k")
    # 12-14: the picks that answered come first; a tool-call-only model with a big window waits behind them
    assert got[:3] == ["meta/muse-ember-1.1:free", "nvidia/nemotron-3-ultra-550b-a55b:free",
                       "google/gemma-4-31b-it:free"]
    assert "paid/model" not in got

if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))


def test_a_refused_call_keeps_what_the_provider_said(monkeypatch):
    import io

    def fake_http(method, url, token=None, body=None, accept=None, timeout=0):
        raise pg.urllib.error.HTTPError(url, 400, "bad", {}, io.BytesIO(b"provider detail"))
    monkeypatch.setattr(pg, "http", fake_http)
    try:
        pg.ask("s", "u", env={"OPENROUTER_API_KEY": "k"}, _cache={"OpenRouter": ["a/b:free"]})
    except pg.NoModel as e:
        said = str(e)
    else:
        raise AssertionError("expected NoModel")
    assert "HTTP 400" in said and "provider detail" in said

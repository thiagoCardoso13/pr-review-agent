import json
from pathlib import Path

import pytest

from prreview import bench
from prreview.diff import parse
from prreview.review import Comment, ReviewError, review, sanitize, validate

DIFF = """--- a/app.py
+++ b/app.py
@@ -1,3 +1,3 @@
 import os
-x = 1
+x = 2
 y = 3
"""
CASES = Path(__file__).parent.parent / "bench" / "cases.json"


def answer(*comments):
    return json.dumps({"comments": list(comments)})


def comment(line=2, path="app.py", message="bug", severity="high"):
    return {"path": path, "line": line, "message": message, "severity": severity}


def test_parse_numbers_new_lines():
    (file,) = parse(DIFF)
    assert file.path == "app.py"
    assert file.added == {2}
    assert file.commentable == {1, 2, 3}


def test_parse_keeps_added_line_that_looks_like_a_header():
    (file,) = parse("--- a/q.sql\n+++ b/q.sql\n@@ -0,0 +1 @@\n+++ not a header\n")
    assert file.lines == [(1, "+", "++ not a header")]


def test_deleted_file_is_ignored():
    assert parse("--- a/x\n+++ /dev/null\n@@ -1 +0,0 @@\n-gone\n") == []


def test_validate_drops_invented_locations_and_duplicates():
    got = validate(
        answer(comment(), comment(), comment(line=99), comment(path="no.py"), comment(line=True)),
        parse(DIFF),
    )
    assert got == [Comment("app.py", 2, "high", "bug")]


def test_validate_accepts_fenced_json_and_rejects_prose():
    assert validate(f"```json\n{answer()}\n```", parse(DIFF)) == []
    with pytest.raises(ReviewError):
        validate("looks good to me", parse(DIFF))


def test_sanitize_blocks_mentions_html_and_images():
    out = sanitize("@someone <img src=x> ![a](http://evil)")
    assert "@someone" not in out and "<img" not in out and "![" not in out


def test_verify_strategy_filters_comments():
    replies = iter([answer(comment(line=1), comment(line=2)), '{"keep": [1]}'])
    got = review(DIFF, lambda _: next(replies), "verify")
    assert [c.line for c in got] == [2]


def test_no_added_lines_means_no_model_call():
    assert review("", lambda _: pytest.fail("called")) == []


def test_benchmark_cases_are_well_formed():
    cases = bench.load(CASES)
    assert len({c.id for c in cases}) == len(cases) == 30
    assert sum(c.bug_line is not None for c in cases) == 20
    for case in cases:
        (file,) = parse(case.diff)
        assert case.bug_line is None or case.bug_line in file.commentable, case.id


def test_score_excludes_errors():
    bug = bench.Case("a", "", "app.py", 2)
    clean = bench.Case("b", "", "app.py", None)
    got = bench.score(
        [(bug, [Comment("app.py", 3, "low", "m")]), (clean, [Comment("app.py", 1, "low", "m")]), (bug, None)]
    )
    assert (got["caught"], got["bugs"], got["errors"]) == (1, 1, 1)
    assert got["precision"] == 0.5 and got["noise_per_clean"] == 1


def test_wilson_stays_in_range():
    low, high = bench.wilson(20, 20)
    assert 0.8 < low < 1 and high == pytest.approx(1)

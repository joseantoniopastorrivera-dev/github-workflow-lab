import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import review_stats  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "search_page.json"


@pytest.fixture
def records():
    nodes = json.loads(FIXTURE.read_text(encoding="utf-8"))["data"]["search"]["nodes"]
    return [review_stats.pr_record(node) for node in nodes]


@pytest.mark.parametrize("line, expected", [
    ("Nit: rename it", ["Nit"]),
    ("- **Required:** add a test", ["Required"]),
    ("**Critical**: broken", ["Critical"]),
    ("* praise: nice", ["praise"]),
    ("+ Nit: plus bullet", ["Nit"]),
    ("1. **Required:** numbered", ["Required"]),
    ("12) Optional: numbered with parenthesis", ["Optional"]),
    ("fyi: lower case still counts", ["FYI"]),
    ("A Nit: in the middle", []),
    ("Nitpick without a colon", []),
])
def test_find_labels(line, expected):
    assert review_stats.find_labels(line) == expected


def test_pr_record_counts_reviews_threads_and_comments(records):
    first = records[0]
    assert first["counts"] == {"Required": 1, "Nit": 1, "praise": 1, "Critical": 1, "FYI": 1}
    assert first["month"] == "2026-11"
    assert first["hours_to_merge"] == 6.0


def test_summary_tables_and_blocking_list(records):
    report = review_stats.summary(records)
    assert "- Merged pull requests: 3" in report
    assert "- Pull requests with a published review: 2" in report
    assert "- Median time to merge: 6.0 hours" in report
    assert "| java-programming | 1 | 1 | 0 | 1 | 1 | 1 | 5 |" in report
    assert "| 2026-12 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |" in report
    assert "java-programming#7" in report
    assert "github-workflow-lab#3" not in report.split("blocking findings")[1]


def test_summary_without_reviews(records):
    report = review_stats.summary([records[2]])
    assert "No review findings yet" in report


def test_write_csv(records):
    out = io.StringIO()
    review_stats.write_csv(records, out)
    rows = out.getvalue().splitlines()
    assert rows[0] == "repo,number,month,hours_to_merge,Critical,Required,Optional,Nit,FYI,praise"
    assert rows[1] == "java-programming,7,2026-11,6.0,1,1,0,1,1,1"
    assert len(rows) == 4

"""Count code review findings by severity label across your merged pull requests.

Reads every merged pull request you authored (through `gh api graphql`), finds
the lines that start with a severity label and prints a Markdown summary, or
one CSV row per pull request with --csv.
"""

import argparse
import csv
import json
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime

LABELS = ["Critical", "Required", "Optional", "Nit", "FYI", "praise"]
BLOCKING = {"Critical", "Required"}

# A finding is a line that starts with a label, optionally after a list bullet
# or number and optionally in bold: "Nit: x", "- **Required:** x",
# "1. **Critical**: x".
LABEL_RE = re.compile(
    r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?(?:\*\*)?(" + "|".join(LABELS) + r")(?::\*\*|\*\*:|:)",
    re.IGNORECASE,
)
CANONICAL = {label.lower(): label for label in LABELS}
SEARCH_LIMIT = 1000

QUERY = """
query($q: String!, $after: String) {
  search(query: $q, type: ISSUE, first: 50, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes {
      ... on PullRequest {
        number
        title
        url
        createdAt
        mergedAt
        repository { name }
        reviews(first: 100) { totalCount nodes { body } }
        reviewThreads(first: 100) { totalCount nodes { comments(first: 1) { nodes { body } } } }
        comments(first: 100) { totalCount nodes { body } }
      }
    }
  }
}
"""


def find_labels(text):
    """Return the label of every line in text that starts with one."""
    found = []
    for line in text.splitlines():
        match = LABEL_RE.match(line)
        if match:
            found.append(CANONICAL[match.group(1).lower()])
    return found


def pr_bodies(node):
    """Yield every review, inline finding and conversation comment body of a PR.

    Only the first comment of each inline thread is a finding: later ones are
    replies such as "FYI: fixed in abc123" and are skipped.
    """
    for review in node["reviews"]["nodes"]:
        yield review["body"]
    for thread in node["reviewThreads"]["nodes"]:
        for comment in thread["comments"]["nodes"][:1]:
            yield comment["body"]
    for comment in node["comments"]["nodes"]:
        yield comment["body"]


def truncated(node):
    """Return the connections of a PR that hold more items than were fetched."""
    return [name for name in ("reviews", "reviewThreads", "comments")
            if node[name]["totalCount"] > len(node[name]["nodes"])]


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def pr_record(node):
    """Turn one GraphQL pull request node into a flat record with label counts."""
    counts = Counter()
    for body in pr_bodies(node):
        counts.update(find_labels(body))
    created, merged = parse_time(node["createdAt"]), parse_time(node["mergedAt"])
    return {
        "repo": node["repository"]["name"],
        "number": node["number"],
        "title": node["title"],
        "url": node["url"],
        "month": merged.strftime("%Y-%m"),
        "hours_to_merge": round((merged - created).total_seconds() / 3600, 1),
        "counts": counts,
    }


def warn(message):
    print(f"warning: {message}", file=sys.stderr)


def fetch_nodes(search):
    """Yield every pull request node of the search, page by page."""
    after = None
    while True:
        cmd = ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"q={search}"]
        if after:
            cmd += ["-f", f"after={after}"]
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True).stdout
        except subprocess.CalledProcessError as err:
            sys.exit(f"gh failed: {err.stderr.strip()}")
        result = json.loads(out)["data"]["search"]
        if after is None and result["issueCount"] > SEARCH_LIMIT:
            warn(f"{result['issueCount']} pull requests match, but search returns only {SEARCH_LIMIT}")
        yield from result["nodes"]
        if not result["pageInfo"]["hasNextPage"]:
            return
        after = result["pageInfo"]["endCursor"]


def table(title, rows):
    """Render label counts grouped by key as a Markdown table."""
    lines = [f"| {title} | " + " | ".join(LABELS) + " | Total |",
             "| --- |" + " ---: |" * (len(LABELS) + 1)]
    for key in sorted(rows):
        counts = rows[key]
        cells = [str(counts[label]) for label in LABELS]
        lines.append(f"| {key} | " + " | ".join(cells) + f" | {sum(counts.values())} |")
    return "\n".join(lines)


def summary(records):
    """Build the Markdown report from the pull request records."""
    reviewed = [r for r in records if r["counts"]]
    by_repo, by_month = defaultdict(Counter), defaultdict(Counter)
    for r in reviewed:
        by_repo[r["repo"]].update(r["counts"])
        by_month[r["month"]].update(r["counts"])
    hours = [r["hours_to_merge"] for r in records]
    median = statistics.median(hours) if hours else 0

    out = ["# Code review statistics", "",
           f"- Merged pull requests: {len(records)}",
           f"- Pull requests with a published review: {len(reviewed)}",
           f"- Median time to merge: {median} hours", ""]
    if not reviewed:
        out.append("No review findings yet: publish reviews on the pull request to count them.")
        return "\n".join(out) + "\n"
    out += ["## Findings by repository", "", table("Repository", by_repo), "",
            "## Findings by month", "", table("Month", by_month), "",
            "## Pull requests with blocking findings", ""]
    blocking = [r for r in reviewed if any(r["counts"][label] for label in BLOCKING)]
    for r in blocking:
        detail = ", ".join(f"{r['counts'][label]} {label}" for label in LABELS if r["counts"][label])
        out.append(f"- [{r['repo']}#{r['number']}]({r['url']}) {r['title']}: {detail}")
    if not blocking:
        out.append("None.")
    return "\n".join(out) + "\n"


def write_csv(records, stream):
    """Write one CSV row per pull request with its label counts."""
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["repo", "number", "month", "hours_to_merge", *LABELS])
    for r in records:
        writer.writerow([r["repo"], r["number"], r["month"], r["hours_to_merge"],
                         *(r["counts"][label] for label in LABELS)])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", action="store_true", help="print one CSV row per pull request")
    args = parser.parse_args(argv)

    records = []
    for node in fetch_nodes("author:@me is:pr is:merged"):
        for name in truncated(node):
            warn(f"{node['repository']['name']}#{node['number']} has more {name} than were read")
        records.append(pr_record(node))
    sys.stdout.reconfigure(encoding="utf-8")
    if args.csv:
        write_csv(records, sys.stdout)
    else:
        sys.stdout.write(summary(records))


if __name__ == "__main__":
    main()

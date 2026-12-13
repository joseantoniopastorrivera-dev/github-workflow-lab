<p align="center">
  <img src="docs/assets/header.svg" alt="GitHub Workflow Lab: branches, pull requests and CI with git and gh" width="100%">
</p>

<p align="center"><b>A lab for practising branches, issues, pull requests and CI with <code>git</code> and the <code>gh</code> CLI.</b></p>

```text
   BRANCH        COMMIT          PR             CI            MERGE
 +-------+     +-------+     +-------+     +-------+     +----------+
 | from  | --> | ~100  | --> | clear | --> |  all  | --> | Merge #N |
 | main  |     | lines |     | body  |     | green |     | + delete |
 +-------+     +-------+     +-------+     +-------+     +----------+
```

---

## Getting started

```powershell
gh repo clone joseantoniopastorrivera-dev/github-workflow-lab
cd github-workflow-lab
```

Every command used in the workflow is listed in the [git and gh cheat sheet](docs/chuleta-git-gh.md).

Run the same checks as CI before you push:

```powershell
pip install pytest
python -m pytest -q
npx markdownlint-cli2 "**/*.md"
```

---

## Workflow

| Step | What happens | Key principle |
| --- | --- | --- |
| Branch | Create a branch from `main`, hyphenated and without slashes: `docs-readme-showcase` | One change per branch |
| Commit | Small conventional commits in English: `docs(readme): add the header image` | About 100 lines per commit |
| Pull request | `gh pr create --fill --base main`, or `--title` and `--body-file` when the body needs the template's sections: what changes, why, how it was tested, out of scope and before merging | The body is the review guide |
| CI | `gh pr checks <n> --watch --fail-fast` | Merge only when every check passes |
| Merge | Merge commit with a custom subject, then delete the branch | History readable from `git log --oneline` |

<details>
<summary><b>Merge command</b></summary>

```powershell
gh pr merge <n> --merge --delete-branch --subject "Merge #<n>: <summary>" --body "<pull request title>"
git switch main
git pull
```

`--merge` keeps every commit in the history. Squash and `--auto` are never used.

</details>

---

## Code review

Every review comment starts with its severity:

| Label | Meaning | Blocks the merge |
| --- | --- | --- |
| **Critical:** | Something is broken: a bug, lost data, a committed secret | Yes |
| **Required:** | Must change before merging, even if nothing breaks | Yes |
| **Optional:** | A suggested improvement; the author decides | No |
| **Nit:** | A minor style detail | No |
| **FYI:** | Information only | No |
| **praise:** | Something done well that is worth repeating | No |

Publish every review on its pull request before merging, either inline with `/code-review --comment <n>` or as one summary comment with one finding per line. Open every comment with one of the labels above: the script ignores other prefixes, such as the `Important:` that `/code-review` writes by default. `scripts/review_stats.py` counts the labels of every merged pull request you authored:

```powershell
python scripts/review_stats.py        # Markdown report by repository and month
python scripts/review_stats.py --csv  # one row per pull request
```

The script needs only Python 3 and a signed-in `gh`. It reads reviews, inline comments and conversation comments, and counts a line when it starts with a label, with or without a bullet or bold.

---

## Repository layout

<details>
<summary><b>Files and folders</b></summary>

| Path | Purpose |
| --- | --- |
| `docs/chuleta-git-gh.md` | git and gh cheat sheet used in the lab |
| `docs/assets/header.svg` | README header image |
| `scripts/review_stats.py` | Code review statistics by severity label |
| `tests/` | pytest suite for the statistics script |
| `tests/fixtures/` | Sample `gh` search response for the tests |
| `.github/ISSUE_TEMPLATE/` | Bug report form; blank issues stay enabled |
| `.github/pull_request_template.md` | Pull request body sections |
| `.github/workflows/markdown-lint.yml` | Markdown lint on every pull request and push to `main` |
| `.github/workflows/tests.yml` | pytest on every pull request and push to `main` |
| `.markdownlint.jsonc` | Lint rules |
| `CLAUDE.md` | Working rules for Claude Code sessions |
| `.gitignore` | Files that are never committed |
| `LICENSE` | MIT licence |

</details>

---

## Maintainer

| | Name | GitHub | Role |
| --- | --- | --- | --- |
| <img src="https://github.com/joseantoniopastorrivera-dev.png?size=120" width="60" height="60" alt="José Antonio Pastor Rivera"> | **José Antonio Pastor Rivera** | [@joseantoniopastorrivera-dev](https://github.com/joseantoniopastorrivera-dev) | Creator |

---

## License

MIT. See [LICENSE](LICENSE).

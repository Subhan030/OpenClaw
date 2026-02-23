---
name: github
description: >
  Interact with GitHub repositories. List open pull requests, view issues,
  check CI/CD workflow status, create new issues, and browse your repos.
  Use when the user says things like "show my open PRs", "list issues",
  "what's the CI status", or "create a GitHub issue for X".
metadata: {"openclaw": {"requires": {"bins": ["gh"]}, "emoji": "", "user-invocable": true}}
---

## GitHub Skill

Uses the `gh` CLI (GitHub CLI) to interact with GitHub. Must be installed and authenticated.

### Setup
```bash
brew install gh
gh auth login
```

### Available functions (in `github_skill.py`)

| Function | Args | Returns |
|---|---|---|
| `list_prs(repo, state)` | repo (optional), state="open" | List of PR dicts |
| `get_pr(number, repo)` | number required | PR detail dict |
| `list_issues(repo, state)` | repo (optional), state="open" | List of issue dicts |
| `create_issue(title, body, repo)` | title required | `{url, title}` |
| `get_workflow_status(repo, limit)` | repo (optional), limit=5 | List of CI run dicts |
| `get_repo_info(repo)` | repo (optional) | Repo metadata dict |
| `list_repos()` | — | List of your repos |

### Environment variables
| Var | Description |
|---|---|
| `GITHUB_DEFAULT_REPO` | Default `owner/repo` (e.g. `subhankumarrai/myapp`) |

### Example interactions
```
claw "show my open PRs"
claw "list issues in subhankumarrai/myapp"
claw "what's the CI status?"
claw "create a github issue: fix login bug"
claw "list my repos"
```

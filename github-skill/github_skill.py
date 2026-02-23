import subprocess
import json
import os

GITHUB_DEFAULT_REPO = os.getenv("GITHUB_DEFAULT_REPO", "")


def _gh(*args, repo=None):
    cmd = ["gh"] + list(args)
    if repo:
        cmd += ["--repo", repo]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        output = result.stdout.strip()
        if not output:
            return {}
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            return output
    except subprocess.CalledProcessError as e:
        error = e.stderr.strip()
        if "not found" in error.lower():
            raise RuntimeError("GitHub CLI (gh) is not installed. Run: brew install gh && gh auth login")
        raise RuntimeError(f"gh CLI error: {error}")


def _repo(repo=None):
    return repo or GITHUB_DEFAULT_REPO or None


def list_prs(repo=None, state="open"):
    data = _gh("pr", "list", "--state", state, "--json", "number,title,author,url,createdAt", repo=_repo(repo))
    return data if isinstance(data, list) else []


def get_pr(number, repo=None):
    return _gh("pr", "view", str(number), "--json", "number,title,body,author,url,state,reviews", repo=_repo(repo))


def list_issues(repo=None, state="open"):
    data = _gh("issue", "list", "--state", state, "--json", "number,title,author,url,createdAt,labels", repo=_repo(repo))
    return data if isinstance(data, list) else []


def create_issue(title, body="", repo=None):
    args = ["issue", "create", "--title", title, "--body", body or ""]
    if _repo(repo):
        args += ["--repo", _repo(repo)]
    result = _gh(*args)
    return {"url": result if isinstance(result, str) else result.get("url", ""), "title": title}


def get_workflow_status(repo=None, limit=5):
    data = _gh("run", "list", "--limit", str(limit), "--json", "workflowName,status,conclusion,url,createdAt", repo=_repo(repo))
    return data if isinstance(data, list) else []


def get_repo_info(repo=None):
    return _gh("repo", "view", "--json", "name,description,stargazerCount,forkCount,primaryLanguage,url", repo=_repo(repo))


def list_repos():
    data = _gh("repo", "list", "--json", "name,description,url,isPrivate", "--limit", "20")
    return data if isinstance(data, list) else []

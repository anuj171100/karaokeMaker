#!/usr/bin/env python3
"""Apply branch protection rules from .github/settings.xml to GitHub."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = REPO_ROOT / ".github" / "settings.xml"
GITHUB_API = "https://api.github.com"


def _text(parent: ET.Element, tag: str, default: str = "false") -> str:
    node = parent.find(tag)
    if node is None or node.text is None:
        return default
    return node.text.strip()


def _as_bool(value: str) -> bool:
    return value.lower() in {"1", "true", "yes"}


def _as_int(value: str) -> int:
    return int(value)


def load_branch_rules(settings_path: Path) -> list[dict]:
    tree = ET.parse(settings_path)
    root = tree.getroot()
    rules: list[dict] = []

    for branch in root.findall("./branch-protection/branch"):
        name = branch.get("name")
        if not name:
            continue

        reviews = branch.find("pull-request-reviews")
        if reviews is None:
            raise ValueError(f"Branch '{name}' is missing <pull-request-reviews>.")

        rules.append(
            {
                "name": name,
                "require_pull_request": _as_bool(
                    _text(branch, "require-pull-request-before-merge")
                ),
                "required_approving_review_count": _as_int(
                    _text(reviews, "required-approving-review-count", "1")
                ),
                "require_last_push_approval": _as_bool(
                    _text(reviews, "require-last-push-approval")
                ),
                "dismiss_stale_reviews": _as_bool(
                    _text(reviews, "dismiss-stale-reviews")
                ),
                "enforce_admins": _as_bool(_text(branch, "enforce-admins")),
                "allow_force_pushes": _as_bool(_text(branch, "allow-force-pushes")),
                "allow_deletions": _as_bool(_text(branch, "allow-deletions")),
            }
        )

    if not rules:
        raise ValueError(f"No branch rules found in {settings_path}.")

    return rules


def build_protection_payload(rule: dict) -> dict:
    if not rule["require_pull_request"]:
        raise ValueError(
            f"Branch '{rule['name']}' must require pull requests before merge."
        )

    return {
        "required_status_checks": None,
        "enforce_admins": rule["enforce_admins"],
        "required_pull_request_reviews": {
            "dismiss_stale_reviews": rule["dismiss_stale_reviews"],
            "require_code_owner_reviews": False,
            "required_approving_review_count": rule[
                "required_approving_review_count"
            ],
            "require_last_push_approval": rule["require_last_push_approval"],
        },
        "restrictions": None,
        "required_linear_history": False,
        "allow_force_pushes": rule["allow_force_pushes"],
        "allow_deletions": rule["allow_deletions"],
        "block_creations": False,
        "required_conversation_resolution": False,
        "lock_branch": False,
        "allow_fork_syncing": False,
    }


def resolve_repo() -> tuple[str, str]:
    repo = os.environ.get("GITHUB_REPOSITORY")
    if repo and "/" in repo:
        owner, name = repo.split("/", 1)
        return owner, name

    remote_url = os.environ.get("GITHUB_REMOTE_URL")
    if not remote_url:
        import subprocess

        result = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        remote_url = result.stdout.strip()

    if remote_url.endswith(".git"):
        remote_url = remote_url[:-4]

    if "github.com/" in remote_url:
        slug = remote_url.rsplit("github.com/", 1)[1]
        owner, name = slug.split("/", 1)
        return owner, name

    raise ValueError(
        "Could not determine GitHub repository. Set GITHUB_REPOSITORY "
        "or use a github.com remote."
    )


def apply_rule(owner: str, repo: str, rule: dict, token: str) -> None:
    branch = rule["name"]
    url = f"{GITHUB_API}/repos/{owner}/{repo}/branches/{branch}/protection"
    payload = build_protection_payload(rule)
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="PUT",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )

    try:
        with urllib.request.urlopen(request) as response:
            print(
                f"Applied protection to {owner}/{repo}@{branch} "
                f"(HTTP {response.status})."
            )
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Failed to apply protection for branch '{branch}' "
            f"(HTTP {exc.code}): {body}"
        ) from exc


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print(
            "Set GITHUB_TOKEN or GH_TOKEN with admin access to the repository.",
            file=sys.stderr,
        )
        return 1

    try:
        rules = load_branch_rules(SETTINGS_PATH)
        owner, repo = resolve_repo()
        for rule in rules:
            apply_rule(owner, repo, rule, token)
    except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

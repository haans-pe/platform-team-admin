"""
__main__.py — GitHub Repository and Team Automation
=====================================================
Pulumi program for Chapter 1 of "The Platform Engineer's Handbook."

Creates and manages:
  - GitHub repositories defined in config/platform_team_values.yaml
  - GitHub organization membership for platform team members
  - Branch protection rules (signed commits, required reviews) on each repo

Usage:
    scripts/pulumi.sh preview    # dry-run: shows what would be created/changed
    scripts/pulumi.sh up         # apply: create repositories and memberships

Delete protection:
    Every GitHub resource has protect=True, so `destroy` is refused, and so is an
    `up` that would delete one. To delete something on purpose, follow
    docs/delete-protected-resources.md.

Prerequisites:
    uv sync                              # install dependencies
    secrets-setup/inject_secrets.sh      # once: store the tokens in Bitwarden
                                         # (run it from within secrets-setup/)

Credentials:
    scripts/pulumi.sh reads the tokens from Bitwarden and sets GITHUB_TOKEN,
    GITHUB_OWNER and PULUMI_ACCESS_TOKEN for that one command. In CI, set the
    same variables from the CI secret store and call pulumi directly.

Configuration:
    All repositories and team members are defined in config/platform_team_values.yaml.
    Edit that file and re-run `scripts/pulumi.sh up` to add or update resources.
"""

from __future__ import annotations

import os

import yaml
import pulumi
import pulumi_github as github
from pulumi import ResourceOptions, export

# ── Load configuration ────────────────────────────────────────────────────────
CONFIG_FILE = "config/platform_team_values.yaml"

with open(CONFIG_FILE) as f:
    data = yaml.safe_load(f)

# ── GitHub provider ───────────────────────────────────────────────────────────
# Credentials come from the environment, set by scripts/pulumi.sh or by CI.
# They are read explicitly so that a missing variable stops the run, instead of
# the provider falling back to other credentials or another account.
github_provider = github.Provider(
    "platform-github-provider",
    token=os.environ["GITHUB_TOKEN"],
    owner=os.environ["GITHUB_OWNER"],
)

# ── Create GitHub repositories ────────────────────────────────────────────────
repositories: dict[str, github.Repository] = {}

for repo_def in data.get("github_repositories") or []:
    repo_name: str = repo_def["name"]
    # YAML folded scalars (`>`) keep a trailing newline; GitHub's API rejects
    # control characters in a repo description, so strip it here.
    repo_description: str = repo_def.get("description", "").strip()
    visibility: str = repo_def.get("visibility", "private")

    repo = github.Repository(
        repo_name,
        name=repo_name,
        description=repo_description,
        visibility=visibility,
        allow_auto_merge=False,
        delete_branch_on_merge=False,
        # Safety net: if the delete protection below is bypassed or lifted, the
        # repository is archived on GitHub instead of deleted.
        archive_on_destroy=True,
        opts=ResourceOptions(
            provider=github_provider,
            # Delete protection: prevents Pulumi from removing the repository.
            # To decommission one, see docs/delete-protected-resources.md.
            protect=True,
        ),
    )
    repositories[repo_name] = repo

    # ── Branch protection: enforce signed commits on main ─────────────────────
    # Every commit to main must be GPG- or SSH-signed by the committing developer.
    # This satisfies code-commit signing requirements in regulated environments
    # (SOC 2, ISO 27001) and provides a cryptographic audit trail.
    github.BranchProtection(
        f"{repo_name}-main-branch-protection",
        repository_id=repo.node_id,
        pattern="main",
        enforce_admins=True,
        require_signed_commits=True,
        required_pull_request_reviews=[
            github.BranchProtectionRequiredPullRequestReviewArgs(
                dismiss_stale_reviews=True,
                # 0: a pull request is required, but no approval. GitHub does not
                # let you approve your own, so raise this once the team grows.
                required_approving_review_count=0,
            )
        ],
        opts=ResourceOptions(
            provider=github_provider,
            depends_on=[repo],
            # Delete protection: main must not silently lose its rules.
            protect=True,
        ),
    )

    # Export the repository name for use by other Pulumi stacks
    export(f"{repo_name}_repo_name", repo.name)
    export(f"{repo_name}_repo_url", repo.html_url)


# ── Add GitHub organization members ──────────────────────────────────────────
# Team members are added to the organization with the role defined in config.
# Note: you cannot automate management of the organization owner.
# Add a second GitHub account (e.g. youremail+peh-team-member@gmail.com)
# to test member onboarding as described in Chapter 1.

for member_def in data.get("github_organization_members") or []:
    username: str = member_def["github-username"]
    role: str = member_def.get("github-role", "member")

    github.Membership(
        f"github-membership-{username}",
        username=username,
        role=role,
        opts=ResourceOptions(
            provider=github_provider,
            # Delete protection: deleting this resource removes the person from
            # the organization. To offboard, see docs/delete-protected-resources.md.
            protect=True,
        ),
    )

    pulumi.log.info(f"Managing GitHub membership: {username} ({role})")
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Pulumi (Python) program that manages a GitHub organization: repositories, branch protection on `main`, and organization membership. It follows Chapter 1 of "The Platform Engineer's Handbook". The repository is public and manages itself: `platform-team-admin` is one of the repositories in its own config.

## Commands

```bash
uv sync                        # install dependencies into .venv (Python >= 3.13)
uv run pre-commit install      # once per clone: install the commit message hook
scripts/pulumi.sh preview      # dry run
scripts/pulumi.sh up           # apply, after confirmation
scripts/pulumi.sh stack ls     # any other Pulumi command works the same way

cd secrets-setup && ./inject_secrets.sh   # store tokens in Bitwarden; must run from this directory
```

- Use `scripts/pulumi.sh` instead of calling `pulumi` directly. It prompts for the Bitwarden master password, so it needs an interactive terminal: ask the user to run it.
- `preview` and `up` work against the live GitHub organization; there is no test environment. Never run `up`, `destroy` or `state` commands unless the user asks for it.
- There are no tests, linter or CI yet. Checks that need no credentials: `uv run python -m py_compile __main__.py`, `uv lock --check` and `bash -n <script>`.

## How it fits together

`config/platform_team_values.yaml` is the source of truth. `__main__.py` loops over its two lists:

- `github_repositories`: each entry becomes a `Repository`, a `BranchProtection` on `main`, and two stack exports (`<name>_repo_name`, `<name>_repo_url`).
- `github_organization_members`: each entry becomes a `Membership`. The list is currently commented out, which the code accepts.

Adding a repository or member is normally a YAML-only change. A new YAML field has no effect until `__main__.py` reads it.

Credentials flow from Bitwarden through `scripts/pulumi.sh` into `GITHUB_TOKEN`, `GITHUB_OWNER` and `PULUMI_ACCESS_TOKEN`, for that one command only. `__main__.py` reads the GitHub variables with `os.environ[...]` so that a missing one stops the run instead of the provider falling back to another account. Keep it that way, and pass `provider=github_provider` to every new GitHub resource.

## Things to know before changing resources

- Pulumi resource names are derived from the repository name or GitHub username. Changing a name in the YAML makes Pulumi plan a replacement, not a rename.
- Every GitHub resource (repository, branch protection, membership) has `protect=True`; set it on new ones too. Removing or renaming an entry in the YAML makes `up` fail until the resource is unprotected in the state. `docs/delete-protected-resources.md` has the procedure.
- `destroy` checks the `protect` flag saved in the state, not the code, so a change to it only takes effect after `up`. Never use `--ignore-protect`, `--exclude-protected` or `state unprotect` unless the user asks for it.
- Repositories have `archive_on_destroy=True`: once unprotected, deleting one through Pulumi archives it on GitHub, and the name stays in use.
- Keep `visibility: public`. The organization is on the GitHub Free plan, where branch protection is not available for private repositories. The code defaults to `private` when the field is missing, so always set it.
- `github-role: admin` makes someone an organization owner. The existing owner account cannot be managed here.
- `required_approving_review_count=0` is deliberate: a pull request is required, but a sole maintainer cannot approve their own.
- Descriptions use YAML folded scalars (`>`), which leave a trailing newline that GitHub rejects. The `.strip()` in `__main__.py` handles this.

## Git workflow

Branch protection on `main` applies to admins too: changes need a pull request and signed commits.

Commit messages follow Conventional Commits: `type(scope): message` or `type: message`, with `!` before the colon for a breaking change.

- Types: `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `revert`, `style`, `test`. The scope is optional: lowercase letters, numbers and hyphens.
- `scripts/check-commit-message.sh` checks this as a `commit-msg` hook, installed by pre-commit. Do not bypass it with `--no-verify`. If you change the pattern, update `docs/commit-conventions.md` too.

## Secrets

- `.env` (Bitwarden API credentials and master password) and `secrets-setup/*.json` (tokens) hold real secrets and are gitignored. Do not print or commit them. `.env-example` is the template for `.env`. `secrets-setup/github_secrets.json-example` only illustrates the JSON format; no script uses it, and other secret files do not need their own example.
- `scripts/pulumi.sh` looks up the vault items "Github Secrets" (username = organization, password = token) and "Pulumi Secrets" (password = access token).
- `inject_secrets.sh` overwrites existing vault items with the same name. If an item fails, it continues with the rest, then exits 1.
- Do not put email addresses in the YAML, because the repository is public.

## Leftovers to ignore

- `modules/github/`, `tests/` and `.circleci/` are empty local directories, not tracked by git.
- `.github/modernize/` is generated by a VS Code extension and ignored by git.

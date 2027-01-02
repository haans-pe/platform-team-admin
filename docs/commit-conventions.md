# Commit conventions

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org),
so that a changelog can be generated from them. A Git hook checks the first line of
every message.

## Set up the hook

Run this once in every clone:

```bash
uv sync
uv run pre-commit install
```

## Format

```text
type(scope): message
type: message
```

- **Scope** is optional: lowercase letters, numbers and hyphens.
- **`!`** before the colon marks a breaking change: `feat(config)!: rename member fields`.

| Type | Use it for |
|---|---|
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `refactor` | A code change that neither fixes a bug nor adds a feature |
| `perf` | A performance improvement |
| `test` | Adding or correcting tests |
| `style` | Formatting, with no change in behavior |
| `build` | Dependencies and the build system |
| `ci` | CI configuration |
| `chore` | Other maintenance |
| `revert` | Undoing an earlier commit |

Examples:

```text
feat(auth): add OAuth2 login support
fix(database): resolve connection pool leak
docs: update installation guide
refactor(api): simplify endpoint handlers
```

## Body and footer

Only the first line, the header, has to match the format. A body and a footer are
optional. Separate them with blank lines:

```text
feat(config)!: rename member fields

Use the same field names as the GitHub API, so that they are easier to look up.

BREAKING CHANGE: github-username is now called username.
```

- **Body:** free text that explains what changed and why.
- **Footer:** lines such as `BREAKING CHANGE: <description>` or
  `Co-Authored-By: <name> <email>`.

On the command line, each `-m` adds a paragraph to the same message:

```bash
git commit -m "fix(config): strip trailing newline" -m "GitHub rejects it in descriptions."
```

## What the hook does not check

- **The body and footer** are free text.
- **Merge commits** are accepted as they are, because Git writes their message.
- **`git revert --no-edit`** does not run the hook. To follow the convention, write
  the message yourself:

  ```bash
  git revert --no-commit <commit>
  git commit -m "revert: <message>"
  ```

- **Commits made on GitHub**, in a clone without the hook, or with
  `git commit --no-verify` are not checked.

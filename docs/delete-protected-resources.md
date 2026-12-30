# Deleting a delete-protected resource

Every GitHub resource in this project is delete-protected with `protect=True`:
repositories, branch protection rules and organization memberships. Pulumi refuses
any command that would delete one:

- `destroy` fails.
- `up` fails when an entry was removed from, or renamed in,
  `config/platform_team_values.yaml`.

The error says that the resource "cannot be deleted because it is protected".

Protection is saved in the Pulumi state. It applies from the first `up` after
`protect=True` was added to the code.

## Remove a repository or a member

Follow the steps in this order. An `up` between steps 2 and 3 protects the resource
again.

1. **Find the URNs** (the unique names Pulumi uses):

   ```bash
   scripts/pulumi.sh stack --show-urns
   ```

   | To remove | Unprotect the URNs ending in |
   |---|---|
   | Repository | `Repository::<repo>` **and** `BranchProtection::<repo>-main-branch-protection` |
   | Member | `Membership::github-membership-<username>` |

2. **Unprotect them.** Keep the single quotes around each URN:

   ```bash
   scripts/pulumi.sh state unprotect '<urn>' '<second urn>'
   ```

   This only changes the Pulumi state. Nothing changes on GitHub yet.

3. **Remove the entry** from `config/platform_team_values.yaml`.

4. **Check the plan.** It must delete only what you intend to remove:

   ```bash
   scripts/pulumi.sh preview
   ```

5. **Apply it**, then merge the YAML change through a pull request:

   ```bash
   scripts/pulumi.sh up
   ```

Changed your mind before step 5? Put the entry back in the YAML and run `up`. That
protects the resource again.

### What happens on GitHub

- **Member:** the person is removed from the organization.
- **Repository:** it is **archived, not deleted**, because of
  `archive_on_destroy=True`. It becomes read-only, its name stays in use, and Pulumi
  no longer manages it. To delete it permanently, open the repository on GitHub and
  use Settings > Danger Zone > Delete this repository.

## Remove everything

This removes all members, removes the branch protection rules and archives all
repositories, **including this one**. Check the plan before you confirm:

```bash
scripts/pulumi.sh state unprotect --all
scripts/pulumi.sh destroy
```

## Flags to avoid

- `destroy --ignore-protect` skips the protection of every resource.
- `destroy --exclude-protected` deletes every resource that is not protected.
- `destroy --skip-preview` skips the check that stops the run before anything is
  deleted. Unprotected resources are deleted even though the command ends in an error.

#!/bin/bash
# =============================================================================
# pulumi.sh — Run Pulumi with credentials from Bitwarden
# =============================================================================
# Reads the tokens from Bitwarden and passes them to a single Pulumi command as
# environment variables. Nothing is written to disk by this script.
#
# Use this script in place of the `pulumi` command, not as a setup step before
# it. All arguments are passed on to Pulumi.
#
# Usage:
#   scripts/pulumi.sh preview     # show the plan, change nothing
#   scripts/pulumi.sh up          # show the plan, apply it after confirmation
#   scripts/pulumi.sh stack ls    # any other Pulumi command works too
#
# How it works:
#   1. Unlocks the vault, reads the tokens and locks the vault again.
#   2. Runs `pulumi` with the given arguments from the project root.
#   3. For commands such as preview and up, Pulumi finds Pulumi.yaml there and
#      runs __main__.py, which describes the resources that should exist.
#   4. Pulumi compares that description with the saved state and shows the
#      difference as a plan.
#
# Why it does not only set the variables:
#   A script runs in its own process, so variables it sets are gone when it ends
#   and never reach your terminal. Pulumi must be started from this script to
#   inherit them. This also keeps the tokens out of your terminal session.
#
# Prerequisites:
#   - Bitwarden CLI, logged in once with: bw login
#   - Vault items created by secrets-setup/inject_secrets.sh:
#       "Github Secrets"  username = GitHub organization, password = token
#       "Pulumi Secrets"  password = Pulumi access token
# =============================================================================

set -euo pipefail

# The program uses paths relative to the project root.
cd "$(dirname "${BASH_SOURCE[0]}")/.."

if ! bw login --check >/dev/null 2>&1; then
    echo "Error: not logged in to Bitwarden. Run 'bw login' first." >&2
    exit 1
fi

# Lock the vault again, also when one of the steps below fails.
trap 'bw lock >/dev/null 2>&1 || true' EXIT

BW_SESSION=$(bw unlock --raw)   # prompts for the master password
export BW_SESSION

bw sync >/dev/null              # pick up recently rotated tokens

GITHUB_TOKEN=$(bw get password "Github Secrets")
GITHUB_OWNER=$(bw get username "Github Secrets")
PULUMI_ACCESS_TOKEN=$(bw get password "Pulumi Secrets")

for var in GITHUB_TOKEN GITHUB_OWNER PULUMI_ACCESS_TOKEN; do
    if [ -z "${!var}" ]; then
        echo "Error: $var is empty in Bitwarden." >&2
        exit 1
    fi
done

# exec replaces this shell, so the EXIT trap does not run: lock explicitly.
bw lock >/dev/null
unset BW_SESSION

export GITHUB_TOKEN GITHUB_OWNER PULUMI_ACCESS_TOKEN
exec pulumi "$@"

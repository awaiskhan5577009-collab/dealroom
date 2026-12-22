# Temporal Cloud — Local Setup Instructions for Coding Agents

You are an AI coding agent connecting the user's machine to **Temporal Cloud**: CLI
installed, signed in, a namespace, an API key in a local config profile, and a check that
a Worker on this machine can run a Workflow on Cloud. Do the work yourself with your own
shell. Ask the user only for **which SDK/language**, **whether to reuse their earlier
quickstart namespace or which region to create one in** (plus an optional name ending),
and the **browser sign-in**. Keep your output to short status lines.

Work through the steps in order. Each step is a real command to run.

## Before you start

- **You need a local shell with outbound network** to `*.tmprl.cloud`. If your sandbox
  blocks network egress, stop and tell the user to run you somewhere with network access.
- **You need the Temporal CLI cloud plugin, version `0.2.0` or newer.** Older versions
  handle the API-key output differently, and these instructions are not safe with them.
- **You need `jq`** for Steps 4 and 5. If `jq --version` fails, install it
  (`brew install jq` on macOS, `sudo apt-get install -y jq` on Debian/Ubuntu).
- **The API key is a one-time secret.** Capture it straight into the config file. **Never
  print it, `cat` it, `echo` it, or read it into your own output.**
- **Never display `temporal.toml`, even partly redacted.** Besides the API key, it can hold
  the user's sign-in tokens. To check a value, query that one key (e.g. with `grep` for
  `address` or `namespace`), never the whole file.
- The CLI is prerelease. If a flag is rejected, run the command with `--help` and use the
  flag it reports. Do not guess.

---

## Step 1 — Install / verify the CLI

The command group is `temporal cloud`, provided by the `temporal-cloud` plugin.

**macOS (Homebrew):**
```bash
brew install temporalio/brew/temporal-cloud
```

**Verify you have ≥ 0.2.0:**
```bash
temporal cloud --version
```
Trust this command, not `brew list --versions`, which can report a different number.

**Linux, or no Homebrew:** `temporal cloud` runs through the base `temporal` CLI, so
install both. Install the base CLI with `curl -sSf https://temporal.download/cli.sh | sh`
and put its `bin` directory on your `PATH`. Then download the latest
`temporal_cloud_cli_*` archive for your OS and architecture from
<https://github.com/temporalio/cloud-cli/releases/latest>, extract it, and put the
`temporal-cloud` binary on your `PATH`. Do the same if Homebrew gives you a version below
`0.2.0` (the tap can lag). Re-run `temporal cloud --version`.

If the user has no Temporal Cloud account yet, send them to <https://temporal.io/get-cloud>
first, then continue.

## Step 2 — Sign in

```bash
temporal cloud login     # opens a browser; tell the user to complete it
temporal cloud whoami    # confirm the signed-in identity
```
If no browser can open (a container, SSH, or a remote sandbox), run
`temporal cloud login --disable-pop-up` and give the user the printed URL. After sign-in,
the browser redirects to `http://127.0.0.1:<port>/callback`, which must reach the waiting
`login` process. If that page fails to load because your shell isn't on the user's
machine, ask the user to paste the full URL from the address bar, then request it from
your shell (`curl -s '<pasted-url>'`) to complete sign-in.

`whoami` works offline from a cached token, so it only proves a credential exists. Step 3
is the real connectivity check.

## Step 3 — Pick a region

```bash
temporal cloud region list
```
- If this returns **nothing**, the Cloud API is unreachable. That is a **network/sandbox
  block, not an auth problem**. Do **not** re-run `login`; fix outbound connectivity to
  `*.tmprl.cloud` and retry.
- Region ids are **provider-prefixed**, e.g. `aws-us-east-1` or `gcp-us-central1`. Use an
  exact value from the list, never one typed from memory.

## Step 4 — Reuse the user's quickstart namespace or create one

Each user gets one quickstart namespace, named `quickstartai-<tag>`, where the tag is the
part of their email before the `@` (lowercase letters and numbers, at most 26). Reuse it
when it exists; that is faster than creating one. Do not offer other namespaces in the
account. If the user names a specific existing namespace, use that one instead: run the
API-key check below on it, use its full handle in Step 5, and skip the rest of this step.
```bash
EMAIL=$(temporal cloud whoami -o json 2>/dev/null | jq -r '.user.spec.email // empty' 2>/dev/null || true)
USER_TAG=$(printf '%s' "${EMAIL%%@*}" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9' | cut -c1-26)
EXISTING=""
if [ -n "$USER_TAG" ]; then
  EXISTING=$(temporal cloud namespace list --name "quickstartai-$USER_TAG" -o json | jq -r '.Namespaces[].namespace')
fi
echo "tag: ${USER_TAG:-<none>}  existing: ${EXISTING:-<none>}"
```
- **If `existing` is a handle**, it is the user's namespace from an earlier quickstart.
  Ask: "You already have `<handle>`. Reuse it, or create a new one?" To reuse it, confirm
  it accepts API keys, as its own command (not appended to the snippet above):
  `temporal cloud namespace get --namespace <handle> -o json | jq '.spec.apiKeyAuth.enabled'`
  must print `true`. If it doesn't, create a new one instead. Then use the handle in
  Step 5 and skip the rest of this step.
- **Otherwise, or if the user wants a new one**, create one. The default ending is the
  tag; if `quickstartai-<tag>` already exists (or there is no tag), it is the tag plus 8
  random characters. Ask a single open question that covers the region from Step 3 and
  an optional name ending, and state the default name in it, for example: "Which region?
  I'll name the namespace `quickstartai-<tag>`; add a different ending if you want one."
  Do not ask for a name any other way, and do not invent one. Put a typed ending in
  `SUFFIX`; leave it empty to accept the default. The snippet cleans the ending (lowercase letters, numbers, hyphens, at
  most 26 characters), prints the name, and checks it is free. If it prints `TAKEN`, ask
  for another ending. Pass only this bare name; Cloud appends the account id.

```bash
SUFFIX=''   # the user's typed ending; empty = accept the default
SUFFIX=$(printf '%s' "$SUFFIX" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9-' | cut -c1-26 | sed 's/^-*//;s/-*$//')
if [ -z "$SUFFIX" ]; then
  if [ -n "$USER_TAG" ] && [ -z "$EXISTING" ]; then
    SUFFIX="$USER_TAG"
  else
    RAND=$(LC_ALL=C tr -dc 'a-z0-9' </dev/urandom 2>/dev/null | head -c 8 || true)
    SUFFIX="$(printf '%s' "${USER_TAG:-user}" | cut -c1-17)-$RAND"
  fi
fi
NAME="quickstartai-$SUFFIX"
TAKEN=$(temporal cloud namespace list --name "$NAME" -o json | jq -r '.Namespaces[].namespace')
echo "$NAME ${TAKEN:+TAKEN}"
```
`NAME` is used below. If your shell does not keep variables between commands, set it to
the printed value before each one.

```bash
temporal cloud namespace create \
  --name "$NAME" \
  --region <provider-region> \
  --api-key-auth-enabled \
  --retention-days 30 \
  --auto-confirm
```
This blocks for a few minutes. Repeated `Operation pending…` lines are normal.

If `create` is refused with a permission or plan error, the account cannot create
namespaces (for example, a trial or a restricted role). Stop and tell the user to ask an
account owner.

Then resolve the full handle (`$NAME.<account-id>`) for Step 5. Filter by the exact name
so this works in any size of account:
```bash
temporal cloud namespace list --name "$NAME" -o json | jq -r '.Namespaces[0].namespace'
```

## Step 5 — Create the API key and write the client config

This is the one step with a secret. Run it **exactly** like this so the token goes from
the CLI into a locked file, then into the config, and never to your output.

```bash
umask 077
temporal cloud apikey create-for-me \
  --display-name "quickstart-$(whoami)" \
  --description "Temporal Cloud quickstart" \
  --expiry-duration 24h \
  --auto-confirm \
  -o json > "${TMPDIR:-/tmp}/tcloud-key.json"
```
If this is refused with a permission or plan error, stop and tell the user. Their account
cannot mint API keys.

Now write the profile. The token is the `.token` field. **Do not print it.** Run this as
one command, with `HANDLE` set to the full handle from Step 4 (shell variables may not
carry over between your commands). It writes nothing if the handle or token is missing.
An empty token usually means the sign-in expired.

```bash
umask 077
HANDLE="<handle>"
KEY_FILE="${TMPDIR:-/tmp}/tcloud-key.json"
if [ -n "$HANDLE" ] && jq -e '.token | length > 0' "$KEY_FILE" > /dev/null 2>&1; then
  temporal --profile cloud-setup config set --prop address --value "${HANDLE}.tmprl.cloud:7233"
  temporal --profile cloud-setup config set --prop namespace --value "$HANDLE"
  temporal --profile cloud-setup config set --prop api_key --value "$(jq -r '.token' "$KEY_FILE")"
  for f in "${TEMPORAL_CONFIG_FILE:-}" "$HOME/Library/Application Support/temporalio/temporal.toml" "${XDG_CONFIG_HOME:-$HOME/.config}/temporalio/temporal.toml"; do
    [ -n "$f" ] && [ -f "$f" ] && chmod 600 "$f"
  done
else
  echo "NOT WRITTEN: missing handle or empty token. Re-run whoami/login, then retry this step."
fi
rm -f "$KEY_FILE"
```
If it prints `NOT WRITTEN`, stop and fix that first. Re-running this step updates the
profile in place.

- Write a **named `cloud-setup` profile**, never `default`. The user may already have a
  default profile, and a profile with an `api_key` overrides the login session for any
  command that loads it.
- Pass `--profile cloud-setup` only on data-plane `workflow` commands. Keep `login`,
  `whoami`, `namespace` and `apikey` **without** `--profile`.

## Step 6 — Check the connection

```bash
temporal workflow list --profile cloud-setup --limit 1
```
An empty result is fine; it means the namespace has no Workflows yet. On a reused
namespace it may show a Workflow from an earlier quickstart; that is fine too, since this
step only checks the connection. Always pass
`--profile cloud-setup` here. Without it, the CLI can authenticate with the sign-in session
instead of the new key, and the check proves nothing.

A new key usually takes **1–3 minutes** to start working, so expect several
`unauthorized` or `unavailable` results first. That is normal: tell the user you're
waiting for the key to propagate, and retry every 15s for up to 5 minutes. Do not re-mint the key or change the address while waiting.

## Step 7 — Check that a Worker can run a Workflow

Ask the user's SDK/language if you don't know it. Clone the matching template from the
**Per-SDK reference** table and install dependencies. Then:

1. In one terminal, start the **Worker** (long-running).
2. In another, run the **starter**. Note the Workflow ID and Run ID it prints. The
   samples use a fixed Workflow ID, so a reused namespace already has earlier runs with
   the same ID; the Run ID is what identifies this run. Use it in the checks and link
   below rather than picking a run from a list.

The samples read the standard Temporal client config. Put `TEMPORAL_PROFILE=cloud-setup`
in front of the Worker and starter commands themselves, e.g.
`TEMPORAL_PROFILE=cloud-setup python run_worker.py`. A separate `export` may not carry
over to the next command, and without the profile the samples connect to
`localhost:7233` instead of Cloud.

Some starters (Java's) return before the Workflow finishes, so confirm it completed:
`temporal workflow describe --profile cloud-setup -w <WorkflowID> -r <RunID>`. If the
status is still `RUNNING`, wait a few seconds and check again. Once it's `COMPLETED`, give
the user the link to the run:
`https://cloud.temporal.io/namespaces/<HANDLE>/workflows/<WorkflowID>/<RunID>/timeline`.
Then stop the Worker.

## Step 8 — Hand off

Tell the user their machine is connected: CLI signed in, the `cloud-setup` profile works,
and a local Worker ran a Workflow on Cloud. Ask what they want to build. For help writing
Temporal code, suggest the Temporal skill for their agent: <https://docs.temporal.io/with-ai>.

This leaves a 24-hour API key and, if you created one, a namespace. Only if the user asks
to clean up: delete the key with `temporal cloud apikey delete --key-id <id> --auto-confirm`
(find its id with `temporal cloud apikey list`), and a namespace created just for this
with `temporal cloud namespace delete --namespace <handle>`. Never delete a namespace the
user chose to reuse.

---

## If something goes wrong

- **`region list` empty** → network/sandbox block, **not** auth. Fix egress to
  `*.tmprl.cloud`; do not re-run `login`.
- **Namespace create rejected** → usually a bad region id or name. Re-list regions and use
  an exact provider-prefixed value. A permission or plan error means the account cannot
  create namespaces; tell the user to ask an account owner.
- **Namespace never becomes active** → provisioning lag or an unavailable region. Re-check
  `namespace list`; if it never appears, recreate in another region.
- **Key creation returns empty** → usually an expired login. Re-run `whoami` / `login`,
  then retry the key step once.
- **First connect fails with `unauthorized` / `unavailable`** → propagation delay, which
  usually takes 1–3 minutes. Retry every 15s for up to 5 minutes. Do **not** switch to a regional endpoint or re-mint the key;
  `<handle>.tmprl.cloud:7233` is correct. If it never clears on a reused namespace, check
  that it accepts API keys (Step 4).
- **Account at the API-key cap** → delete old quickstart keys. In a large account the
  list shows at most 100, so filter to the user's own keys (`--help` shows the user filter):
  `temporal cloud apikey list`, then `temporal cloud apikey delete --key-id <id> --auto-confirm`.

## Per-SDK reference

| SDK | Clone | Install deps | Worker | Starter |
|-----|-------|--------------|--------|---------|
| **Python** | `git clone https://github.com/temporalio/money-transfer-project-template-python` | `python3 -m venv env && . env/bin/activate && python -m pip install temporalio` | `source env/bin/activate && python run_worker.py` | `source env/bin/activate && python run_workflow.py` |
| **Go** | `git clone https://github.com/temporalio/money-transfer-project-template-go` | `go mod download` | `go run worker/main.go` | `go run start/main.go` |
| **TypeScript** | `git clone https://github.com/temporalio/money-transfer-project-template-ts` | `npm install` | `npm run worker` | `npm run client` |
| **Java** | `git clone https://github.com/temporalio/money-transfer-project-template-java` | `mvn clean compile` | `mvn compile exec:java -Dexec.mainClass="moneytransferapp.MoneyTransferWorker"` | `mvn compile exec:java -Dexec.mainClass="moneytransferapp.TransferApp"` |
| **.NET** | `git clone https://github.com/temporalio/money-transfer-project-template-dotnet` | `dotnet restore` | `dotnet run --project MoneyTransferWorker` | `dotnet run --project MoneyTransferClient` |
| **Ruby** | `git clone https://github.com/temporalio/money-transfer-project-template-ruby` | `bundle install` | `bundle exec ruby worker.rb` | `bundle exec ruby starter.rb` |
| **Rust** | `git clone https://github.com/temporalio/money-transfer-project-rust` | `cargo build --bin worker` | `cargo run --bin worker` | `cargo run --bin starter` |

**Python on Debian/Ubuntu:** if `python3 -m venv env` fails because `python3-venv` isn't
installed, use `uv venv env` if `uv` is available. Otherwise run
`python3 -m venv --without-pip env`, then
`curl -sS https://bootstrap.pypa.io/get-pip.py | env/bin/python`, and continue.

Minimum tested runtimes (advisory): Python 3.8+, Node 18+, Go 1.21+, Java 8+, .NET 6.0+,
Ruby 3.0+, Rust stable.

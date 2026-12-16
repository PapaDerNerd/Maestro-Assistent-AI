# Maestro integration contract

**Reference upstream:** [Blizaine/Maestro](https://github.com/Blizaine/Maestro)  
**Inspected upstream version:** `4.6.0` (the `VERSION` file on `main`)  
**Inspected tree:** `e045e83494f46aa874ea43568bfae3461131e141`  
**Status:** architecture reference; no upstream Maestro code is vendored here.

## 1. Integration decision

Use Maestro's supported **Local MCP over STDIO** when the assistant runs on the same Windows computer. Maestro documents this as the recommended local transport: it does not open a network listener and does not require Tailscale, TLS certificates or LAN discovery.

Do not automate Maestro's browser UI or call undocumented internal Python functions as the primary integration. Do not start by building a second HTTP bridge around Maestro. The supported MCP server already exposes a scoped interface over Maestro's live API.

Remote MCP is a separate, optional future capability. It uses Maestro's authenticated HTTPS/OAuth path and should not be needed for the initial single-PC installation.

## 2. Owner setup and connection lifecycle

The Maestro owner must perform the initial setup in the installed Maestro application:

1. Start the intended Maestro installation through Pinokio.
2. Open **Settings → Agent Access** (or the Agent Access entry in the Pinokio app menu).
3. Approve the installation locally using Maestro's owner flow.
4. Enable **Local MCP**.
5. Create a dedicated local client and grant only the scopes required by the assistant.
6. Select the intended client application and use Maestro's generated setup instructions. Do not guess or hard-code executable paths, client IDs, or argument ordering.
7. Configure the local MCP client on the same PC and verify tool discovery with a read-only `get_status` call.

Local clients are tied to the one Maestro installation. Their grants can be reviewed and revoked in Maestro's **Agent grants** list. Credentials must remain in Maestro's protected local settings / the MCP host's protected credential store; never commit them to this repository, logs, project exports or prompts.

The assistant must detect a missing, stopped, revoked or incompatible MCP connection and report it clearly. It must not silently fall back to UI automation or an unauthenticated API.

## 3. MCP surface discovered in upstream 4.6.0

The server identifies itself as **Maestro Agent Access**. Its guides are exposed as MCP resources under `maestro://guide/`, including:

- `overview`
- `studio`
- `director`
- `editor`
- `filmmaking`
- `models`
- `assets`
- `settings`

Important dedicated tools include:

| Tool | Purpose | Initial policy |
|---|---|---|
| `get_status` | Read live workstation and hardware status | Allow read |
| `list_models` | List models registered by the running installation | Allow read |
| `get_model_options` | Read a model's supported modes and options | Allow read |
| `get_model_defaults` | Read current model defaults | Allow read |
| `help` | Read a bundled Maestro guide | Allow read |
| `list_operations` | Discover operations from the live OpenAPI schema | Allow read |
| `describe_operation` | Read the exact contract for one discovered operation | Allow read |
| `execute_operation` | Execute a discovered API operation | Policy-gated; never unrestricted |
| `get_creation_defaults` | Read agent-specific creative defaults and compatible models | Allow read |
| `get_creation_context` | Resolve workflow guides, model compatibility and timeline context | Allow read/context |
| `prepare_authored_generation` | Validate an agent-authored plan without rendering | Validate only |
| `submit_authored_generation` | Submit an approved authored plan | Explicit generation approval |
| `get_submission` / job tools | Recover and inspect submitted work | Read/recovery policy |
| `inspect_take` / review / polish tools | Inspect media and perform bounded finishing workflows | Separate review and render budgets |

The exact tool inventory can evolve. At connection time, discover the actual tools and read the live guides. Never assume that a tool exists merely because it appears in this document.

## 4. Dynamic operation catalogue

Maestro's `list_operations` builds its catalogue from the **running installation's OpenAPI document**. It groups operations into domains such as `studio`, `director`, `editor`, `models`, `assets` and `settings`.

Correct discovery sequence:

1. Call `list_operations` with a narrow domain or search term.
2. Select an exact returned `operation_id`.
3. Call `describe_operation` and use its current path, parameters, request schema and scope.
4. Validate the planned action against the assistant's own policy.
5. Obtain the required user approval where applicable.
6. Call `execute_operation` with the exact described inputs and a stable `request_id` for mutations.
7. If the result is ambiguous or times out, query the original submission/request ID. **Never retry an uncertain mutation under a new ID.**

Do not hard-code operation IDs with generated suffixes, infer undocumented request bodies, or call arbitrary routes outside the discovered catalogue.

## 5. Maestro scopes and assistant policy

Maestro's local client grants are the first permission boundary. The assistant must add its own stricter policy boundary; a broad Maestro grant must not automatically mean broad autonomous authority.

The current upstream catalogue distinguishes scopes including:

- `observe`: read-only status, discovery and inspection.
- `generate`: generation, Director planning/control and related job actions.
- `manage`: assets, project/editor changes and model/library management.
- `admin`: owner-level settings, service/network configuration and unknown writes.

Initial assistant policy:

- Permit `observe` operations automatically.
- Treat `generate` as a user-visible action requiring a project-level authorization and a bounded render budget. Rendering must not begin merely because an agent has prepared a plan.
- Treat `manage` as approval-required, especially when it changes or deletes existing project assets, editor state, models or downloads.
- Block `admin` operations by default. Require a separate explicit owner confirmation for a specific operation; never infer permission from general autonomy settings.
- Unknown operations, unknown scopes, schema mismatches, missing status, or failed safety checks must fail closed.

Maestro's scope labels are not a replacement for our own operation-level allowlist.

## 6. Idempotency, jobs and recovery

For every mutation, generate and persist a stable request ID before dispatch. Store at least:

- Maestro installation/workstation identity (when supplied by the server)
- MCP tool and exact operation ID
- request ID / submission ID
- validated input summary (redacted)
- project and job identifiers
- dispatch time, observed status and final result
- approval record and render-budget debit

After a timeout, connection loss or ambiguous response, use Maestro's submission/job recovery tools with the original ID. Do not issue a duplicate render because a response was delayed.

Long-running operations must be represented as resumable application jobs. A restart of Maestro-Assistent-AI must not lose track of an in-flight Maestro job or accidentally dispatch it again.

## 7. Runtime and hardware coordination

Upstream 4.6.0 documents a separate CPU-oriented Agent Access runtime (`app/env-agent`) and a Pinokio-managed lifecycle. Treat the MCP control plane as distinct from the heavy generation runtime.

For the user's Windows/Pinokio setup:

- Resolve the actual installed Maestro root from the local Pinokio installation; never assume a hard-coded path.
- Verify the exact installation identity before any lifecycle operation.
- Read live Maestro status before scheduling work.
- Do not launch a second engine or maintenance action while another incompatible Pinokio script is running.
- Coordinate Ollama and Maestro GPU usage. On an 8-GB GPU, avoid loading or generating with both at once unless live VRAM checks prove it is safe.
- Do not update, reset, stop or restart Maestro as an incidental recovery action. Those are owner-approved lifecycle operations.

The current upstream helper uses Pinokio's local RPC control plane and validates the exact installed app root. We should follow the supported lifecycle contract rather than inventing process-kill commands.

## 8. Version compatibility

The upstream repository's current `main` reported `VERSION = 4.6.0` when inspected. This is **not proof** that the user's locally installed Pinokio copy is also 4.6.0.

At startup, read the local installation's version and discover its live MCP tools, resources and operation catalogue. Maintain a small compatibility layer keyed to observed capabilities, not only a version string. If a required capability is absent, disable that workflow and explain why; do not guess an equivalent endpoint.

## 9. License and source-code boundary

The upstream repository states that Maestro is distributed under the **WanGP Non-Commercial Evaluation License 1.1**, with additional third-party component licenses and notices. Its license explicitly addresses APIs, wrappers, bridges, integrations and headless automation.

Therefore:

- This project will not copy or vendor Maestro source code, internal modules, UI code or bundled model components.
- Implement the integration as an independent MCP client using the documented MCP interface and the user's authorized local installation.
- Preserve upstream attribution and license notices if any upstream material is ever incorporated after a separate review.
- Do not assume that commercial use of this integration or of an automated Maestro workflow is permitted. Obtain appropriate licensing advice/permission from the relevant licensor before commercial distribution or offering an integrated product/service.

This repository's own license status remains separate and must be decided independently.

## 10. Implementation milestones

1. **Connection probe:** discover local MCP tools/resources and read `get_status`; no mutations.
2. **Capability snapshot:** read guides, model list, model options and operation domains; persist a redacted compatibility report.
3. **Policy engine:** map discovered operations to our allowlist, scopes and approval requirements.
4. **Safe read-only workflow:** inspect a project and produce a proposed music-video plan without rendering.
5. **Approved generation:** prepare and submit one explicitly approved small test job, with a durable request ID and recovery.
6. **Director workflow:** lyrics/music context, characters, references, shot plan, continuity and timeline.
7. **Review and finishing:** inspect actual takes, record review, create bounded polish budgets and assemble an editable Editor project.

The first milestone is complete only when the assistant can prove which Maestro installation it is connected to and successfully read status without changing anything.

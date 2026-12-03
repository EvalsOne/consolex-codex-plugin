# ConsoleX for Codex

Do your [ConsoleX](https://consolex.ai) tasks in Codex and have every delivery checked against the task's saved acceptance standard before Codex finishes.

A ConsoleX task holds a method (how to do the work) and an acceptance standard (what a good result must meet). This integration adds a task to Codex as a `$cx-…` Skill. When Codex hands over the result, ConsoleX checks it against the saved standard when automatic checks are enabled and records the attempt in the task's run history. Codex never sees the acceptance standard, only the method. The checker uses a different model family when available, and discloses when it is not independent. When a check fails or needs review, Codex reports the items for your decision; optional automatic revision can retry failed required output checks.

When a delivery passes its automatic check, the ConsoleX hook puts the receipt and run link in your Codex chat. You can reopen a scheduled chat later to see the result.

To stop a task, tell Codex to stop it in that task's chat. Once the turn ends, the integration reports the undelivered run as interrupted without submitting a delivery. A pause or a question keeps the run open. If the task has stage checks, review or cancel the separate stage execution on Runs; uncertain actions stay available for review. Work already performed outside ConsoleX is not undone.

## Requirements

- Codex CLI.
- Git and `python3` (3.9 or later). The integration uses only the Python standard library.
- A ConsoleX account on a paid plan to connect a computer.
- Network access to `*.consolex.ai`: the integration calls the API at `api.consolex.ai`, and tasks and Skills can link to files on `static.consolex.ai`, ConsoleX's file CDN.

## Install

```bash
codex plugin marketplace add EvalsOne/consolex-codex-plugin
codex plugin add consolex@consolex-codex
```

Start a new Codex chat and send a message once to finish setup. ConsoleX installs its user-level hooks, command Skills and local MCP server. Its ConsoleX MCP calls are pre-approved, subject to each task's tool permissions. Start another chat, open `/hooks`, and review and trust **ConsoleX delivery checks**. Then run `$consolex-login` and approve the matching code in your browser. If another ConsoleX address is this computer's default, use `$consolex-login https://api.consolex.ai` to select production.

Marketplace setup uses the standard `~/.consolex` data folder and installs the `consolex-…` command Skills in `$CODEX_HOME/skills` (default `~/.codex/skills`): tested hosts do not forward arbitrary shell overrides to the plugin MCP process. For custom paths, use the standalone installer with its path options instead.

The first chat prepares the integration because tested Codex CLI versions discover marketplace plugins but do not execute their bundled hooks. If the hooks do not appear in the next chat, check that the plugin is enabled and its setup MCP server started successfully. On updates, run `codex plugin marketplace upgrade consolex-codex`, then start a chat to refresh the installation and review any changed hooks in a new chat. The setup preserves existing unrelated hooks and refuses to replace an unowned Skill, integration folder or MCP server.

To uninstall, first run `codex plugin remove consolex@consolex-codex`, then run `python3 ~/.consolex/codex-integration/scripts/marketplace_installer.py --uninstall`. This removes the managed hooks, command Skills and MCP configuration, while keeping the shared ConsoleX sign-in.

## Use

You can type these commands, or ask Codex in plain words ("add 小语评球 to this computer", "run 小语评球 every weekday at 8:30") and it runs login, status, tasks, add, remove, schedule or run for you through the ConsoleX tools `consolex_command` and `consolex_schedule`, with the same result. `$consolex-save` and `$consolex-logout` you type yourself.

| Command | What it does |
| --- | --- |
| `$consolex-login` | Connects this computer once. Your browser opens; approve the code in ConsoleX. |
| `$consolex-status` | Shows this computer's connection, account, device, tools/files permission, added tasks and active task. |
| `$consolex-add <words from a task name or a task link>` | Installs the task as a `$cx-…` Skill, with the ConsoleX Skills it uses. Run it again to update. With no words, it lists your ConsoleX tasks and whether each is added here (`$consolex-tasks [words]` searches the list without adding anything). |
| `$consolex-remove <task>` | Takes an added task off this computer only: its `$cx-…` Skill and the ConsoleX Skills installed only for it. The task stays in ConsoleX. |
| `$consolex-schedule <task> <when>` | Runs an added task on a schedule as a scheduled task in the Codex app ("小语评球 every weekday at 8:30"). Codex sets it up with a fixed prompt that only names the folder and the task; what to do and what to publish come from the task in ConsoleX. A task runs from one place: while it has a schedule in ConsoleX or on another computer, nothing is set up here. The Codex app must be open on this computer at that time. |
| `$consolex-start <task> [-- request]` | Does a task in this session without adding it as a Skill; the delivery is checked as usual. Give words from its name or its ConsoleX link. |
| `$cx-<task name>` | Starts the task. |
| `$consolex-check [off]` | Checks the current task's latest delivery now; `off` turns checks off for this session. |
| `$consolex-check <task UUID> Could you check this draft?` | Paste the draft in the same message or select a UTF-8 file with @. To include a reference, say “Check @draft.md against @notes.txt.” The agent returns the link to the new run. |
| `$consolex-check "<task name or UUID>" -- "<file path>"` | Queue an acceptance check on an existing UTF-8 text file without running a task. Up to 60,000 characters. Follow the returned Runs link for the result. |
| `$consolex-save [task name]` | Sends this session to ConsoleX as a task draft that you review and save there. Type it yourself. |
| `$consolex-logout [api address \| all]` | Disconnects this computer. Type it yourself. If this computer is connected to more than one ConsoleX address, it lists them and disconnects nothing until you name one or `all`. If ConsoleX cannot be reached the connection is kept so you can retry; add `--local` to forget it on this computer only. You can also remove computers in ConsoleX under Settings › Coding agents. |

Advanced:

| Command | What it does |
| --- | --- |

When adding a task whose name cannot form a readable Skill name (for example, a Chinese name), Codex gives it a short English Skill name through `consolex_rename_skill`. Later updates keep that name.

## What the installer changes

- Copies the integration to `~/.consolex/codex-integration`.
- Adds the ConsoleX hooks to `~/.codex/hooks.json` (`SessionStart`, `UserPromptSubmit`, `PreToolUse` on `request_user_input` and the tools of the `consolex` MCP server, `PostToolUse`, `Stop`, `SessionEnd`, `Interrupt`). Your other hooks are kept, and the file is first backed up to `hooks.before-consolex.json`. Hooks are never trusted for you.
- Adds a marked block to `~/.codex/config.toml` that registers the MCP server `consolex` (backed up first to `config.before-consolex.toml`). It is pre-approved because Codex refuses, without asking, an MCP call that needs approval under Full access; your consent is the computer's "Tools and files" permission in ConsoleX. It refuses to install if `config.toml` already defines an MCP server named `consolex`.
- Installs the `consolex-…` command Skills in `~/.codex/skills` (`$CODEX_HOME/skills`), and removes earlier ConsoleX-owned `consolex-…` copies from `~/.agents/skills` so other coding agents do not show duplicate commands. It never replaces or removes a Skill it did not install.

`--codex-home`, `--skills-dir` and `--data-dir` change these locations.

## What the integration runs, stores and sends

Everything runs locally with your user permissions.

**Where it connects.**

- The ConsoleX API, `https://api.consolex.ai`, or the address you pass to `$consolex-login` or set in `CONSOLEX_API_BASE`. A connection or task Skill saved with `https://api.evalsone.com`, the former address of the same API, is sent to `https://api.consolex.ai`.
- Amazon S3, only in an isolated run: the task's own files are downloaded from 10-minute links that ConsoleX issues on its S3 storage (`amazonaws.com` addresses), at most 50 files of up to 50 MB each.
- `$consolex-login` opens the ConsoleX approval page on `consolex.ai` in your browser. The integration itself does not call that site.

**Hooks.** When you start a task with `$cx-…` or `$consolex-start`, the hooks mark the session, fetch the task's latest approved method and tell ConsoleX a session started. While that session works they collect its tool calls, tell ConsoleX when a question to you is open, submit a reply that has a "ConsoleX delivery" section for checking, and show the result. In any other session they exit without a network call, except a background refresh of your installed task Skills at session start, at most once an hour.

**MCP server.** `consolex` gives Codex `consolex_task_tools` and `consolex_run_task_tool` to call the tools of your ConsoleX tasks. ConsoleX runs each call with your connections, records it and bills it like a run in ConsoleX. For a task whose method is stored in ConsoleX, this needs the task’s coding-agent tool permission in its run panel.

`consolex_rename_skill` renames an added task Skill locally. `consolex_command` runs login, status, tasks, add, remove or run when you ask for one in plain words; it never logs out or saves a session. `consolex_list_profiles` and `consolex_get_profile` read your ConsoleX client and product profiles (read-only: a profile is changed only in ConsoleX), so the agent can write in a client's voice or from a product's facts outside a task.

**Isolated runs.** No command offers an isolated run while ConsoleX validates the product. When you run `~/.consolex/bin/consolex-codex run '<task>'` in a terminal, it creates `~/ConsoleX/<task>/` with the task's Skills and files, and starts Codex there with its own Codex home (your Codex sign-in linked, ConsoleX hooks trusted, only the ConsoleX MCP server) and an empty home folder, so none of your own Skills, plugins, MCP servers, memories or `AGENTS.md` load. It changes nothing in your own Codex settings.

**Stored on your computer.**

- `~/.consolex/credentials.json` (mode 0600): the device token from `$consolex-login`. Remove it with `$consolex-logout`.
- `~/.consolex/codex-integration`: the installed integration. `~/.consolex/bin/consolex-codex`: the isolated-run launcher.
- `~/.agents/skills/cx-…`: task Skills you add, and the ConsoleX Skills they use. Task Skills hold no secrets.
- `~/.consolex/started/`: tasks started without adding them, and their supporting Skills. Codex reads these by path.
- `~/.consolex/codex/sessions`: session state, kept for 7 days. `~/.consolex/codex-isolated/` and `~/ConsoleX/<task>/`: isolated runs, only when you run one.

**Sent to ConsoleX with a delivery.** The delivery (the reply, or the text files it names), the "Needs your confirmation" items, the model id, and the tool calls of this session since the task started: commands, URLs, queries and file paths with their results. Long outputs are shortened, images are not sent, and keys and tokens are masked. Only the latest 80 tool calls are sent, so use one session per task. The same records are also sent while the session works; see the next paragraph.

**Sent while a task session works.** From the moment you start a task (a `$cx-…` skill or `$consolex-start`) until that session ends, the plugin tells ConsoleX what the session is doing: at most every 30 seconds while it works, and once when it ends. This happens before any delivery. Each update carries the session's tool calls since the task started with their results (the latest 80, shortened, keys and tokens masked), the visible model replies and tool requests in the order they happened (up to 400 entries; the model's private reasoning is never sent), and the messages you typed in that session since the task started (the latest 40, keys and tokens masked). ConsoleX shows them as the run in progress, and the check reads your messages as the request and the rest as evidence. `CONSOLEX_TOOL_EVIDENCE=off` stops the tool calls, results and model replies; your messages are still sent, because the check needs the request. A session in which you never started a task sends nothing.

Masking covers passwords, tokens and keys written as settings (`AWS_SECRET_ACCESS_KEY=…`, `password: …`), passwords inside addresses (`postgres://user:…@host`), `Authorization` and `Cookie` headers, `curl -u user:…`, private key blocks, and issued key formats (JSON Web Tokens, OpenAI, Stripe, GitHub, GitLab, Slack, AWS, Google, Hugging Face). It cannot recognise a secret that has no such shape, so keep those out of a task session.

**Fetched from ConsoleX.** Your task list, a task's method and the Skills it uses, the connection reported by ConsoleX (`$consolex-status`), and check results.

**Sent at `$consolex-login`.** The computer's name, so you can tell computers apart on the approval page and in Settings.

**Sent with `$consolex-save`.** Your messages in the session, the final reply, the model id and the tool records (keys masked). Nothing is sent unless you run the command.

## Settings

| Variable | Effect |
| --- | --- |
| `CONSOLEX_TOOL_EVIDENCE=off` | Do not send the session's tool calls or model replies. The delivery and your messages in the session are still sent. |
| `CONSOLEX_NO_BROWSER=1` | `$consolex-login` prints the link instead of opening the browser. |
| `CONSOLEX_HOME` | Folder for the connection (default `~/.consolex`). |
| `CONSOLEX_SKILLS_DIR` | Where `$consolex-add` installs Skills (default `~/.agents/skills`). |
| `CONSOLEX_RUNS_DIR` | Where isolated runs are created (default `~/ConsoleX`). |
| `CONSOLEX_TOKEN` | A ConsoleX device token to use instead of the saved connection. It is sent only to the ConsoleX API. |
| `CONSOLEX_API_BASE`, `CONSOLEX_APP_BASE` | A self-hosted or development ConsoleX. |

## Limits

- Deliverables are text: the reply, or UTF-8 text files changed since the task started.
- Only tool calls that reach Codex's `PostToolUse` hook count as evidence; hosted tools, subagent steps and images are not captured. Checks that need more come back as "needs review".

## Privacy and support

- Privacy policy: https://consolex.ai/legal/privacy
- Terms: https://consolex.ai/legal/terms
- Issues: https://github.com/EvalsOne/consolex-codex-plugin/issues

## License

MIT. See [LICENSE](LICENSE).

## Stage checks

Staged checks are an optional preview available only to enabled accounts with a paid plan. When a task has stages enabled, Codex submits intermediate text and reads each verdict; a stage that does not pass is reported and the task continues. Stage checks for new runs do not block tool calls. The former speech-generation gate is paused for new runs; runs already admitted under it keep their original behavior. Final delivery checks remain separate.

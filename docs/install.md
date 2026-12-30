# Install Glyphwire

[Select a host and copy commands](https://dmoliveira.github.io/glyphwire/install/) · [Downloads and checksums](https://github.com/dmoliveira/glyphwire/releases/tag/v0.5.0) · [Protocol](protocol.md)

A **skill** teaches the agent how to reply to an explicit menu. A **tool adapter** changes selected tool data before the agent reads it. You can use them independently. Neither rewrites your natural-language prompt or installs a global interception hook.

## Try a verified read

Preview [five outputs from the CLI](https://dmoliveira.github.io/glyphwire/install/#demo) before setup. With [uv](https://docs.astral.sh/uv/getting-started/installation/), run all five in one command.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl glyphwire read --demo
```

After downloading [the standalone CLI](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire.pyz), run `python3 glyphwire.pyz read --demo`. Or use the wheel below and run `glyphwire read --demo`. The read path uses the Python standard library. It works offline and installs nothing into the client. It checks for a missing match, conflicting attempts, an unknown question and a changed source. See the [read guide](reads/README.md) to set up a real snapshot before connecting a host.

## Connect one original CI question

After installing the CLI, [choose your host](https://dmoliveira.github.io/glyphwire/install/#binding) or try this in a trusted directory with Bash or zsh. It stops if the directory already exists.

```sh
(
  set -eC
  mkdir gw-ci
  glyphwire read --example history > gw-ci/events.json
  glyphwire read --example ci-binding > gw-ci/plan.json
  glyphwire config --host codex --name ci-read \
    --reads gw-ci/events.json --bind gw-ci/plan.json
)
```

Review the printed entry before adding it to your client. The tool `verified_read({})` takes no arguments and returns `linux` for this example. A changed question or changed event at startup causes a hold. When you need a new snapshot, generate a fresh entry and restart. See [how to bind the evidence](accuracy/README.md) and [what the tests cover](https://dmoliveira.github.io/glyphwire/accuracy/). The skill is optional for these reads.

## Check a workflow without setting up a model

After installing the wheel, try the bundled two-job example.

```sh
glyphwire read --example jobs | glyphwire read --actions 63 2 --ask 'Which job failed?'
```

Expect `{"status":"answer","value":502}`. Use the [Actions guide](accuracy/README.md#read-a-github-actions-attempt) to fetch a public run or bind an independently verified job list. The **CI question** panel on the [setup page](https://dmoliveira.github.io/glyphwire/install/#binding) generates matching instructions for your host. Use one example at a time because the examples share the same server name.

## Get started

Run in your own project root. The full installation uses [uv](https://docs.astral.sh/uv/guides/tools/) and Python 3.11 or newer. The demo is scripted and offline. The first token-counting command may download public tokenizer vocabularies.

```sh
uv tool install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl"
glyphwire demo
glyphwire install codex --dry-run
glyphwire install codex
glyphwire doctor codex
```

Prefer one target. For Claude Code use `glyphwire install claude`. For an additional distinct location use `glyphwire install codex claude`. The CLI groups repeated targets by their on-disk directory. Restart the session or refresh the host's skills after installing.

**Only need the skill?** Run this once without keeping a CLI on your PATH.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl glyphwire install codex
```

**Already have Python?** Download [glyphwire.pyz](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire.pyz). Replace the path with its download location, or put it in your project and run the following. On Windows a Python 3.11+ launcher can use `py -3` in place of `python3`. No Python packages are required for these commands.

```sh
python3 glyphwire.pyz demo
python3 glyphwire.pyz install all --dry-run
python3 glyphwire.pyz install cursor
python3 glyphwire.pyz doctor cursor
```

For a library and the optional token counters in an existing virtual environment, use pip. The package is distributed through GitHub Releases. The version is pinned in the link.

```sh
python -m pip install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl"
python -m glyphwire demo
```

**No Python?** Download the [skill ZIP](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-skill.zip). Extract the included `glyphwire` directory under your host’s skills directory. For example, Codex should see `.agents/skills/glyphwire/SKILL.md`. Preserve the included `agents/openai.yaml` for Codex. For Claude Code add `disable-model-invocation: true` to the YAML header to match the installed version. A manual copy is unmanaged, so the installer will leave it alone.

### Node.js skill only

With Git, Node.js 22.20+ and npm, [Vercel’s skills CLI](https://skills.sh/docs/cli) can copy the skill. Run from a fresh project. Review the destination and any existing files before confirming.

```sh
npx skills@1.13.0 add dmoliveira/glyphwire --project --skill glyphwire --agent codex --copy --no-telemetry
```

The project-copy test covered `codex`, `claude-code`, `cursor`, `github-copilot`, `antigravity`, `opencode` and `gemini-cli`. A copy check establishes file placement only. This separate installer manages its own copy and lockfile. Use that same installer to update or remove the copy. Do not install over it with Glyphwire. This method tracks the default branch. For a pinned release use the wheel or ZIP above.

For Claude Code, prefer `glyphwire install claude`. It adds the explicit-only YAML setting that a generic skills copy omits. The Node command installs only the skill. The measured MCP filter requires the full Python package.

## Public release checks

For 0.5.0 see the [installation and client evidence](accuracy/reproduce.md#check-the-clients-and-report), [release assets](https://github.com/dmoliveira/glyphwire/releases/tag/v0.5.0) and [checksums](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/SHA256SUMS).

### Previous release · 0.4.0

[Try the five cases](https://dmoliveira.github.io/glyphwire/install/#demo) · [Release 0.4.0](https://github.com/dmoliveira/glyphwire/releases/tag/v0.4.0) · [Published checksums](https://github.com/dmoliveira/glyphwire/releases/download/v0.4.0/SHA256SUMS) · [Tested revision](https://github.com/dmoliveira/glyphwire/tree/05782578eda013968a0996a6f4d4c308f9407b3f)

We downloaded the published files with no GitHub sign-in. These checks cover installation, reproducibility and delivery. See the [model experiments](reads/reproduce.md) for answer quality, token counts and timings.

| What we checked | Result |
|---|---|
| Release downloads | All 24 files matched the published manifest. The downloaded manifest matched the build. |
| Clean source checkouts on macOS and Debian 13 | 229 tests passed on each. Both replayed the recorded experiments. The Debian guest ran on the same physical Mac. |
| Wheel and standalone file | Python 3.11–3.15 on macOS and 3.12–3.13 on Debian, including project paths with spaces. |
| Upgrade from 0.3.0 | Managed skill files were preserved. Installation and removal refused to overwrite a local edit. |
| Installed command-line clients | All [21 verified-read results](../results/reads/clients.jsonl) reproduced across six clients and a second Copilot configuration. A local responder requested each read and inspected the next request. |
| Host configurations | 15 local configuration formats passed a self-test. Each runs the configured command directly. See [host coverage](#host-coverage) for evidence of actual client behavior. |
| Public report | The new [read study](https://dmoliveira.github.io/glyphwire/reads/) passed browser and download checks in Chromium, Firefox and WebKit at 11 widths from 320 to 1440 pixels. |

We also checked the [downloadable Git example](https://github.com/dmoliveira/glyphwire/releases/download/v0.4.0/glyphwire-read-examples.zip) against each of the 13 first-parent changes since 0.3.0 and the combined change. Of 56 questions, 42 answers matched an independent Git diff and 14 were held. In every comparison, “changed Python files” meant different sets depending on whether additions counted. Four more checks held for a symbolic revision, a short ID, a missing object and an empty comparison. These checks overlap and are separate from the [three-project experiment](reads/reproduce.md#frozen-test-on-three-other-projects).

### Try the installer examples

Choose your host on the [setup page](https://dmoliveira.github.io/glyphwire/install/#setup). Open **Connect a verified CI question**. Read the commands before copying them into Bash or zsh. Each creates its own fresh folder, stops if it already exists and prints one local MCP entry. The `uvx` skill-only option uses the standalone download for this separate server.

| Sample | New directory | Expected result |
|---|---|---|
| Exact question on build 72 | `gw-ci` | `linux` |
| GitHub Actions attempt | `gw-jobs` | `502` |
| Explicit filter and receipt | `gw-demo` | `linux` |

Each example binds the read-only tool `verified_read({})`. Keep the producer’s reference independent from real deliveries and remove demo registrations before deleting the files. The test covers 15 installer selections, four setup methods, three examples and two shells. These selections include shared locations. Client integration and model quality are separate checks.

### Repeat the checks

Use a full checkout of `main` containing these post-release checks. Run from its root. The commands below use the local development install for both CLI paths and rebuild the standalone file. To check a release download, pass `--kit /path/to/glyphwire-read-examples.zip` to the [Git test](../scripts/check-git-kit.py). The test compares the ZIP member with the pinned source before running the pinned source.

```sh
make setup
.venv/bin/python scripts/check-git-kit.py
.venv/bin/python scripts/package-release.py --installers-only
npm install --prefix .local/read-tools --no-audit --no-fund playwright@1.66.1
export NODE_PATH="$PWD/.local/read-tools/node_modules"
.local/read-tools/node_modules/.bin/playwright install chromium
.venv/bin/python scripts/check-bound-install.py
```

The [shell test](../scripts/check-bound-install.py) compares the displayed commands with fixed templates and executes only the templates in temporary directories. Use `--shell bash` or `--shell zsh` to exercise one shell. To use separate environments, pass `--cli-bin` with a directory containing the installed CLI, `--python-bin` with the pip environment’s `bin` directory and `--pyz` with the standalone release file. The checks use no provider credentials. They cannot prove an agent will choose the right tool.

## Host coverage

The wheel, standalone script and full MCP demo were exercised on macOS arm64 with Python 3.11, 3.12, 3.13, 3.14 and 3.15. The standalone file and wheel passed on Debian 13 arm64 with Python 3.12 and 3.13 in a disposable VM. The CLI test suite and archived experiments replayed from a clean public clone on both operating systems. Windows and editor UIs remain unverified. These are **project** locations. Discovery can depend on workspace trust, enabled features, version, current directory and the surface you use. The links lead to the host's own guidance. Every target is tested for path placement, planning and removal. Only the explicitly marked rows have a native discovery check. No host speedup is implied.

| Host | Target | Skills directory | Verification |
|---|---|---|---|
| [Codex CLI](https://developers.openai.com/codex/skills/) | `codex` | `.agents/skills` | CLI 0.180.0 found the skill and called both MCP tools. It delivered 12 and 128 records on macOS and Debian. A denied call yielded no data. |
| [Codex app](https://developers.openai.com/codex/skills/) | `codex-app` | `.agents/skills` | Shared path and TOML config. Desktop UI untested. |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude` | `.claude/skills` | CLI 2.1.358 connected and delivered both demo sizes to a local scripted provider in bare mode. Explicit invocation verified on disk. |
| [Antigravity](https://antigravity.google/docs/skills/) | `antigravity` | `.agents/skills` | `agy` 1.6.4 listed the demo and pinned workflow server as enabled in separate trials. Editor untested. |
| [Cursor](https://cursor.com/docs/context/skills) | `cursor` | `.agents/skills` | Installed `cursor-agent` identified itself as Grok 2.0.21 (unified). It listed both demo tools and, separately, `verified_read` for the pinned workflow. Cursor desktop untested. |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `copilot` | `.agents/skills` | CLI 1.0.129 discovered the skill, registered the demo and delivered both fixture sizes in two tool configurations. A local provider supplied scripted replies. |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md) | `deepseek` | `.agents/skills` | Filesystem provider 0.4.0-rc.1 loaded the skill. The headless CLI included it in its model request and delivered both demo sizes to a local scripted provider. |
| [Muse Code](https://meta-models.github.io/muse-code-sdk/1.5/guides/extend/skills/) | `muse` | `.agents/skills` | CLI 1.5.5 validated and listed the project skill. It registered the demo and the pinned workflow server in isolated homes. |
| [OpenCode](https://opencode.ai/docs/skills/) | `opencode` | `.agents/skills` | CLI 2.6.7 listed the project skill, connected and delivered both sizes through a local server. Wait for project initialization before inspecting status. |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `gemini` | `.agents/skills` | CLI 0.74.1 included the skill and delivered both object-wrapped sizes from a trusted temporary project. |
| [Cline](https://docs.cline.bot/customization/skills) | `cline` | `.cline/skills` | Native project path. Editor untested. |
| [Cline CLI](https://github.com/cline/cline) | `cline-cli` | `.cline/skills` | CLI 3.0.77 registered and removed the nested stdio transport. Skill discovery untested. |
| [Mistral Vibe](https://docs.mistral.ai/vibe/code/cli/skills) | `vibe` | `.agents/skills` | Vibe 3.2.9 loaded the exact skill only in a trusted project. The CLI registered and removed the stdio demo. |

See [the delivery checks](delivery.md) for the two fixture sizes and the difference between tool tokens and the whole request. The test provider returned a fixed tool call. No hosted provider was contacted for inference.

Use `shared` for another compatible reader. `all` writes the three supported roots. Some readers search several roots and may show duplicates. For a specific directory, pass `--project /path/to/project`. With `--user`, Glyphwire writes the same relative paths under your home directory. Personal lookup differs between hosts, so confirm that location first.

The [installer](../glyphwire/install.py) avoids clobbering existing or modified skill files. It marks managed files, refuses conflicting directories and links, and preserves extra files during removal. A bundled symlink in the source checkout already supplies the skill there. Use a different project to try installation from a wheel.

## Ask for one proposal

Select the skill in the host's skill picker or invoke it explicitly, for example `$glyphwire` in Codex or `/glyphwire` in Claude Code. Try this read-only request.

```text
Use the Glyphwire skill. Do not open files or run tools.
Reply with one code from this menu.

RA | src/cart.py
RB | src/billing.py
H  | none of these or no permission

Which file handles billing?
```

Expect `RB`. Replace billing with payroll and expect `H`. A skill alone cannot force exact syntax. Host code can issue [one-time offers and validate replies](integration.md). A valid code can still be the wrong answer. Always check access and intent independently. Normal conversation continues outside an explicit menu.

## Local MCP servers

If your host accepts a [stdio MCP server](https://modelcontextprotocol.io/specification/latest/basic/transports), the optional `glyphwire mcp` command can wrap an existing local server. Confirm that you already trust the executable. The wrapper passes your chosen executable and arguments to a subprocess with no shell. It inherits your environment. Nothing here configures or starts an unrelated service.

**No clone needed.** With the installed CLI, run this from a clean directory. The sample server is included in the package. The first token count can fetch public vocabulary data.

```sh
glyphwire selftest --host codex
glyphwire config --host codex --demo
```

`selftest --host` generates and parses a fresh demo entry, then runs its exact stdio command with a 60-second tokenizer allowance. It keeps the connection open until the final reply, with a 105-second limit for the exchange. It never launches your client or reads existing MCP settings. `client_launched: false` is expected. The standalone `selftest` uses the generic configuration.

Expect `"status":"pass"`, `"failed_test_id":7`, 183 → 100 `o200k_base` tool-content tokens and zero model calls. With `--host gemini` the demo wraps the records inside a JSON object and measures 185 → 102. The test exchanges initialization, ping, discovery and tool messages through the actual stdio wrapper. It checks the unmodified control and exact restoration. These counts cover just the sample tool text. They exclude model framing and tool schema costs.

`config` prints a single proposed entry and leaves settings untouched. Replace `codex` with your client. Merge only the generated server into its existing configuration. Preserve current entries, environment, approval rules, working directory and tools. Use unique names. Refresh the client, check the new server, then ask it to call `original` and `checks`. Both return the same twelve synthetic CI records and the only failure has ID 7. Remove the demo entry when done.

| Generator | Format and host reference |
|---|---|
| `codex`, `codex-app` | [Codex](https://developers.openai.com/codex/mcp/) TOML `[mcp_servers.glyphwire]` |
| `claude`, `gemini`, `muse` | [Claude Code](https://code.claude.com/docs/en/mcp), [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/), [Muse Code](https://meta-models.github.io/muse-code-sdk/1.5/guides/extend/mcp-servers/) JSON `mcpServers` |
| `antigravity`, `cursor`, `cline` | JSON `mcpServers`. Check the [Antigravity](https://antigravity.google/docs/mcp/), [Cursor](https://cursor.com/docs/context/mcp) or [Cline](https://docs.cline.bot/mcp/configuring-mcp-servers) settings for your version. |
| `copilot` | [Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers) JSON with local type and explicit tool list |
| `vscode` | [VS Code](https://code.visualstudio.com/docs/copilot/customization/mcp-servers) JSON `servers` with stdio type |
| `opencode` | [OpenCode v2](https://opencode.ai/docs/mcp-servers) JSON `mcp.servers` and argv array |
| `cline-cli` | Cline CLI 3.0.77 JSON `mcpServers` with a nested `transport` object |
| `vibe` | [Vibe](https://docs.mistral.ai/vibe/code/cli/mcp-servers) TOML `[[mcp_servers]]` |
| `deepseek` | [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages) overlay containing the stdio MCP client plugin. The CLI accepts the generated JSON as a YAML patch. |
| `generic` | JSON `mcpServers` for manual mapping. Verify the receiving schema first. |

The default command uses the installed Python interpreter, which works without your interactive shell's PATH. Use a persistent installation for this. Recreate the entry if you move or remove the environment. Pass `--use-path` only if the client can resolve `glyphwire`. Absolute paths in this output belong in local settings. Never commit credentials or private paths.

**Gemini CLI server names.** Use the default `glyphwire` or a hyphenated alias such as `project-api`. [Gemini's configuration guide](https://geminicli.com/docs/reference/configuration/) warns that underscores in a server alias can cause its permission rules to identify the wrong server. Glyphwire rejects underscores in Gemini server aliases. The tool's own name, such as `find_symbol`, is a separate field. The Gemini demo uses `{"checks":[...]}` because 0.74.1 rejected the bare JSON array during validation. Its `selftest --host gemini` reports 185 → 102 tokens. For another server that encounters this behavior, arrange an object result at the source. The demo workaround never changes an existing server's response schema.

### Use your host’s own format

Choose one of these commands to print a demo entry. They do not edit settings. Existing MCP servers, project trust and approval rules remain under your control.

```sh
glyphwire config --host codex --demo --required
glyphwire config --host vibe --demo
glyphwire config --host cline-cli --demo
glyphwire config --host deepseek --demo
```

- **Codex.** A cold optional server missed the first request on a fresh Linux VM. Use `--required` only for a dependency that must be available at startup. An unavailable required server can stop startup. See the [startup and approval controls](https://developers.openai.com/codex/mcp/). A headless client can still decline the call when permission is missing.
- **Mistral Vibe.** Merge only the generated array entry into Vibe's TOML settings. The skill must be loaded in a trusted workspace.
- **Cline.** Use `cline-cli` for the nested transport form used by the CLI and `cline` for the editor. Both install the same skill.
- **DeepSeek Harness.** Save the generated array as a new local `.yml` file. Check it in your chosen profile with `dsh --profile headless --patch ./glyphwire-mcp.yml --dump-config`. Supply that same `--patch` when using this profile. Keep the local file out of version control because it can contain absolute paths. Only the separate test runner configures a model endpoint.

### Resolve exact names in your project

For a trusted Python project, substitute your files and name. The first command checks one name and exits. The second prints an optional `find_symbol` server. Neither requires a tokenizer.

```sh
glyphwire symbols --name Cart src/cart.py tests/test_cart.py
glyphwire config --host codex --name project-api --symbols src/cart.py tests/test_cart.py
```

Only the operator can choose files. The server parses direct top-level definitions once at startup. A missing or ambiguous result only applies to those files. Restart after edits. Read the [scope, limits and two-client checks](symbol-tool.md). For arbitrary prose or responsibility questions, use ordinary code search.

### Adapt a real read-only server

Measure representative data on your machine first. The meter prints only summary values, including the median and 95th percentile of the warmed conversion. It cannot predict the model response. Use a log you are authorized to read.

```sh
glyphwire measure --format labels --repeat 30 < jobs.log
glyphwire config --host claude --name ci --tool jobs=labels -- /absolute/path/to/server --stdio
```

Replace the server, flags and `jobs` with actual values. Keep the server's old settings and wrap its launch command. The wrapper leaves requests and tool definitions intact. Each `--tool` allows one exact name to change. Start with one read-only tool and a matched control. Only the named tools are eligible for compaction. The wrapper does **not** restrict what a client is allowed to call.

| Policy | Expected data | When to leave it alone |
|---|---|---|
| `jobs=labels` | Repeated fixed-width log records with space-separated fields and LF endings. Shares constants, keeps changing labels and tries exact runs. | Unrelated prose, irregular logs and any case that fails your task checks. |
| `lint=fields` | Arrays of uniformly shaped JSON records with nested keys and shared values. [Diagnostic example](diagnostics.md). | Nested arrays, varying field order, literal dots in keys or a client that requires the original shape. |
| `events=log` | Adjacent identical lines, including their endings. | Unique lines with no measurable benefit. |
| `events=jsonl` | One JSON object per line. | A consumer that needs original line bytes or numbers as exact strings. |
| `checks=json` | JSON objects and arrays with repeated keys. | Raw text signatures or a downstream parser expecting the original layout. |
| `entries=lookup` | An ID table from a tool that already accepts a single typed `where` condition. Every row is retained. | Missing, ambiguous or invalid hits keep their original text. For just an ID, use `glyphwire lookup` instead. |

The bridge loads the tokenizer in the background. The first eligible result waits up to five seconds by default. Pass `--startup-wait 15` to `glyphwire config` or `glyphwire mcp` before the server separator to adjust this between 0 and 60 seconds. While the counter is unavailable the original response passes through. Run `glyphwire vocab read` to populate the tokenizer cache and `glyphwire selftest` to verify the installation. Keep the bridge alive during a session to amortize startup. `--stats` reports the compacted content counts on stderr. Standard output carries only JSON-RPC.

The bridge pairs request IDs with outgoing `tools/call` names. It edits only one successful, plain [text content block](https://modelcontextprotocol.io/specification/latest/server/tools). Structured content, errors, annotations, multiple blocks and unknown or canceled calls pass unchanged. Ambiguous frames or excess pending requests disable rewriting for that session. This covers newline-delimited local stdio only. Keep the original output available. Never wrap a result whose consumer needs a particular schema, a signature, source formatting, or an exact transcript.

## Check and undo

```sh
glyphwire doctor codex
glyphwire uninstall codex --dry-run
glyphwire uninstall codex
uv tool uninstall glyphwire
```

`doctor` checks local files. It cannot inspect another app's loaded state. Removal of a shared `.agents` copy affects all readers using that same copy. Remove skills before removing the CLI. For a manual ZIP, remove only the folder you put there. To undo MCP integration, restore your original command and argument list.

See [repeatable client checks](reproducing.md#client-checks) for disposable projects, installed client prerequisites and exact commands. See [the results](results.md) before applying a format to real data. Include all baseline successes and no-match cases.

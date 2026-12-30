# Setup

Connect Enterprise AI Superpower to one workspace origin at a time. The macOS runtime provides Glance, chat and the shared client for the workspace tools. Existing installations can switch sites without reinstalling. Use the exact site in the address bar. Switching closes local connections on the previous site. A different site can ask for a separate sign-in.

```sh
sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh" start --origin https://enterprise.superpowerapplications.com --port 4184 --no-open
sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh" status
```

If Glance and chat both fail after a domain change, run the startup command shown on the affected site, allow local network access if prompted and choose Reconnect. A healthy status for another origin cannot connect this tab. Glance runs in an isolated local frame and requires no chat provider login.

## Install and update

Install and update the Skill through GitHub with npx skills. The Rust runtime is downloaded independently from the signed HTTPS release channel. Installation needs Node.js/npx; runtime lifecycle scripts need Python 3.9+, curl and OpenSSL. Chat additionally requires the user's installed and signed-in Codex CLI. Python SQL DataFrame imports require pandas in the caller's interpreter (`python -m pip install -r <registered-skill-entry>/requirements-analysis.txt`); terminal SQL commands remain dependency-free.

```sh
npx --yes skills add kwgjjeffrey/enterprise-ai-superpower --global --agent codex --skill enterprise-ai-superpower --yes
sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh"
```

To check for and install a Skill update, use `npx --yes skills update enterprise-ai-superpower --global --yes`, then run setup again. The next CLI invocation also prepares a missing or mismatching runtime. The signed runtime installer preserves the npx-owned Skill directory and registration; runtime data stays in its external store.

In a normal terminal, run `sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh"`. It checks the installation, opens Enterprise AI and starts the runtime. Repeating it reuses a healthy matching runtime. A conflicting port is reported with the owning process when available.

Use `"${ENTERPRISE_AI_PYTHON:-python3}" "$HOME/.agents/skills/enterprise-ai-superpower/setup/scripts/manage_skill_installation.py" check` to inspect the signed runtime channel. It does not replace the npx Skill update check. Legacy signed-bundle installations retain their `upgrade` and `rollback` recovery commands. An npx-owned Skill is updated or pinned through npx; runtime recovery does not overwrite it. After a runtime update, run start or restart to load the selected components. start reuses an exact matching daemon and restarts its own older components or prior origin/port configuration.

Use `start`, `status`, `stop` or `restart` for the runtime lifecycle. `start --no-open` starts in the background without opening another browser tab. `start --foreground` keeps the process attached for diagnosis. Search, view and action scripts install or start a missing runtime before execution. The first authenticated request opens the application connection page; sign in and connect there. A live runtime is stopped only when its process identity matches the saved discovery record.

Each command prints the installed Skill and runtime versions. Download, validation or activation failure preserves the current installation and reports an error. If setup reports a Skill-version mismatch, update that Skill through npx first; it never replaces a different directory automatically.

A remote connection failure is separate from runtime startup. An error with `runtime.status: running` means the local process answered; inspect the reported stage and service rather than repeatedly restarting it. The runtime retries temporary read failures and connections that failed before sending. It preserves saved login grants on network, hosting-block and unexpected-response failures. After an ambiguous write or token-refresh timeout it does not replay the request automatically.

Release downloads can recover through this publisher's official GitHub Release mirror. The pinned manifest signature, component checksums and atomic activation checks apply to mirror bytes too. No TLS verification is disabled and no application token is sent to the mirror.

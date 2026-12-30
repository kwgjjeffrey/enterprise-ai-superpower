# Enterprise AI Superpower

Use your Enterprise AI workspace from a local agent on macOS. Browse and edit Docs, Sheets and task lists, check Calendar availability, find colleagues, work with Messages, use Agent Apps and manage recruiting records. Glance opens a read-only file browser on your Mac.

The [Skill](skills/enterprise-ai-superpower/SKILL.md) includes [actions and SQL](skills/enterprise-ai-superpower/action), [Semantics](skills/enterprise-ai-superpower/semantics), the [page and table builder](skills/enterprise-ai-superpower/builder), [recruiting workflows](skills/enterprise-ai-superpower/recruiting), [setup](skills/enterprise-ai-superpower/setup) and the shared client. The [signed release](https://github.com/kwgjjeffrey/enterprise-ai-superpower/releases/latest) ships the compiled Rust runtime for Apple silicon and Intel Macs, including Glance and the native picker.

## Connect a Mac

Use Python 3.9 or newer, curl and OpenSSL. Chat also requires a signed-in local agent such as Codex. Run this command in Terminal.

```sh
curl -fsSL --proto '=https' --proto-redir '=https' https://github.com/kwgjjeffrey/enterprise-ai-superpower/releases/latest/download/install.sh | sh -s -- start --origin https://enterprise.superpowerapplications.com --port 4184 --no-open
```

Open [Enterprise AI](https://enterprise.superpowerapplications.com), sign in and allow local network access if prompted. If the connection panel is already open, choose **Reconnect**. The first authenticated operation asks you to connect this Mac. The local service accepts one configured site at a time.

## Install with npx skills

If you manage Skills with Node.js, use this installation method. To replace the early one-file entry, run the same add command again.

```sh
npx --yes skills add kwgjjeffrey/enterprise-ai-superpower --global --agent codex --skill enterprise-ai-superpower --yes
sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh" start --no-open
```

## Check and update

```sh
sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh" status
sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh" check
```

For an npx installation run `npx --yes skills update enterprise-ai-superpower --global --yes`. For a signed bundle run `sh "$HOME/.agents/skills/enterprise-ai-superpower/setup.sh" upgrade`. Run setup again to load the selected components.

[Distribution metadata](distribution.json) records the source revision and hashes. The installer verifies the signed manifest and component checksums. User settings, grants and files stay outside the distributed packages.

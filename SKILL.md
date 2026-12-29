---
name: enterprise-ai-superpower
description: Work in Enterprise AI with connected Docs, Sheets, Calendar, Messages, Directory and recruiting records. Use for workspace links, authorized data lookups and actions in the user's connected application.
---

# Enterprise AI Superpower

Use the user's connected workspace and the registered client. Keep the current account, tab and record context. Do not infer access from an object link.

## Connect

Locate the client at `${RECRUITMENT_SKILL_DIR:-$HOME/.agents/skills/recruitment-superpower}`. If it already contains `SKILL.md`, use that installation directly. The compatibility path preserves the user's existing runtime, sign-in and history.

If the client is missing, run the published installer on the user's Mac with their approval.

```sh
curl -fsSL --proto '=https' https://github.com/kwgjjeffrey/recruitment-superpower/releases/latest/download/install.sh | sh -s -- start
```

If setup requests a browser connection, ask the user to sign in and connect the workspace. Never request tokens in chat.

## Work in the workspace

1. Read the registered client's `SKILL.md` and follow its command and authorization rules. Use its `semantics/SKILL.md` for discovery and `action/SKILL.md` for execution.
2. For a workspace reference, inspect the exact object through the authorized view contract. For an unfamiliar app, discover the available contracts first. Preserve their original asset paths.
3. Resolve the intended record before editing. Use only actions available to this connection. If access or a capability is missing, explain what is unavailable.
4. Check the returned record or read it back. Report the outcome and the workspace link when available. After an ambiguous write failure, inspect the record before retrying.

For setup, upgrades or rollback follow the client's `setup/SKILL.md`. Update this entry independently with `npx --yes skills update enterprise-ai-superpower --global --yes`.

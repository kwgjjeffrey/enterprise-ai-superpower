# Actions

Run `action/invoke_asset.py PATH` for a bound page or a zero-argument function. Add `--params JSON` to supply inputs, including SQL for a table. The command returns `path` and `data`. For an unknown asset use the [Semantics commands](../semantics/SKILL.md) first.

## Local Agent App operations

For an installed app use its registered Skill. Otherwise inspect the named operation under `local` with [Semantics](../semantics/SKILL.md). Call it on the shared host with `python3 action/invoke_asset.py local/PUBLISHER/APP/OP --params '{}'` from this Skill's root. Use the exact declared parameters. Local reads work with no open Page. Keep writes explicit and verify the result before retrying. The installed Agent App Builder manages interval jobs separately.

## Team actions

In an Agent Orchestration draft choose a Bash command step for a deterministic lookup, calculation or exact handoff. Set `agentKey` to `script`, supply `scriptName` and `script` and omit Agent instructions, Skills and preloads on that step. Use a published App operation when it already implements the rule. Never copy a business formula, example answer or secret into the command. The saved command runs on the assignee's Space runtime with Superpower 0.3.13 or later. Its entire standard output becomes the result visible to authorized recipients, including whitespace. Emit only the intended result, using `printf` without a newline for an exact token. Blank output gives no handoff. Errors stop the step. No model rewrites the result.

Use an Agent step for judgment or writing. Its optional preloads are private inputs. Use the existing inputs and event variables below for either step kind. Keep all decisions to save, run or accept with the person reviewing the plan.

## Team preloads

On a Team draft, inspect the registered App instructions and use `semantics/view_semantics_asset.py local/PUBLISHER/APP/OP` to verify its read operation. Use the real publisher, App and operation names. Use portable paths so another participant can run the command on their own computer. Leave the command in the form for review. Do not execute it while drafting.

For example, a lookup can receive a parameter named `room` from the event subject or from the first required handoff.

```bash
"$ENTERPRISE_AI_PYTHON" "$ENTERPRISE_AI_SKILL_DIR/action/invoke_asset.py" local/PUBLISHER/APP/OP --event-param room subject
"$ENTERPRISE_AI_PYTHON" "$ENTERPRISE_AI_SKILL_DIR/action/invoke_asset.py" local/PUBLISHER/APP/OP --handoff-param room 0
```

These optional flags in Superpower 0.3.9+ read `EA_EVENT_JSON` and `EA_INPUTS_JSON`. The index follows the selected inputs of this step. Each flag may be repeated for different parameters and combined with fixed `--params`. A missing input or duplicate parameter stops the command before invocation. Bind values only to data parameters. Keep code, action names and query text under the reviewer's control. The result has `path` and `data`. The installed Skill supplies the interpretation. Other commands can read the same environment directly.

## Page

Apply the parent page's business-state rules before following a write-form link. When the user has supplied the relevant state and the known contract rules out the change, explain that limit without opening a draft or trying a save. A rejected call is not the way to verify a rule already known. Read the actual record only when a missing fact can change that decision; do not substitute another mutation for the requested one.

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_asset.py" recruitment/talent/list --params '{"availability":"open"}'
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_asset.py" recruitment/talent/list
```

Every call needs the page asset path. The conversation binds the account and tab. Omit params or pass `{}` to read the bound page. This never navigates or submits and returns `PAGE_NOT_ACTIVE` if closed. Supply `{"open":true}` to open a blank target. A nonempty field patch opens the page if necessary and merges into its draft. Set `section` inside params to choose a section. Use `--instance` only to select a connected standalone runner for that page.

To execute an operation, put its name in the **`action` key inside `--params`**. It is neither a CLI option nor a view name. A create/edit draft uses `"action":"save"`:

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_asset.py" recruitment/talent/create --params '{"name":"Example Candidate","phoneE164":"+15555550101","resume":{"summary":"Relevant recruiting summary"},"tags":["Referral"],"action":"save"}'
```

This creates one Talent and returns its identifier. Without `action`, the same request only fills the visible draft. To inspect before execution, add `"submit":false`; later send `{"action":"save"}` to the same explicit asset. A form such as `record_test` is a separately addressed page linked from its parent; use that form's declared `save` action. Reopen a page that exposes the saved fields after a mutation; never infer persistence from a draft response.

Named `actions` are explicit operations on the page. Supply their name in the flat `action` parameter. To use a writable form, follow its declared asset path: parameters fill the visible draft without saving, and `action: save` persists it. Read the draft first only when inspection is needed. Nested object patches retain omitted values; arrays replace the whole array. Resolve form choices when a supplied label still needs an assignable value; reuse an already-established value without a second lookup. Dynamic `choices` instructions tell you how to open/fill the declared form when needed, then use `invoke_asset.py` for its current loaded options and which value to assign. `requires` lists values needed before the declared operation can execute.

For an observation, `data` holds the actual page state and observed parameters. For an executed action it holds the receipt. Check the receipt before deciding whether to reopen the record. Never switch tabs to recover an interrupted operation.

Reuse a current observation instead of reading the same state twice. A filter-change reply already contains the loaded rows for those filters; another identical read is useful only when it resolves uncertainty. On create/edit pages, read original values directly there. When a named action has all required fields and known choices, submit them together instead of opening and rereading a preview. For an additional activity, explicitly use the metadata's create value for its record identifier; a populated current editor may otherwise refer to an existing record.

## Function

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_asset.py" recruitment/api/jobs/list --params '{"status":"open"}'
```

Supply the function asset and a JSON object matching its input schema. Semantics resolves method, URL and parameter locations; the daemon injects authorization and executes the HTTP request. The function description and `effect` explain whether it reads or changes data. The returned dictionary contains `ok`, HTTP `status` and `data`.

## Table

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_asset.py" recruitment/tables/talent --params '{"sql":"SELECT name, location FROM \"recruitment/tables/talent\" LIMIT 10"}'
```

Use a single read-only SELECT referencing the named asset. Quote logical paths as table identifiers. All joined tables must be authorized and use one data source. The service limits results to 200 rows and execution to five seconds. Check truncation before drawing conclusions.

## Python

Import `invoke` from `action.invoke_asset` in the registered Skill. Use `invoke(path, params)` for any capability. Omit params for current page state. An interrupted write may have succeeded. Check its result before retrying.

## Legend ability · deprecated

Existing automation can keep using `invoke_a_page.py`, `get_page_state.py`, `call_a_function.py` and `run_sql.py` during migration. These commands will be retired. New work uses `invoke`. The legacy Python `action.run_sql.run_sql` adapter still returns pandas DataFrames.

# Semantics

Use the [Talent and Application page map](../recruiting/SKILL.md) for ordinary recruiting work. Inspect the authorized live contract through the local runtime; search is fallback discovery.

## Choose a capability

Run `semantics/search_semantics_assets.py QUERY` for unfamiliar capabilities. Run `semantics/view_semantics_asset.py PATH` to inspect parameters, constraints, effects and results. Use the semantic path when present, otherwise the catalog asset path. Pass record identifiers, selection and revision to `action/invoke_asset.py PATH --params JSON`. Skip discovery when the inputs are known.

For a concrete record by name, run the following command and use the chosen hit’s `invoke.path` and `invoke.params`. Check ambiguous hits before acting. Talent search uses `hcm/recruitment/talent/search` with `q` and optional filters.

```sh
"$ENTERPRISE_AI_PYTHON" "$ENTERPRISE_AI_SKILL_DIR/action/invoke_asset.py" primitive/search --params '{"q":"Budget","scope":"docs"}'
```

## Work from an inline reference

Use the attached reading first. The host already invoked its read function. `Source` gives the exact path and params. Preserve the selected text or rectangle. Follow `Continue` with the original selection, revision and cursor. If the version changes, obtain a fresh reference. Use `Related` or `references[].invoke` to follow a linked record. `Asset` and `assetPath` name capabilities for `view_semantics_asset.py`. An inline mention matches the attached reading by its turn-local key. Only the read call identifies the data.

| Capability | Inputs |
| --- | --- |
| `office/sheet/read` | `id` for the saved workbook, `tabId` for a worksheet, `range` for a cell or rectangle such as `C6:E6`. For long cells use `cell` and `field` with `input` or `display`. |
| `office/docs/read` | `id` and optional zero-based Unicode scalar `start` and exclusive `end` |
| `office/task-list/read` | `id` and optional `taskId` |
| `office/chat/read` | `id` for the preview, `part` for `messages` or `members`, or `userId` for one member |
| `office/message/read`, `office/attachment/read` | `chatId` and message `id`. Only message text accepts `start` and `end`. |
| `office/user/read`, `office/event/read` | Account or event `id` |
| `hcm/recruitment/talent/read` | Candidate `id`, optionally `part` set to `applications` |
| `hcm/recruitment/application/read`, `hcm/recruitment/job/read` | Application or job `id` |

To change saved content inspect the separate `office/docs/edit`, `office/sheet/edit` or `office/message/edit` function. A read or mention gives no authority to edit. For live selections and drafts invoke the open editor page with no params.

## Calendar

Use `office/calendar/read` with an account `id` or omit it for yourself. Date bounds `from` and `to` are paired, with an exclusive end. The default is seven local days of merged busy time.

To find shared openings, call the Calendar function once with the distinct calendar addresses and minimum minutes. Include your own calendar only when participating. No preliminary calendar reads are needed.

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_asset.py" recruitment/api/calendar/find_free_slots --params '{"calendars":["sem://calendar/me","sem://calendar/users/kai"],"minutes":45}'
```

Optional `from`, `to`, `startTime`, `endTime` and `timeZone` override the next seven dates (weekends included), 09:00–18:00 in the client's time zone. The function returns maximal free windows with UTC offsets. It does not book a meeting.

## Discover local Agent App operations

From this Skill's root run `python3 semantics/view_semantics_asset.py local` to list the connected account's active Skill-callable functions. Search within them with `python3 semantics/search_semantics_assets.py local/stock --type function`. Use the returned `local/PUBLISHER/APP/OP` with `view_semantics_asset.py --show full` for the effect and exact inputs. These contracts live on this device. Page-only and scheduler-only operations remain private to their callers.

## View pages and their sections

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/semantics/view_semantics_asset.py" recruitment --type page
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/semantics/view_semantics_asset.py" recruitment/applications/detail --section test
```

A directory returns `entities`: page addresses and descriptions, with their sections and form links. A section is a parameter of its owning page, not a separately addressed asset. Talent detail has Resume and Notes. Application detail has Resume and its recruiting activities. `--section` narrows the metadata returned for inspection; when operating the page, put `section` inside invoke's `--params`.

Choose the smallest definition needed for the task. A page summary already contains its sections: reuse those definitions if they were returned earlier. Do not fetch that page and its selected section in parallel, or fetch the section again merely to confirm the same metadata. Linked forms have their own contracts and still need inspection before use. Re-read when a response was truncated, a required field is missing, or an actual version/contract change requires it.

Page input descriptions explain how to supply values. `returns` maps actual result paths to their business meanings, without output types or JSON Schema wrappers. The actual invoke reply remains the source of truth. `items[].education[].school`, for example, means each displayed candidate's schools. IDs are navigation/edit locators only where needed.

When a parameter has dynamic choices, its `choices` instruction tells you to invoke that page without saving and read the specified `state.options` collection. Each entry has a displayed label and an assignable value. Use the same page/record identity when retrieving choices and filling them; a bare browser-state path is not a data-source API.

Follow `forms[].asset_path` to inspect and open a writable form. Fill it without `action` to inspect a draft; add `action: save` to persist. Inline operations such as changing the current stage remain named page actions.

`--show full` reads the whole authoritative metadata file, including invocation bindings, for diagnostics. Output defaults to YAML; `--format json` is optional for programs. Python `view(asset_path, show='summary', type_=None, section=None)` returns a dictionary. No catalog snapshot is bundled in the Skill.

## Search an unfamiliar capability

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/semantics/search_semantics_assets.py" 'interview scheduling' --type page --mode keyword
```

Search returns addresses, types, descriptions and scores. Inspect the matching page/API/table before acting. Setup and authorization are automatic; [Setup](../setup/SKILL.md) covers recovery.

When no operation fits, use the relevant authorized catalog to decide what is exposed; do not treat a search result as exhaustive. Continue discovery only to answer a concrete remaining gap, not to repeat near-identical queries. State which capability is not exposed in the inspected scope. A failed request, an inaccessible asset, an empty catalog and zero search matches are different observations; preserve the actual distinction.

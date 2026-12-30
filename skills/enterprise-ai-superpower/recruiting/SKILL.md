# Recruiting

Use the connected workspace for Talent, Applications, Jobs, Leads and recruiting tasks. Verify each requested change against the saved record.

## Check whether the requested operation applies

Before choosing a write workflow, combine the business state the user has already given with the relevant contract's rules. Read the smallest contract that can decide whether the operation is allowed; resolve record IDs only if that decision still needs the actual record. If a known state makes the requested operation unavailable, explain the restriction and end the turn. Do not discover or open a write form to test a restriction already established by the contract. Offer an alternative without executing a different change on the user's behalf.

## Choose the recruiting workflow

For a user-built page (`users/.../pages/...`), use that page's own contract. When the user refers to the current custom page or names a page absent from the map below (for example, Talent Explorer), read `"$ATS_PAGE_BRIDGE/context.json"` to identify it, inspect that asset, and invoke it. Do not substitute a built-in recruiting page just because it displays similar data. Builder is needed to create or publish pages, not to operate an already published page.

Use this page map for ordinary recruiting tasks. Do not start by searching for familiar recruiting pages.

| User's task | Entry asset | Continue to |
|---|---|---|
| Find a person; filter the talent pool | `recruitment/talent/list` | `recruitment/talent/detail` using the returned Talent ID |
| Find applications; inspect recruiting progress | `recruitment/applications/list` | `recruitment/applications/detail` with the returned Application and Talent IDs |
| Inspect a job or its candidates | `recruitment/jobs/list` | `recruitment/jobs/detail` |
| Create a person or job | `recruitment/talent/create` or `recruitment/jobs/create` | The corresponding detail page using the saved ID |
| Edit a person or job | `recruitment/talent/edit` or `recruitment/jobs/edit` | Resolve its ID from the corresponding list, then read the original editor fields |
| Add a person to a job | `recruitment/talent/detail` | Follow its add-to-job form link; the form supplies eligible Job choices |
| Find a Lead | `recruitment/leads/list` | `recruitment/leads/detail` using the returned Lead ID |
| Read or record Lead communication Notes; convert a Lead | `recruitment/leads/detail` | Its linked Note or conversion form, when its business rules allow the operation |
| Create a Lead or edit its profile fields | `recruitment/leads/create` or `recruitment/leads/edit` | Profile fields such as name, contact details and company; communication Notes belong to the detail workflow |
| Review assigned recruiting tasks | `recruitment/tasks/list` | The linked candidate and Application |
| Configure offices and meeting rooms | `recruitment/settings/offices` | Its declared actions |

**Talent and Application share the visible detail interface, with distinct business page identities.** `recruitment/talent/detail` owns the person's resume, shared Notes and application choices. `recruitment/applications/detail` owns the selected job's stage, resume evaluation, test, interview and offer. Application detail needs both `id` (Talent ID) and `applicationId`; obtain them from the list or the Talent's application choices. Notes always belong to the Talent.

For a create-and-apply task, create the Talent, then follow the Talent detail's add-to-job form link. That form already supplies the eligible Jobs: resolve the requested Job from those choices instead of discovering a separate Job-list workflow first. The same principle applies to interviewer and other form-owned choices. Use one authoritative choice source. If an assignable identifier has already been established, reuse it rather than looking it up again. This does not replace ordinary Job browsing/editing workflows.

For a new Talent, use the create contract directly. Its normal save reports an existing phone without modifying that profile; an unrelated list contract is not a phone-availability check. For an existing person, a name is a lookup, not a unique identity. If multiple records match, report the ambiguity and ask for the missing identifier before opening a recruiting form or submitting a change. End this turn with the clarification question in the Chat response; continue when the user replies, rather than keeping the turn alive waiting for an answer.

Match the depth of the answer to the request. For a browse/filter request, report the list's actual matching rows and the facts it exposes. Do not add extra biographical claims that require opening every resume just to substantiate your expanded answer. A keyword match is a search result, not proof of an unstated capability. Read details when the user asks to inspect a background or a requested condition cannot be decided from the list and its search contract, such as duties belonging to the same work-history entry. Keep that necessary verification; do not replace it with a guess to save calls.

Map the requested search focus to the fields the contract provides. When `q` searches names, companies or roles, switching to one of those search targets replaces `q`; keeping the other filters means retaining the other parameter keys, not restoring the previous value of the search being changed. Do not report company search as unavailable merely because the page uses a shared search box. If the user explicitly requires an intersection with the old keyword, check the declared search capabilities instead of silently dropping a condition or presenting a manually selected subset as an applied page filter.

Select a displayed section with the page parameter `section`, such as `section: test`. A section is not an asset and has no separate address. Read the page contract when several sections are needed, or use `view ... --section test` for one section. Choose the needed scope once: if an earlier response already contains that section's definition, reuse it instead of reading the whole page and the same section again. Follow its `forms[].asset_path` and read that form's contract before writing; do not construct form addresses. On a form page, filling parameters opens/fills the visible draft, and `action: save` submits it. Use an activity record's ID only to reopen that particular record for editing; do not confuse it with the Application ID.

Check the requested values against the form contract before submitting. If a value is outside a declared range or does not match an allowed value, explain the mismatch and ask for a corrected value; do not knowingly submit an invalid draft or silently change the user's value. Read the relevant form definition before doing record lookups that cannot affect this decision.

```sh
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/semantics/view_semantics_asset.py" recruitment/talent/list
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/get_page_state.py" recruitment/talent/list
"${ENTERPRISE_AI_PYTHON:-python3}" "${ENTERPRISE_AI_SKILL_DIR:-$HOME/.agents/skills/enterprise-ai-superpower}/action/invoke_a_page.py" recruitment/talent/list --params '{"q":"Benji Park"}'
```

To inspect the available page map, view `recruitment --type page`. It lists pages, their sections and linked form pages. Search is a fallback for capabilities not identified by the map or catalog, especially unfamiliar APIs and tables. The commands and page rules here are sufficient for the ordinary page workflow: do not open both module guides as a prerequisite. Read [Semantics](../semantics/SKILL.md) only for discovery or metadata options not covered here; read [Actions](../action/SKILL.md) for Function/SQL commands or execution behavior not covered here. Search and view print YAML; Python imports return dictionaries.

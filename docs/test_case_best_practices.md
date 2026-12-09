# Test Case — House Standard

Reference for how a test case gets written here. Update this file as the standard
changes — it is read fresh on every run, so a correction here applies to every project
from that point on.

## Fields every test case carries

| Field | Notes |
|---|---|
| ID | Stable, never reused once assigned (e.g. `TC-LOGIN-014`) |
| Title | One line, states the behaviour under test, not the mechanics ("Login fails with an expired password" not "Test login case 14") |
| Preconditions | State of the system before step 1 (logged out, test account exists, feature flag on, etc) |
| Test steps | Numbered, one action per step, written so someone unfamiliar with the feature can execute it without guessing |
| Test data | The actual values used, not "valid data" — if a step needs a value, name it |
| Expected result | Per step if the step has an observable outcome, and always a final expected result |
| Test type / tags | See tag list below — a case can and often should carry more than one |
| Severity | Impact if this fails in production (see scale below) |
| Priority | Order of execution / fix urgency (see scale below) |
| Linked user flow / requirement | Traceability back to where this case came from |
| Platform | web / api / database / mobile / cross-browser / cross-device, as applicable |

## Tags (apply as many as genuinely fit — don't under-tag)

- `smoke` — the small set that proves the build isn't broken
- `sanity` — quick, narrow check after a small fix, before full regression
- `regression` — re-verifies previously working behaviour isn't broken by a new change
- `functional` — the core behaviour-matches-requirement case
- `negative` — invalid input, wrong order of operations, unauthorized access, bad state
- `edge_case` — boundary of normal usage that isn't a pure numeric boundary (e.g. last
  item in a cart, first login after account creation, exact session-expiry moment)
- `boundary` — numeric/length/range edges specifically (min, max, min-1, max+1, 0,
  empty string, empty list)
- `system` — end-to-end across components/services, not a single unit of behaviour
- `uat` — scenario written from the business/user's acceptance criteria, in their
  language
- `performance` — response time, throughput, load, soak
- `security` — authn/authz, input sanitization, data exposure, rate limiting, session
  handling
- `accessibility` — screen reader, keyboard navigation, contrast, focus order
- `ui_ux` — visual/interaction correctness against the design (see Figma-sourced cases)
- `cross_browser` — same case, run across the supported browser matrix
- `cross_device` — same case, run across the supported device/OS matrix
- `api` — direct API-level verification (status codes, payload shape, headers, error
  contracts)
- `database` — data persisted, constraints enforced, no orphaned/duplicate records

## Severity scale (impact if broken)

| Level | Meaning |
|---|---|
| Critical | Blocks core functionality, data loss/corruption, security breach, no workaround |
| High | Major feature broken or badly degraded, workaround exists but painful |
| Medium | Feature partially impaired, workaround is reasonable |
| Low | Cosmetic, minor inconvenience, no functional impact |

## Priority scale (execution/fix order)

| Level | Meaning |
|---|---|
| P0 | Run first / fix immediately — release blocker |
| P1 | Run early — high business impact |
| P2 | Normal order |
| P3 | Run if time allows — nice to verify, not urgent |

Severity and priority are independent: a cosmetic typo on the homepage can be P1 (high
visibility) with Low severity; a rare data-corruption bug on an obscure admin screen can
be Critical severity with P2 priority.

## Coverage discipline — don't let these fall through the cracks

For every flow or endpoint under test, check that the case set includes:

- The happy path, and at least one realistic variation of it
- Negative cases: wrong input type, missing required field, unauthorized user, expired
  session/token, duplicate submission, wrong HTTP method
- Boundary cases: empty, minimum, maximum, one below minimum, one above maximum, exact
  limit values (character counts, quantities, dates, file sizes)
- Concurrency/state cases where relevant: two actions racing, double-submit, stale data
- What happens on failure: network drop mid-action, timeout, partial completion,
  rollback behaviour
- For anything touching money, PII, or auth: explicit security cases, not just "assume
  the framework handles it"

## Writing style

- Steps are instructions, not descriptions: "Enter an email with no `@` symbol" not
  "Email validation is checked."
- One expected result should be checkable by one person without needing to ask the
  author what they meant.
- Don't combine two different behaviours into one case because they're nearby in the
  UI — split them so a failure points at one thing.

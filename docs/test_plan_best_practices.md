# Test Plan — House Standard

This is the reference the test plan writer works from. Edit it whenever the team's
standards change; the next run picks up whatever is written here, there is nothing to
rebuild or redeploy.

## What a test plan is for

A test plan tells a reviewer, three months from now, what was tested, what wasn't, and
why the team believed that was the right line to draw. If someone can read it and still
ask "wait, did we check the password reset flow or not?", it isn't finished.

## Required sections, in order

1. **Document control** — project/feature name, version, author, date, status
   (draft / in review / approved), and the requirement source(s) it was built from.
2. **Objective** — one paragraph. What is being tested and why this round of testing
   exists (new feature, regression after a fix, pre-release sign-off, etc).
3. **Scope**
   - **In scope**: the features, screens, endpoints, and flows that will be tested,
     stated specifically enough that two different testers would pick the same work.
   - **Out of scope**: called out explicitly, with a one-line reason each (e.g. "payment
     gateway internals — covered by the provider's own certification", "legacy admin
     panel — scheduled for removal next quarter"). Never leave this section empty or
     skip it; "nothing is out of scope" is itself a stated decision, not an omission.
3. **Testing types required** — pick every type that applies to this project, drop the
   rest, and say why each picked type applies:
   - Functional / smoke / sanity / regression
   - UAT
   - API
   - Database / data integrity
   - Performance / load
   - Security
   - Cross-browser (web projects)
   - Cross-device (mobile projects)
   - Accessibility (when the product has public-facing UI)
   - UI/UX (when design files are available)
4. **Platform coverage**
   - Web → browser matrix (desktop + the versions the business actually supports,
     not every browser that exists)
   - Mobile → device/OS matrix (a real phone, a real tablet, both major OS families,
     not just the emulator the developer happened to have open)
   - API → environments and auth modes exercised
   - Database → what's being verified (constraints, migrations, data consistency)
5. **Test environment** — URLs, environment names, data setup/teardown, seeded accounts,
   feature flags that need to be on or off.
6. **Entry criteria** — what must be true before testing starts (build deployed, smoke
   pass green, test data loaded).
7. **Exit criteria** — what must be true before testing is declared done (all planned
   cases executed, no open Critical/High defects, known issues documented and accepted
   by the stakeholder).
8. **Risks and assumptions** — anything that could block or skew testing, and what was
   assumed where the requirements were silent.
9. **Deliverables** — test cases, defect log, summary report, sign-off record.
10. **Roles** — who writes, who executes, who approves.

## Scope-of-testing checklist (use this to decide what applies)

- Is there a web front end? → cross-browser testing is in scope.
- Is there a native or hybrid mobile app? → cross-device testing is in scope
  (phones and tablets, both iOS and Android, at least one older OS version each).
- Does the feature call an API, directly or through a UI? → API testing is in scope,
  including the error responses, not just the 200s.
- Does the feature read or write persisted data? → database testing is in scope
  (constraints, defaults, cascade behaviour, data left behind by failed operations).
- Does the feature touch money, auth, personal data, or anything rate-limited? →
  security testing is in scope.
- Is this customer-facing and going to a release? → UAT is in scope.
- Does the change touch a shared/critical path (login, checkout, search)? → regression
  is in scope, scoped to the paths that could realistically be affected, not the whole
  application by default.
- Is there a performance budget, an SLA, or a known high-traffic moment (a campaign
  launch, a renewal date)? → performance/load testing is in scope.

## What "good" looks like

- Scope lines are concrete enough to hand to someone who has never seen the ticket.
- Every in-scope item in the plan is traceable to a requirement, a user flow, or a
  named stakeholder ask — nothing is tested "just in case" without a reason.
- Exit criteria are measurable, not vibes ("tested thoroughly" is not an exit criterion).
- A test plan that turns out to be wrong after testing starts gets revised, not
  silently ignored — update the document, don't let it drift from reality.

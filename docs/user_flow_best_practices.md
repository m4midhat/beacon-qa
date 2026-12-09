# User Flows — House Standard

How a user flow gets documented here, so it's actually useful to the person writing
test cases from it afterwards.

## Purpose

A user flow is the bridge between "what the requirements say" and "what we're going to
test." It should let someone else draw the same test cases you would, from the flow
alone, without re-reading the original requirement document.

## What to capture for each flow

- **Flow name** — named for the goal, not the screen ("Redeem a voucher at checkout",
  not "Checkout page 2")
- **Actor(s)** — who's doing this (guest, registered member, admin, API client)
- **Trigger** — what starts the flow
- **Preconditions** — what must already be true
- **Main path** — the straight-through, everything-goes-right sequence of steps
- **Alternate paths** — realistic variations that still end in success (saved card vs
  new card, guest checkout vs logged-in checkout)
- **Exception paths** — where it can go wrong, and what the system is supposed to do
  about it (validation failure, payment decline, session timeout mid-flow, network
  failure)
- **End state / success criteria** — what "done" looks like, observably
- **Decision points** — anywhere the system or the user branches; call out the
  condition that decides which way it goes

## Format

Write the main path as a numbered sequence. Branches get their own short numbered
list headed by the condition that leads to them. A simple diagram (a flowchart in
Mermaid, or arrows in plain text) is worth including when a flow has more than two
branches — it's often the fastest way to spot a missing path.

```
1. User opens the offer page
2. User taps "Redeem"
3. System checks remaining balance
   3a. Balance sufficient -> continue to step 4
   3b. Balance insufficient -> show "insufficient balance" message, end
4. User confirms redemption
5. System deducts balance and issues the voucher
6. User sees the voucher and a confirmation message
```

## What makes a flow good enough to test from

- Every branch in the flow has a stated outcome — no path that just trails off.
- Every decision point names the exact condition, not "if something goes wrong."
- The flow matches what the requirements actually describe, not what seems obvious —
  if the requirement is silent on a branch, that's an ambiguity to raise, not a gap to
  quietly fill in.
- Flows that span more than one actor (a request a user makes that an admin approves)
  show both sides, not just the initiating actor's half.

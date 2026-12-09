# Voucher Redemption — Requirements

## Summary

Members with an active subscription can redeem a loyalty voucher from their
account page. Redemption deducts the voucher's point value from the
member's balance and issues a redemption code they can use at checkout on
the website. The same balance and redemption history should also be
reachable from the mobile app.

## Functional requirements

- The account page shows the member's current point balance and a list of
  available vouchers with their point cost.
- Tapping/clicking "Redeem" on a voucher the member can afford deducts the
  points immediately and shows a confirmation screen with a redemption
  code.
- If the member's balance is below the voucher's cost, the Redeem control
  is disabled and a tooltip/message explains why.
- Redemption history is available on a separate tab, newest first.
- The redemption code is also emailed to the member.
- All of this is served by a redemption API that the web front end and the
  mobile app both call.
- Redeemed points are recorded in the member's account in the database and
  must never go negative.

## Non-functional notes

- This needs to work on the website (desktop and mobile browsers) and in
  the native iOS and Android apps.
- Redemption must complete within 2 seconds under normal load.
- Point balances are sensitive — redemption must only be possible for the
  authenticated member who owns the balance.

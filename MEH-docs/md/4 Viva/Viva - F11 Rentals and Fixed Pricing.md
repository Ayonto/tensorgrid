# Viva: F11 Rentals and Fixed Pricing

[Index](../00%20INDEX.md) · Viva

**Show the path of a rental.**
Booking page → `POST /rentals` → `rent_gpu` locks the node, checks that it can be rented, holds the money, saves the rate → automatic approval: `active`; manual approval: `requested` → the host accepts or declines → at the end `settle` creates the bill.

**Which states are there?**
`requested`, `active`, `completed`, `cancelled` and `interrupted`.

**What does "locked rate" mean?**
The price is copied from the node to `rentals.locked_rate` at booking. The host can change the node's price later, but this rental keeps its rate, also when it is extended.

**What if the price changes while I read the booking page?**
The browser sends the price it showed (`expected_rate`). If it is different now, the server answers 409 and asks to review the new price.

**When can a node be rented?**
It must be verified, online, open for rentals, not rented, and must have a recent real report (`require_available`).

**What if two researchers book the same GPU at the same moment?**
The node row is locked. The second request waits, then finds an active rental and gets "Node is already rented".

**Why is the money held before the host accepts?**
Otherwise the researcher could spend it elsewhere. If the host declines or the researcher cancels, all of it returns.

**Only whole hours. Why charge per minute then?**
Booking in hours keeps planning and escrow simple. Billing per minute is fair when a rental ends early.

**How do both people get the confirmation?**
`_notify` writes one row per person in `rental_notices`. The bell asks every 15 seconds and shows unread ones.

**Why is automatic approval in its own table?**
The table `node_booking_policies` was added later. `create_all` creates new tables but never changes old ones, so nothing had to be changed in the shared database.

**How can I extend?**
`extend_rental` holds more money at the same rate and moves the end time. A warning appears in the last 5 minutes.

---

Search words: viva f11 rental price locked rate approval booking escrow notification extend question explain

<!-- made by _build/build.py, edits here are lost -->

# Viva: F7 Wallet, Escrow and Billing

[Index](../00%20INDEX.md) · Viva

**What is escrow here?**
The full cost is moved from `balance` to `reserved` before the rental starts. The researcher cannot spend it twice, and the host knows that the money exists.

**Give an example with numbers.**
5 hours at ৳100: ৳500 are held. The host disconnects after 3 hours: ৳300 are charged and go to the host, and ৳200 return to the researcher.

**How is the cost calculated?**
Full minutes between the start and the last valid report, times the locked rate, divided by 60, rounded once to 0.01 (`compute_cost`). A partial minute is never rounded up.

**What is a valid report?**
A report from the worker during the rental that is not simulated (`last_valid`).

**The SRS says SSLCommerz. Why shurjoPay?**
Be honest: the code uses the shurjoPay Sandbox, the SRS names SSLCommerz. Both are Bangladeshi payment gateways, and the flow is the same: create an order, send the user to the payment page, verify on the server, then add credit. Only `shurjopay.py` and the texts in the page would change. If your team has a reason for the choice, say it here.

**How do you know that a payment is real?**
The browser's return is not trusted. The server asks shurjoPay itself (`_verify`) and compares order number, amount, currency and status. Only then is credit added.

**How do you prevent double credit?**
The payment row is locked, a verified payment is never used again, and the gateway's id is unique in the database.

**And double charging after a double click?**
Each form sends a random `request_id`. It is a key in `billing_requests`, so the second request gets 409 (`claim_request`).

**What if two requests use the same wallet at the same moment?**
The wallet row is locked with `SELECT … FOR UPDATE`. The second request waits and then sees the new balance. All code locks in the same order (node, rental, wallets), so there is no deadlock.

**Why `Decimal` and not `float`?**
Float cannot store 0.1 exactly. With money, small errors add up.

**Why a transactions table if the wallet has a balance?**
The table is the history (a ledger). Each row has the amount and the balance after it, so every change can be explained.

**What is a reversal?**
An admin returns a wrong charge. The researcher gets a `refund`, the host a `reversal`. Old rows are never changed or deleted.

**Is a withdrawal real?**
No. It only records a test withdrawal and reduces the balance. Only earnings can be withdrawn, not money that was added.

---

Search words: viva f7 wallet escrow billing refund shurjopay sslcommerz transaction double charge lock decimal question explain

<!-- made by _build/build.py, edits here are lost -->

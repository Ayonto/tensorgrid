# Notify both people when a rental is interrupted

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · Backend · Frontend

The bell shows a new message when a host disconnects. The researcher opens the rental from it.

## backend/billing.py

### 1. Create the two messages with the final bill

**Find** · [open line 230](../../../backend/billing.py#L230)

```python
            node.interrupted_count = (node.interrupted_count or 0) + 1
```

**Add below** (paste at the start of the line **after** it)

```python
            from models import RentalNotice
            for person in {rental.renter_id, node.host_id}:
                db.add(RentalNotice(rental_id=rental.id, recipient_id=person, event="interrupted", hours=rental.hours))
```

## frontend/src/features/rentals/RentalUpdates.jsx

### 2. Write the title

**Find** · [open line 12](../../../frontend/src/features/rentals/RentalUpdates.jsx#L12)

```jsx
  if (item.event === 'confirmed') return 'Rental confirmed'
```

**Add below** (paste at the start of the line **after** it)

```jsx
  if (item.event === 'interrupted') return item.for_host ? 'Your node lost contact' : 'Rental interrupted'
```

### 3. Write the text

**Find** · [open line 89](../../../frontend/src/features/rentals/RentalUpdates.jsx#L89)

```jsx
        {item.event === 'queue_ended'
```

**Replace it with**

```jsx
        {item.event === 'interrupted'
          ? <small>{item.for_host ? 'Start the worker again.' : 'Unused time was refunded. Open the job to resume it.'}</small>
          : item.event === 'queue_ended'
```

## Check it

Stop `demo_data.py --live` for 40 seconds. The practice rental is interrupted, and the bell shows the message. Start the data again with `--fresh --live`.

## How to explain it

The message is saved in the same transaction as the bill. Either both are saved or none.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_job_queue.py`, `test_f11_rentals.py`.

---

Search words: notification; alert researcher; interrupted message; bell; tell the host; node disconnected message

<!-- made by _build/build.py, edits here are lost -->

# Add a "Rent again" button

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Frontend

A link beside each finished rental opens the booking page for the same GPU.

## frontend/src/features/rentals/index.jsx

### 1. Add the link

**Find** · [open line 69](../../../frontend/src/features/rentals/index.jsx#L69)

```jsx
            <td className="right-align row-actions">
```

**Add below** (paste at the start of the line **after** it)

```jsx
              {!open && <Link className="btn btn-outline btn-sm" to={'/rentals/new/' + r.node_id}>Rent again</Link>}
```

## How to explain it

The new booking uses today's price, not the old locked rate. The booking page shows it before the researcher confirms.

---

Search words: rebook; rent again; repeat booking; quick rental; same gpu again

<!-- made by _build/build.py, edits here are lost -->

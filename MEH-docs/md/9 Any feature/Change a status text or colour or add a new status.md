# Change a status text or colour, or add a new status

[Index](../00%20INDEX.md) · Any feature · Frontend

All status badges of the project come from one list.

## frontend/src/core/ui.jsx

### 1. Change the class (colour) or the text

**Find** · [open line 25](../../../frontend/src/core/ui.jsx#L25)

```jsx
  completed: ['off', 'Completed'],
```

**Replace it with**

```jsx
  completed: ['ok', 'Finished'],
```

## Check it

The badge of `bert-classifier` is green and says "Finished".

## Change it for another question

Colours: `ok` green · `busy` orange · `err` red · `info` blue · `off` grey · `''` violet.

---

Search words: change badge color; rename status; change text; status label; colour; online to available

<!-- made by _build/build.py, edits here are lost -->

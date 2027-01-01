# Change a text, title, button or placeholder

[Index](../00%20INDEX.md) · Any feature · Frontend

Find the text in the project (Ctrl+Shift+F in VS Code), then change it. Example: the marketplace tab and a button.

## frontend/src/features/marketplace/index.jsx

### 1. Rename the tab

**Find** · [open line 9](../../../frontend/src/features/marketplace/index.jsx#L9)

```jsx
nav: { label: 'Marketplace', order: 10 }
```

**Replace it with**

```jsx
nav: { label: 'GPU Store', order: 10 }
```

## frontend/src/features/marketplace/Marketplace.jsx

### 2. Rename a button

**Find** · [open line 137](../../../frontend/src/features/marketplace/Marketplace.jsx#L137)

```jsx
>Reset filters</button>
```

**Replace it with**

```jsx
>Clear everything</button>
```

## Change it for another question

Search for a short part of the text. A sentence with a value inside, such as "3 of 8 nodes", is split in the code.

---

Search words: change text; rename button; change heading; change title; placeholder; rename tab; change label

<!-- made by _build/build.py, edits here are lost -->

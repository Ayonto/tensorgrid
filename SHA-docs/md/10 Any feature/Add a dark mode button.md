# Add a dark mode button

[Index](../00%20INDEX.md) · Any feature · Frontend

A button in the top bar. The choice is kept after a refresh.

## frontend/src/styles.css

### 1. Add the dark colours

**Find** · [open line 30](../../../frontend/src/styles.css#L30)

```css
*{box-sizing:border-box}
```

**Add above** (paste at the start of the found line)

```css
:root[data-theme="dark"]{
  --bg:#0F1219; --surface:#181C26; --surface-2:#1F2430; --border:#2A3040; --border-strong:#3A4256;
  --text:#E8EAF0; --muted:#A0A7B8; --faint:#7D8598;
  --accent:#8B7FFB; --accent-600:#A79DFF; --accent-weak:#2A2650;
  --success-weak:#12382A; --warn-weak:#3D2C12; --danger-weak:#43201D; --info-weak:#16304D;
  --success-text:#5BD9A0; --warn-text:#F5B95F; --danger-text:#FF9B8F;
  color-scheme:dark;
}
:root[data-theme="dark"] :is(.input,.select,.input-group,.search,.btn-outline){background:var(--surface-2); color:var(--text)}
:root[data-theme="dark"] :is(.input-group,.search) input{background:transparent; color:var(--text)}
```

## frontend/src/core/Shell.jsx

### 2. Add the button component

**Find** · [open line 29](../../../frontend/src/core/Shell.jsx#L29)

```jsx
function UserMenu() {
```

**Add above** (paste at the start of the found line)

```jsx
function ThemeButton() {
  const [dark, setDark] = useState(() => localStorage.getItem('tg_theme') === 'dark')
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    localStorage.setItem('tg_theme', dark ? 'dark' : 'light')
  }, [dark])
  return <button className="btn btn-ghost btn-sm" onClick={() => setDark(!dark)}>{dark ? 'Light' : 'Dark'}</button>
}

```

### 3. Show it in the top bar

**Find** · [open line 82](../../../frontend/src/core/Shell.jsx#L82)

```jsx
          <ModeSwitch />
```

**Add above** (paste at the start of the found line)

```jsx
          <ThemeButton />
```

## How to explain it

Every style uses variables such as `var(--surface)`. Dark mode only gives these variables other values.

---

Search words: dark mode; theme toggle; night mode; light dark switch

<!-- made by _build/build.py, edits here are lost -->

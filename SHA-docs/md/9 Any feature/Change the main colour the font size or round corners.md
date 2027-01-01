# Change the main colour, the font size or round corners

[Index](../00%20INDEX.md) · Any feature · Frontend

The colours are CSS variables at the top of one file. Changing one value changes every button, link and chart.

## frontend/src/styles.css

### 1. Use green instead of violet

**Find** · [open line 13](../../../frontend/src/styles.css#L13)

```css
  --accent:#6D5EF8;
  --accent-600:#5B4CE6;
  --accent-weak:#EEECFE;
```

**Replace it with**

```css
  --accent:#0F8A5F;
  --accent-600:#0B7350;
  --accent-weak:#E3F5EE;
```

## Change it for another question

`--bg` page background · `--surface` cards · `--text` text · `--muted` grey text · `--r` round corners · `font-size` in `body`.

For one element only: `style={{ color: 'red', fontSize: 20, marginTop: 10 }}` (two braces, camelCase names).

---

Search words: change color; theme; css; button color; font; style; background; design change

<!-- made by _build/build.py, edits here are lost -->

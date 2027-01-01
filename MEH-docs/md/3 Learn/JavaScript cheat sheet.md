# JavaScript cheat sheet

[Index](../00%20INDEX.md) · Learn

If you know Python:

| Python | JavaScript |
|---|---|
| `x = 5` | `const x = 5` (or `let x = 5` if it changes) |
| `def add(a, b): return a + b` | `const add = (a, b) => a + b` |
| `None`, `True`, `False` | `null`, `true`, `false` |
| `a == b`, `a != b` | `a === b`, `a !== b` |
| `and`, `or`, `not` | `&&`, `\|\|`, `!` |
| `f"Hello {name}"` | `` `Hello ${name}` `` |
| `x if ok else y` | `ok ? x : y` |
| `len(items)` | `items.length` |
| `items[-1]` | `items[items.length - 1]` |
| `"a" in items` | `items.includes('a')` |
| `d["key"]` | `d.key` or `d['key']` |
| `d.get("a")` | `d?.a` (no error if d is null) |
| `x or "default"` | `x \|\| 'default'`, or `x ?? 'default'` (only for null) |
| `[f(x) for x in items]` | `items.map((x) => f(x))` |
| `[x for x in items if x.ok]` | `items.filter((x) => x.ok)` |
| `sum(x.n for x in items)` | `items.reduce((sum, x) => sum + x.n, 0)` |
| `next(x for x in items if …)` | `items.find((x) => …)` |
| `any(…)`, `all(…)` | `items.some((x) => …)`, `items.every((x) => …)` |
| `max(numbers)` | `Math.max(...numbers)` |
| `sorted(items, key=…)` | `[...items].sort((a, b) => a.price - b.price)` |
| `int("5")`, `str(5)` | `Number('5')`, `String(5)` |
| `round(x, 2)` | `x.toFixed(2)` (gives text) |
| `print(x)` | `console.log(x)` |
| `try: … except:` | `try { … } catch (e) { … }` |
| `raise ValueError("x")` | `throw new Error('x')` |
| `# comment` | `// comment` |

## Sort

```js
[...list].sort((a, b) => a.price - b.price)              // numbers, low to high
[...list].sort((a, b) => b.price - a.price)              // high to low
[...list].sort((a, b) => a.name.localeCompare(b.name))   // text A to Z
```

`[...list]` makes a copy first, because `sort` changes the list itself.

## Group and count

```js
const count = {}
for (const job of jobs) count[job.status] = (count[job.status] || 0) + 1
// { completed: 4, failed: 1 }
Object.entries(count)        // [['completed', 4], ['failed', 1]]
```

## Dates

The API sends UTC times without "Z". Always use the helpers in `core/format.js`:

```js
import { bdt, dateTime, timeAgo, toDate } from '../../core/format'
dateTime(job.created_at)      // 5 Jan 2027, 14:30
timeAgo(job.created_at)       // 3 min ago
toDate(a) - toDate(b)         // difference in milliseconds
bdt(95)                       // ৳95
```

## Waiting for the API

`api()` takes time, so write `await`, and `async` before the function: `const load = async () => { const nodes = await api('/nodes') }`.

---

Search words: javascript js array map filter sort reduce find string number date async await arrow function template

<!-- made by _build/build.py, edits here are lost -->

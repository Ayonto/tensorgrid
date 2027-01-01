# Call the API from React

[Index](../00%20INDEX.md) · Learn

```jsx
import { api } from '../../core/api'
import { useFetch } from '../../core/useFetch'
import { useSnapshot } from '../wallet/useSnapshot'
```

| Need | Code |
|---|---|
| load once | `const { data, error, loading, reload } = useFetch('/jobs')` |
| load again when a filter changes | `useFetch('/nodes?q=' + encodeURIComponent(word))` |
| load every 5 seconds | `const { data, error, reload } = useSnapshot(['/jobs'], 5000)`, then `data?.[0]` |
| two lists together | `useSnapshot(['/nodes', '/jobs'])`, then `data?.[0]` and `data?.[1]` |
| send new data | `await api('/notes', { method: 'POST', body: { title } })` |
| change | `await api('/notes/5', { method: 'PATCH', body: { done: true } })` |
| delete | `await api('/notes/5', { method: 'DELETE' })` |

- `useFetch` gives `data` directly. `useSnapshot` gives a **list** of answers, so use `data?.[0]`.
- `data` is `null` until the answer arrives. Use `data?.length` or `if (!data) return <Loading />`.
- Write the path without `/api`. The helper adds it, and also the session token.
- Errors: `try { … } catch (e) { setProblem(e.message) }`. The message is the `detail` text from FastAPI.

---

Search words: fetch api get post put delete usefetch usesnapshot loading error reload connect frontend backend

<!-- made by _build/build.py, edits here are lost -->

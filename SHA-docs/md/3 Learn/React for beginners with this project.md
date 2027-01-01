# React for beginners, with this project

[Index](../00%20INDEX.md) · Learn

A page is a JavaScript function that returns HTML-like code (JSX). When its data changes, React calls the function again and updates the screen.

## A complete small page

```jsx
import { useState } from 'react'                          // 1. imports
import { Alert, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

export default function GpuList() {                       // 2. the component: name starts with a capital letter
  const { data, error } = useFetch('/nodes')              // 3. load data from the API
  const [word, setWord] = useState('')                    // 4. a value that can change

  if (error) return <Alert>{error}</Alert>
  if (!data) return <Loading />

  const shown = data.filter((n) => n.gpu_model.toLowerCase().includes(word.toLowerCase()))

  return (                                                // 5. what you see
    <div className="card">
      <input className="input" value={word} onChange={(e) => setWord(e.target.value)} />
      {shown.length === 0 && <p>Nothing found.</p>}
      <ul>{shown.map((n) => <li key={n.id}>{n.gpu_model}: {n.hourly_rate}</li>)}</ul>
    </div>
  )
}
```

## The rules

| You want | You write |
|---|---|
| show a value | `{node.gpu_model}` |
| a value that changes | `const [open, setOpen] = useState(false)` |
| change it | `setOpen(true)`, never `open = true` |
| change one key of an object | `setForm({ ...form, name: 'New' })` |
| add to a list | `setList([...list, item])` |
| remove from a list | `setList(list.filter((x) => x.id !== id))` |
| show only if true | `{open && <p>Hello</p>}` |
| this or that | `{open ? <p>Open</p> : <p>Closed</p>}` |
| repeat for a list | `{list.map((x) => <li key={x.id}>{x.name}</li>)}` |
| button | `<button onClick={() => save(5)}>Save</button>` |
| text box | `<input value={name} onChange={(e) => setName(e.target.value)} />` |
| CSS class | `className="card"` (not `class`) |
| inline style | `style={{ marginTop: 10, color: 'red' }}` |
| link to a page | `<Link to="/jobs">Jobs</Link>` |
| go to a page in code | `const navigate = useNavigate()` … `navigate('/jobs')` |
| id from the address | `const { nodeId } = useParams()` |
| comment in JSX | `{/* text */}` |

## Props: give values to a component

```jsx
function Price({ amount, unit = 'hr' }) {
  return <b>{amount} / {unit}</b>
}

<Price amount={95} />
<Price amount={2000} unit="day" />
```

## useEffect: do something after drawing

```jsx
useEffect(() => { document.title = 'Jobs' }, [])            // once, when the page opens
useEffect(() => { console.log(word) }, [word])              // every time word changes
useEffect(() => {
  const timer = setInterval(reload, 5000)                   // every 5 seconds
  return () => clearInterval(timer)                         // stop when the page closes
}, [reload])
```

## Hooks must be at the top

`useState`, `useEffect` and `useFetch` must come before any `if (…) return`. If the page already returns early (NodeDetail, JobDetail), make a small new component and put the hook there, as [Add a cost calculator to the GPU page](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20cost%20calculator%20to%20the%20GPU%20page.md) does.

## Save a form

```jsx
const save = async (e) => {
  e.preventDefault()                          // do not reload the page
  setProblem(null)
  try {
    await api('/notes', { method: 'POST', body: { title } })
    reload()                                  // from useFetch
  } catch (err) {
    setProblem(err.message)                   // show with <Alert>{problem}</Alert>
  }
}
return <form onSubmit={save}> … <button className="btn btn-primary">Save</button></form>
```

Every control with its state: [Copy any form control (dropdown, radio, checkbox, date, slider, file)](../10%20Any%20feature/Copy%20any%20form%20control%20dropdown%20radio%20checkbox%20date%20slider%20file.md).

---

Search words: react jsx component props state usestate useeffect hook map conditional event learn basics

<!-- made by _build/build.py, edits here are lost -->

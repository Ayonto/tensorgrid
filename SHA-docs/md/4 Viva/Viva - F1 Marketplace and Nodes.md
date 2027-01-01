# Viva: F1 Marketplace and Nodes

[Index](../00%20INDEX.md) · Viva

**Show the path of a filter.**
Typing changes the state `f` in `Marketplace.jsx` → a new address `/nodes?min_vram=16` → `list_nodes` in `nodes.py` adds `.filter(Node.vram_gb >= min_vram)` → the JSON list is drawn as cards.

**How is reliability calculated?**
`100 × (sessions − interrupted) / sessions` over all nodes of one host (`_host_reputation`). Without sessions it is `None`, shown as "New host".

**Why is a new node offline?**
It becomes online after the first report from the worker program on that PC.

**What is the agent key for?**
It identifies the node. The worker sends it in `X-Agent-Key`. Only the owner sees it, because `NodePublic` has no key field and `NodeOwner` has.

**What happens when a node is deleted?**
With requested or active rentals: 409. With history: the row stays with status `removed` and the key is deleted, because old bills point to it (soft delete). Otherwise the row is deleted.

**Why is the training folder in another table?**
`create_all` does not change old tables. A separate one-to-one table needed no migration on the shared database.

---

Search words: viva f1 node marketplace reliability filter key question explain

<!-- made by _build/build.py, edits here are lost -->

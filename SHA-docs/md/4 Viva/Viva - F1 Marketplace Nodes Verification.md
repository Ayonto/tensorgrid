# Viva: F1 Marketplace, Nodes, Verification

[Index](../00%20INDEX.md) · Viva

**Show the path of a filter.**
Typing changes the state `f` in `Marketplace.jsx` → a new address `/nodes?min_vram=16` → `list_nodes` in `nodes.py` adds `.filter(Node.vram_gb >= min_vram)` → the JSON list is drawn as cards.

**How is reliability calculated?**
`100 × (sessions − interrupted) / sessions` over all nodes of one host (`_host_reputation`). Without sessions it is `None`, shown as "New host".

**Why is a new node offline?**
It becomes online after the first report from the worker program on that PC.

**What is the agent key for?**
It identifies the node. The worker sends it in `X-Agent-Key`. Only the owner sees it, because `NodePublic` has no key field and `NodeOwner` has.

**How does hardware verification work?**
The worker reports the real GPU, memory, CPU, Python versions and free disk. `verify_report` compares them with the host's form. The result is `pending`, `verified` or `mismatch`, with a list of wrong fields. A new rental needs a verified node.

**Why not compare the GPU names directly?**
The driver says "NVIDIA GeForce RTX 4090", the host writes "RTX 4090". `_model` removes the brand, symbols and spaces. It keeps endings such as Ti and SUPER, because those are different cards.

**What if the host edits the hardware later?**
`update_node` compares the values before and after. If they changed, the node goes back to `pending`.

**Can a host cheat the verification?**
Partly. The host controls the PC and could change the worker. It finds mistakes and simple lies, not a skilled attacker.

**What happens when a node is deleted?**
With requested or active rentals: 409. With history: the row stays with status `removed` and the key is deleted, because old bills point to it (soft delete). Otherwise the row is deleted.

**Why is the training folder in another table?**
`create_all` does not change old tables. A separate one-to-one table needed no migration on the shared database.

---

Search words: viva f1 node marketplace verification reliability question explain

<!-- made by _build/build.py, edits here are lost -->

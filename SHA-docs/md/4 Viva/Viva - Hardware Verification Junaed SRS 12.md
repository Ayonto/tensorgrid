# Viva: Hardware Verification (Junaed, SRS 12)

[Index](../00%20INDEX.md) · Viva

The SRS gives this feature to Junaed. It decides if one of my nodes can be rented, so I should be able to explain it.

**How does hardware verification work?**
The worker reports the real GPU, memory, CPU, Python versions and free disk. `verify_report` compares them with the host's form. The result is `pending`, `verified` or `mismatch`, with a list of wrong fields. A new rental needs a verified node.

**Why not compare the GPU names directly?**
The driver says "NVIDIA GeForce RTX 4090", the host writes "RTX 4090". `_model` removes the brand, symbols and spaces. It keeps endings such as Ti and SUPER, because those are different cards.

**What if the host edits the hardware later?**
`update_node` compares the values before and after. If they changed, the node goes back to `pending`.

**Can a host cheat the verification?**
Partly. The host controls the PC and could change the worker. It finds mistakes and simple lies, not a skilled attacker.

---

Search words: viva f12 how does hardware verification work verified mismatch pending badge question explain

<!-- made by _build/build.py, edits here are lost -->

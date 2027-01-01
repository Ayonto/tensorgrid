# Viva: F12 Hardware Verification

[Index](../00%20INDEX.md) · Viva

**How does hardware verification work?**
The worker reports the real GPU, memory, CPU, Python versions and free disk. `verify_report` compares them with the host's form. The result is `pending`, `verified` or `mismatch`, with a list of wrong fields.

**What does it block?**
A new rental needs a verified node (`require_available`). The marketplace shows a badge. A rental that is already active continues.

**How do you find the hardware?**
GPU name and VRAM from `nvidia-smi`, RAM and cores from `psutil`, the CPU name from the operating system, and the Python versions by starting each installed Python once.

**Why not compare the GPU names directly?**
The driver says "NVIDIA GeForce RTX 4090", the host writes "RTX 4090". `_model` removes the brand, symbols and spaces. It keeps endings such as Ti and SUPER, because those are different cards.

**Must memory match exactly?**
No. Drivers and the system reserve some of it, so a difference of 0.5 GiB or 2% is allowed. Free disk must be at least the promised amount.

**What about simulated values?**
They never verify a node. The result stays `pending` with the reason "simulated".

**What if the host edits the hardware later?**
`update_node` compares the values before and after. If they changed, the node goes back to `pending` until the next real report.

**And if the PC changes?**
Each report is checked, so a different card is found within seconds.

**Is a history row saved every 10 seconds?**
No. `_record` saves a new row only when the result, the reason or the hardware changes.

**Is the node's key in the ZIP?**
No. The ZIP is the same for every host. The worker asks for the key at the start.

**Can a host cheat the verification?**
Partly. The host controls the PC and could change the worker. It finds mistakes and simple lies, not a skilled attacker. We could add a small benchmark job as a second proof.

---

Search words: viva f12 how does hardware verification work verified mismatch pending badge zip question explain

<!-- made by _build/build.py, edits here are lost -->

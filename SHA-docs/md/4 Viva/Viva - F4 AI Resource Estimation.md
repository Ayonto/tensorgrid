# Viva: F4 AI Resource Estimation

[Index](../00%20INDEX.md) · Viva

**What does it do?**
The researcher describes a model. Gemini estimates the VRAM and RAM for one GPU. A button then sets the Min VRAM filter.

**Why does the backend call Gemini and not the browser?**
The API key must stay secret. Everything in the browser is visible to the user.

**How do you get numbers and not a text?**
The instructions describe an exact JSON shape, and `responseMimeType: application/json` asks Gemini for JSON.

**Do you trust the answer?**
No. `parse_estimate` checks that the values are numbers, in a possible range, and that the parts are not much larger than the total. Otherwise the user gets an error and no numbers.

**What if Gemini is down?**
`EstimateUnavailable` carries a clear message: 503 when it cannot be reached, 429 when the quota is used up, 502 for an unusable answer. There is no automatic replacement estimate. [Use a formula when Gemini is not available](../6%20F4%20AI%20Estimation/F4%20Use%20a%20formula%20when%20Gemini%20is%20not%20available.md) adds one.

**How is VRAM calculated roughly?**
Weights = parameters × bytes (fp32 4, fp16 2, int8 1). Training adds gradients of the same size. Adam adds two fp32 values per parameter, 8 bytes. Activations grow with batch size and input length.
Example: 110 million parameters in fp16: weights 0.22 GB, gradients 0.22 GB, Adam 0.88 GB, plus activations and about 1 GB for CUDA.

**What does gradient checkpointing do?**
It stores fewer activations and calculates them again when needed: less memory, more time.

**Is the estimate saved?**
No, F4 has no table. [Save every estimate and show the history](../6%20F4%20AI%20Estimation/F4%20Save%20every%20estimate%20and%20show%20the%20history.md) adds one.

---

Search words: viva f4 gemini ai estimate vram prompt question explain

<!-- made by _build/build.py, edits here are lost -->

This guide covers the features made by **Md. Shakibul Islam (23301399)**: Marketplace and Nodes (F1), AI Resource Estimation (F4), Job Submission (F8) and Training Studio (F9). These are features 1, 4, 8 and 9 in the SRS: [[srs]]. It also covers the Job Queue and Hardware Verification, which the SRS gives to Junaed. It has the same content as `SHA-docs/index.html`.

## How to find something

| You want to… | Do this in VS Code |
|---|---|
| search everything | Open %%INDEX%% and press `Ctrl+F`. It lists every page with its search words. |
| open a page by name | `Ctrl+P`, then type words from its title, for example `filter ram` |
| search inside all pages | In the Explorer, right-click the folder `SHA-docs/md` → **Find in Folder…** |
| see the headings of a page | **Outline**, at the bottom of the Explorer |
| read it nicely formatted | `Ctrl+Shift+V`, or `Ctrl+K` then `V` to see it beside the text |
| follow a link | click it in the preview, or `Ctrl+click` it in the text |
| go back | `Alt+Left` |

VS Code finds only the letters you type, so use one or two short words. `index.html` also finds similar words and small typing mistakes.

If no recipe fits exactly, open the closest one and change the names. [[method]] shows how to do that for any question.

Each recipe was applied alone to a clean copy of the project on 1 January 2027 and checked with automatic tests, in the browser, or both. Two recipes together were not tested.

## Rules for pasting

Each step has a link that opens the project file at the right line, the text to **find**, and the code to **paste**.

1. **Copy whole lines.** Click at the very start of the first code line, hold `Shift`, and click at the very start of the closing ` ``` ` line.
2. **Add below**: paste at the very start of the line **after** the found text.
3. **Add above**: paste at the very start of the first found line.
4. **Replace**: select the whole found text and paste over it. Here, copy only to the end of the last code line.

- If your code and the next line end up on one line, press Enter between them.
- The FIND text exists exactly once in the original file. Press `Ctrl+F` in the project file to look for it.
- Python uses spaces to understand blocks. Keep the spaces at the start of each line exactly as shown.
- If you already applied another recipe that changed the same line, the FIND text may look different. Then keep both changes. Example: `const DEFAULTS = { …, minRam: '', python: '' }`.

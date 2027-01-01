# Start here

[Index](../00%20INDEX.md) · Start

This guide covers the features made by **Md. Shakibul Islam (23301399)**: Marketplace and Nodes (F1), AI Resource Estimation (F4), Job Submission (F8) and Training Studio (F9). These are features 1, 4, 8 and 9 in the SRS: [My SRS requirements, point by point](../1%20Start/My%20SRS%20requirements%20point%20by%20point.md). It also covers the Job Queue and Hardware Verification, which the SRS gives to Junaed. It has the same content as `SHA-docs/index.html`.

## How to find something

| You want to… | Do this in VS Code |
|---|---|
| search everything | Open [00 INDEX.md](../00%20INDEX.md) and press `Ctrl+F`. It lists every page with its search words. |
| open a page by name | `Ctrl+P`, then type words from its title, for example `filter ram` |
| search inside all pages | In the Explorer, right-click the folder `SHA-docs/md` → **Find in Folder…** |
| see the headings of a page | **Outline**, at the bottom of the Explorer |
| read it nicely formatted | `Ctrl+Shift+V`, or `Ctrl+K` then `V` to see it beside the text |
| follow a link | click it in the preview, or `Ctrl+click` it in the text |
| go back | `Alt+Left` |

VS Code finds only the letters you type, so use one or two short words. `index.html` also finds similar words and small typing mistakes.

If no recipe fits exactly, open the closest one and change the names. [How to answer any question](../1%20Start/How%20to%20answer%20any%20question.md) shows how to do that for any question.

Each recipe was applied alone to a clean copy of the project on 1 January 2027 and checked with automatic tests, in the browser, or both. Two recipes together were not tested.

## What to open first

| You need to… | Open |
|---|---|
| start the project | [Run the project locally](../1%20Start/Run%20the%20project%20locally.md) |
| find a requirement such as 8.3 | [My SRS requirements, point by point](../1%20Start/My%20SRS%20requirements%20point%20by%20point.md) |
| know which file to change | [Where is this on the screen?](../2%20Map/Where%20is%20this%20on%20the%20screen.md) and [My features: files, API and tables](../2%20Map/My%20features%20-%20files%20API%20and%20tables.md) |
| build something completely new | [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md) |
| add one field to the GPU or job form | [Add a new field to a GPU (Location), new column](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md), [Add a field to the New job form (Description), new column](../7%20F8%20Job%20Submission/F8%20Add%20a%20field%20to%20the%20New%20job%20form%20Description%20new%20column.md) |
| understand React code | [React for beginners, with this project](../3%20Learn/React%20for%20beginners%20with%20this%20project.md), [JavaScript cheat sheet](../3%20Learn/JavaScript%20cheat%20sheet.md) |
| fix a red error | [Common errors and how to fix them](../1%20Start/Common%20errors%20and%20how%20to%20fix%20them.md) |
| explain your code | the Viva pages, for example [Viva: the whole project](../4%20Viva/Viva%20-%20the%20whole%20project.md) |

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

---

Search words: begin how to use help method any question

<!-- made by _build/build.py, edits here are lost -->

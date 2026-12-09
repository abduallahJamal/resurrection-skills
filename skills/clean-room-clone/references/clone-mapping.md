# Clone Mapping — Win32 Classes to Skeleton Widgets

`generate_skeleton.py` maps each recorded Win32 class to a Tkinter widget. Deterministic, first-match wins on the lowercase class name.

| Win32 class contains | Skeleton widget | Notes |
| :--- | :--- | :--- |
| `button` (incl. `CommandButton`) | `tk.Button` | Wired when a matching recorded transition exists; otherwise a `_stub()` that raises NotImplementedError naming the button |
| `edit`, `richedit` | `tk.Entry` | Text content not prefilled (typing is behavior, not structure) |
| `combobox` | `tk.Entry` | Comment marks it was a ComboBox in the original |
| `listbox`, `listview`, `syslistview32` | `tk.Listbox` | Rows are runtime data — skeleton starts empty |
| `checkbox` | `tk.Checkbutton` | |
| `radiobutton` | `tk.Radiobutton` | Grouping/variables are implementer's work |
| `static`, `*text` | `tk.Label` | Only when text is non-empty |
| anything else | `tk.Label` (only if text non-empty) | Unknown classes stay visible as labels so nothing recorded disappears silently |

Skeleton conventions:

- One `tk.Frame` per screen, stacked and raised via `show(screen_id)`; the first recorded screen is the entry screen.
- Wired buttons use per-button lambda captures (`lambda to='screen-2': self.show(to)`) — no late-binding bugs.
- Screen builder methods are `_build_<slug>` where slug sanitizes the screen id to an identifier.
- The generated file is a starting point: replace stubs, add data logic, then re-explore the clone and diff against the SPEC (see SKILL.md procedure step 5).

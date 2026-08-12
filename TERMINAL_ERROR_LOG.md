# Terminal / Command Error Log

A running log of command-line mistakes made in this workspace, their root cause, and the
rule to prevent a repeat. **Check this file before proposing any terminal command.**

Environment: Windows, PowerShell, project root `G:\My Drive\Colab Notebooks\optionalpha-monitor`.

---

## 2026-08-03 — `python -` left the terminal stuck in an interactive REPL

**Command run:**

```powershell
python - "{Read-Host 'press enter'}"
```

**Error observed:**

```
>>>
KeyboardInterrupt
>>> python _tmp_check_hmm.py
  File "<stdin>", line 1
    python _tmp_check_hmm.py
           ^^^^^^^^^^^^^^
SyntaxError: invalid syntax
```

**Root cause:** `python -` tells Python to read the program from **stdin**, which opens an
interactive Python REPL (`>>>`). Every subsequent command typed in that terminal was
interpreted as *Python code*, not as a PowerShell command.

**Recovery:** type `exit()` (or Ctrl+Z then Enter) to leave the REPL and return to PowerShell.

**Rule:** NEVER use `python -`. Never run a command that opens an interactive prompt
(`python`, `python -`, `sqlite3 <db>` with no SQL, `node` with no file). Always run a
script file or use a single-line `python -c`.

---

## 2026-08-03 — Multi-line `python -c` broke under PowerShell quoting

**Command run:** a multi-line `python -c "..."` containing `\"` escapes and embedded newlines.

**Error observed:**

```
SyntaxError: unterminated string literal (detected at line 3)
```

**Root cause:** PowerShell does **not** treat `\"` as an escaped double quote. When a
`python -c` string spans multiple lines and contains `\"`, PowerShell splits/mangles the
argument and Python receives an incomplete string literal.

**Rule:** For any Python snippet longer than one short line, **write a temporary `.py`
file and run it** (`python _tmp_something.py`), then delete it. Do not attempt multi-line
`python -c` in PowerShell. If `python -c` must be used, keep it to a single line with
single quotes inside and double quotes outside, and no `\"` escapes.

---

## 2026-08-03 — PowerShell does not accept `&&` as a command separator

**Command run:**

```powershell
python generate_bot_report.py "bots/flat fly" && python generate_bot_report.py "bots/Gex scalper"
```

**Error observed:**

```
The token '&&' is not a valid statement separator in this version.
```

**Root cause:** PowerShell (5.x/ISE) uses `;` as a statement separator, not `&&`. `&&` works in
`cmd.exe` and some newer shells, but not in this PowerShell session.

**Rule:** In PowerShell, chain commands with `;` or run each command separately. Never use `&&`.

---

## 2026-08-05 — PowerShell parsed SQL column names as commands

**Command run (inline SQL in PowerShell):**

```powershell
... SELECT ntime, symbol, source, hmm_label, hmm_state, length(data) FROM g ...
                                                              ~~~~
```

**Error observed:**

```
At line:1 char:152
+ ... LECT ntime, symbol, source, hmm_label, hmm_state, length(data) FROM g ...
+                                                              ~~~~
    + CategoryInfo          : ObjectNotFound: (data:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException
```

**Root cause:** PowerShell parses bare words like `data` as command names, not as string literals or SQL identifiers. When SQL is inlined into a PowerShell command (even inside a `python -c` string), PowerShell tokenizes it first and chokes on identifiers that happen to match PowerShell keywords or look like cmdlet names.

**Rule:** Never inline SQL directly in a PowerShell command line. Write a temporary `.py` script that connects to SQLite and runs the query, then delete it. This also avoids the multi-line `python -c` quoting problem (see the 2026-08-03 entry below).

---

## Standing rules derived from the above

1. **No interactive commands.** Nothing that produces a `>>>`, `sqlite>`, or similar prompt.
2. **No multi-line `python -c` in PowerShell.** Use a temporary script file instead.
3. **No `cd` inside the command.** Use the command tool's working-directory parameter.
4. **No `&&` in PowerShell.** Use `;` or run commands one at a time.
5. **No inline SQL in PowerShell.** PowerShell parses bare column names as commands. Use a temporary `.py` script with `sqlite3` instead.
6. **Clean up temp scripts** (`_tmp_*.py`) once the answer has been obtained.
7. **If a terminal shows an unexpected prompt, recover it first** (`exit()`) before sending
   any further commands — otherwise every following command fails confusingly.

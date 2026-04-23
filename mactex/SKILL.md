# MacTeX Skill

Use this skill when the user asks to compile a LaTeX document, fix LaTeX errors, or make and verify edits to `.tex` files.

## Toolchain

- **Compiler**: `/Library/TeX/texbin/pdflatex`
- **Bibliography**: `/Library/TeX/texbin/bibtex`
- **Install path**: MacTeX 2026 at `/Library/TeX/texbin/`

## Compilation workflow

For a document `paper/foo.tex` (run from the repo root):

```bash
cd paper && /Library/TeX/texbin/pdflatex -interaction=nonstopmode foo.tex
```

For a full bibliography rebuild:

```bash
cd paper \
  && /Library/TeX/texbin/pdflatex -interaction=nonstopmode foo.tex \
  && /Library/TeX/texbin/bibtex foo \
  && /Library/TeX/texbin/pdflatex -interaction=nonstopmode foo.tex \
  && /Library/TeX/texbin/pdflatex -interaction=nonstopmode foo.tex
```

Run from the directory containing the `.tex` file so relative `\input` and `\includegraphics` paths resolve correctly.

## Reading compiler output

Use `-interaction=nonstopmode` so compilation never hangs waiting for input. After running, scan stdout for:

- `! ` lines — hard errors (compilation aborted)
- `Overfull \hbox` / `Underfull \hbox` — layout warnings (usually ignorable)
- `LaTeX Warning: Citation ... undefined` — missing `.bib` entry or need bibtex run
- `LaTeX Warning: Label(s) may have changed` — re-run pdflatex once more

## Efficient edit-compile loop

1. Edit the `.tex` file with the Edit tool.
2. Compile with `-interaction=nonstopmode` and capture stdout.
3. Check for `!` errors first; fix and recompile.
4. Check for undefined citation/label warnings; run bibtex if needed.
5. Confirm the PDF updated (check file modification time or page count).

## Common fixes

| Error | Cause | Fix |
|---|---|---|
| `! Undefined control sequence` | Typo in command or missing `\usepackage` | Fix command name or add package |
| `! File '...sty' not found` | Missing package | `sudo tlmgr install <pkg>` |
| `! Missing $ inserted` | Math outside math mode | Wrap in `$...$` |
| `Runaway argument` | Unclosed brace `{` | Find and close the brace |
| `Citation undefined` | `.bib` entry missing or bibtex not run | Check `.bib`, run bibtex |

"""Build a part's long-form notebook from its narrative outline and its scripts.

The scripts stay the one place where the analysis code lives; this builder only arranges it.
The outline (`pipeline/notebook.md`) is ordinary markdown, cut into cells at these directive
lines, each alone on its line:

  {{code pipeline/analysis.py#section}}   a code cell holding that section of the script
  {{image output/fig1-name.png}}          a code cell that displays a saved figure
  {{cell}}                                ends one markdown cell and starts the next

A fenced block whose info string is `python cell` becomes a code cell as written, for the few
lines of notebook-only glue (a setup cell, a download). In a script, a section starts at a line
`# %% [section]` and runs to the next `# %%` line or the end of the file; this is the
Jupytext/VS Code cell marker, so the scripts also run cell by cell in an editor.

Reads the outline and the scripts it names; writes the notebook. With --execute it also runs
every cell, from the part's folder, and saves the outputs in the notebook.

Run from the part's folder:

  python pipeline/nb_build.py pipeline/notebook.md <name>.ipynb            # build
  python pipeline/nb_build.py pipeline/notebook.md <name>.ipynb --execute  # build and run

The same file is copied into each election-series folder; keep the copies in step.
"""
import re
import sys
from pathlib import Path

import nbformat as nbf

DIRECTIVE = re.compile(r"^\{\{(code|image|cell)\s*([^}]*)\}\}\s*$")
FENCE_OPEN = re.compile(r"^```python cell\s*$")
MARKER = re.compile(r"^# %%(?:\s*\[([^\]]+)\])?")


def script_sections(path):
    """Map each `# %% [name]` section of a script to its code, marker line excluded."""
    sections, name, buf = {}, None, []
    for line in Path(path).read_text().split("\n"):
        m = MARKER.match(line)
        if m:
            if name:
                sections[name] = "\n".join(buf).strip("\n")
            name, buf = m.group(1), []
            continue
        if name:
            buf.append(line)
    if name:
        sections[name] = "\n".join(buf).strip("\n")
    return sections


def build(outline, out):
    """Build the notebook from the outline file and write it to `out`; return it.

    Markdown lines collect into one cell until a directive or a `python cell` fence; a
    directive that names a missing script section stops the build with a message.
    """
    cells, md, cache = [], [], {}  # cache: each script's sections, read once

    def flush_md():
        """Close the markdown cell collected so far, if it has any text."""
        text = "\n".join(md).strip("\n")
        if text:
            cells.append(nbf.v4.new_markdown_cell(text))
        md.clear()

    lines = Path(outline).read_text().split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if FENCE_OPEN.match(line):
            flush_md()
            j = i + 1
            while lines[j].strip() != "```":
                j += 1
            cells.append(nbf.v4.new_code_cell("\n".join(lines[i + 1:j])))
            i = j + 1
            continue
        m = DIRECTIVE.match(line)
        if not m:
            md.append(line)
            i += 1
            continue
        flush_md()
        kind, arg = m.group(1), m.group(2).strip()
        if kind == "code":
            script, _, section = arg.partition("#")
            if script not in cache:
                cache[script] = script_sections(script)
            if section not in cache[script]:
                sys.exit(f"{outline}: no section [{section}] in {script}")
            cells.append(nbf.v4.new_code_cell(cache[script][section]))
        elif kind == "image":
            cells.append(nbf.v4.new_code_cell(f'from IPython.display import Image\nImage("{arg}")'))
        i += 1
    flush_md()
    nb = nbf.v4.new_notebook(cells=cells, metadata={
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python"}})
    nbf.write(nb, out)
    print(out, len(cells), "cells:", sum(c.cell_type == "markdown" for c in cells), "markdown,",
          sum(c.cell_type == "code" for c in cells), "code")
    return nb


if __name__ == "__main__":
    nb = build(sys.argv[1], sys.argv[2])
    if "--execute" in sys.argv:
        from nbconvert.preprocessors import ExecutePreprocessor
        ExecutePreprocessor(timeout=-1, kernel_name="python3").preprocess(nb, {"metadata": {"path": "."}})
        nbf.write(nb, sys.argv[2])
        print("executed", sys.argv[2])

#!/usr/bin/env python3
"""Generate a searchable, hierarchical index for the GitHub Pages site."""

from __future__ import annotations

import argparse
import html
import os
from pathlib import Path
from urllib.parse import quote

BASE_URL = "/learning"
EXCLUDED_DIRS = {".git", ".github"}


def build_tree(root: Path, output: Path) -> dict:
    tree: dict = {}

    for current, directories, files in os.walk(root):
        directories[:] = sorted(
            name for name in directories
            if name not in EXCLUDED_DIRS and not name.startswith(".")
        )

        for filename in sorted(files, key=str.casefold):
            path = Path(current, filename)
            if path == output or filename.endswith(".md") or filename == ".nojekyll":
                continue
            if filename.startswith("."):
                continue

            relative = path.relative_to(root)
            node = tree
            for part in relative.parts[:-1]:
                node = node.setdefault(part, {})
            node[relative.name] = relative

    return tree


def render_tree(tree: dict, base_url: str, depth: int = 0) -> str:
    items = []
    for name in sorted(tree, key=lambda value: (not isinstance(tree[value], dict), value.casefold())):
        value = tree[name]
        if isinstance(value, dict):
            is_open = ' open data-default-open="true"' if depth == 0 else ' data-default-open="false"'
            items.append(
                f'<li class="tree-directory"><details{is_open}>'
                f"<summary>{html.escape(name)}</summary>"
                f"{render_tree(value, base_url, depth + 1)}</details></li>"
            )
        else:
            relative_url = quote(value.as_posix(), safe="/")
            search_text = html.escape(value.as_posix().casefold(), quote=True)
            items.append(
                f'<li class="tree-file" data-search="{search_text}">'
                f'<a href="{base_url}/{relative_url}">{html.escape(name)}</a></li>'
            )
    return "<ul>" + "".join(items) + "</ul>"


def count_entries(tree: dict) -> tuple[int, int]:
    files = 0
    directories = 0
    for value in tree.values():
        if isinstance(value, dict):
            child_files, child_directories = count_entries(value)
            files += child_files
            directories += child_directories + 1
        else:
            files += 1
    return files, directories


def generate(root: Path, output: Path, base_url: str) -> None:
    tree = build_tree(root, output)
    file_count, directory_count = count_entries(tree)
    base_url = "/" + base_url.strip("/")

    document = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Browse the learning repository by topic or search its files.">
  <title>Learning Library</title>
  <style>
    :root {{ color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #172033; background: #f3f6fb; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; min-height: 100vh; background: radial-gradient(ellipse at top left, #e3edff 0, transparent 40rem), #f3f6fb; }}
    header {{ padding: 3.5rem max(1.25rem, calc((100vw - 1100px) / 2)) 2rem; color: #fff; background: linear-gradient(125deg, #172554, #1d4ed8 70%, #2563eb); }}
    .eyebrow {{ margin: 0 0 .75rem; color: #bfdbfe; font-size: .8rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; }}
    h1 {{ margin: 0; font-size: clamp(2rem, 5vw, 3.25rem); letter-spacing: -.04em; }}
    .intro {{ max-width: 42rem; margin: .75rem 0 1.5rem; color: #dbeafe; line-height: 1.65; }}
    .stats {{ display: flex; flex-wrap: wrap; gap: .6rem; }}
    .stat {{ padding: .4rem .75rem; border: 1px solid #ffffff3b; border-radius: 999px; background: #ffffff12; color: #eff6ff; font-size: .85rem; }}
    main {{ width: min(100% - 2rem, 1100px); margin: 2rem auto 4rem; }}
    .browser {{ overflow: hidden; border: 1px solid #dce3ee; border-radius: 1rem; background: #fff; box-shadow: 0 18px 50px #23385a12; }}
    .browser-header {{ position: sticky; top: 0; z-index: 1; padding: 1.25rem; border-bottom: 1px solid #e8edf4; background: #ffffffed; backdrop-filter: blur(12px); }}
    .search-label {{ display: block; margin-bottom: .5rem; font-size: .9rem; font-weight: 650; }}
    #search {{ width: 100%; padding: .85rem 1rem; border: 1px solid #cbd5e1; border-radius: .65rem; outline: none; color: inherit; font: inherit; }}
    #search:focus {{ border-color: #2563eb; box-shadow: 0 0 0 3px #2563eb25; }}
    #result-count {{ min-height: 1.25rem; margin: .55rem 0 0; color: #64748b; font-size: .85rem; }}
    #file-tree {{ padding: .75rem 1.25rem 1.5rem; }}
    ul {{ margin: .15rem 0 .15rem .5rem; padding-left: 1.1rem; list-style: none; }}
    #file-tree > ul {{ margin: 0; padding: 0; }}
    li {{ position: relative; margin: .2rem 0; }}
    summary, .tree-file a {{ display: inline-flex; align-items: center; min-height: 1.8rem; border-radius: .35rem; color: #334155; font-size: .94rem; text-decoration: none; }}
    summary {{ cursor: pointer; font-weight: 650; }}
    summary::marker {{ color: #64748b; }}
    .tree-file a {{ padding: .12rem .35rem; }}
    .tree-file a:hover {{ color: #1d4ed8; background: #eff6ff; text-decoration: underline; }}
    .tree-file::before {{ content: ""; position: absolute; top: .84rem; left: -1.05rem; width: .65rem; border-top: 1px solid #d5deea; }}
    li[hidden] {{ display: none; }}
    #empty-state {{ display: none; padding: 1.25rem; color: #64748b; text-align: center; }}
    footer {{ padding: 0 1rem 2rem; color: #64748b; font-size: .85rem; text-align: center; }}
    @media (max-width: 600px) {{ header {{ padding-top: 2.5rem; }} .browser-header {{ padding: 1rem; }} #file-tree {{ padding: .75rem .75rem 1rem; }} ul {{ padding-left: .85rem; }} }}
  </style>
</head>
<body>
  <header>
    <p class="eyebrow">Learning Library</p>
    <h1>Explore by topic</h1>
    <p class="intro">A growing collection of notes, references, and projects. Browse the folder tree or search across file names and paths.</p>
    <div class="stats"><span class="stat">{file_count:,} files</span><span class="stat">{directory_count:,} folders</span></div>
  </header>
  <main>
    <section class="browser" aria-label="Repository file browser">
      <div class="browser-header">
        <label class="search-label" for="search">Search the library</label>
        <input id="search" type="search" placeholder="Try “python”, “databases”, or a file name" autocomplete="off">
        <p id="result-count" aria-live="polite"></p>
      </div>
      <nav id="file-tree" aria-label="File and folder tree">
        {render_tree(tree, base_url)}
      </nav>
      <p id="empty-state">No matching files. Try another search.</p>
    </section>
  </main>
  <footer>Generated from the learning repository</footer>
  <script>
    const search = document.getElementById("search");
    const files = [...document.querySelectorAll(".tree-file")];
    const directories = [...document.querySelectorAll(".tree-directory")].reverse();
    const count = document.getElementById("result-count");
    const empty = document.getElementById("empty-state");

    search.addEventListener("input", () => {{
      const query = search.value.trim().toLocaleLowerCase();
      let matches = 0;
      for (const file of files) {{
        const visible = file.dataset.search.includes(query);
        file.hidden = !visible;
        if (visible) matches++;
      }}
      for (const directory of directories) {{
        const hasVisibleChild = [...directory.querySelector(":scope > details > ul").children]
          .some(child => !child.hidden);
        directory.hidden = !hasVisibleChild;
        directory.querySelector(":scope > details").open = query ? hasVisibleChild : directory.querySelector(":scope > details").dataset.defaultOpen === "true";
      }}
      count.textContent = query ? `${{matches.toLocaleString()}} matching file${{matches === 1 ? "" : "s"}}` : `${{files.length.toLocaleString()}} files`;
      empty.style.display = matches ? "none" : "block";
    }});
    count.textContent = `${{files.length.toLocaleString()}} files`;
  </script>
</body>
</html>
"""
    output.write_text(document, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=Path("index.html"))
    parser.add_argument("--base-url", default=BASE_URL)
    arguments = parser.parse_args()

    root = arguments.root.resolve()
    output = arguments.output if arguments.output.is_absolute() else root / arguments.output
    generate(root, output, arguments.base_url)


if __name__ == "__main__":
    main()

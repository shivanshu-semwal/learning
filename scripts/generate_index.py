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
            file_count, _ = count_entries(value)
            directory_class = "tree-directory collection-card" if depth == 0 else "tree-directory"
            items.append(
                f'<li class="{directory_class}"><details data-default-open="false">'
                f'<summary><span class="folder-icon" aria-hidden="true"></span>'
                f'<span class="folder-name">{html.escape(name)}</span>'
                f'<span class="folder-count">{file_count:,} items</span></summary>'
                f"{render_tree(value, base_url, depth + 1)}</details></li>"
            )
        else:
            relative_url = quote(value.as_posix(), safe="/")
            search_text = html.escape(value.as_posix().casefold(), quote=True)
            file_class = "tree-file root-file" if depth == 0 else "tree-file"
            items.append(
                f'<li class="{file_class}" data-search="{search_text}">'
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
  <meta name="description" content="Explore the Learning Library by topic or search across notes, guides, and resources.">
  <title>Learning Library</title>
  <link rel="stylesheet" href="{base_url}/assets/css/library.css">
</head>
<body>
  <header class="hero">
    <div class="hero-inner">
      <p class="eyebrow">A space to explore</p>
      <h1>Learning Library</h1>
      <p class="intro">Notes, guides, and resources for curious minds. Find a subject and follow it wherever it leads.</p>
      <div class="hero-stats">
        <span><strong>{file_count:,}</strong> resources</span>
        <span><strong>{directory_count:,}</strong> folders</span>
      </div>
    </div>
  </header>
  <main class="site-main">
    <section class="search-card" aria-label="Search the library">
      <label for="search">What would you like to learn?</label>
      <input id="search" type="search" placeholder="Search subjects, languages, or file names" autocomplete="off">
      <p id="result-count" aria-live="polite"></p>
    </section>
    <section class="collections" aria-labelledby="collections-title">
      <div class="section-heading">
        <div>
          <p class="section-eyebrow">Browse by subject</p>
          <h2 id="collections-title">Explore the collections</h2>
        </div>
        <p>Open a collection to explore its folders and resources.</p>
      </div>
      <nav id="file-tree" aria-label="File and folder tree">
        {render_tree(tree, base_url)}
      </nav>
      <p id="empty-state">No matching resources. Try a different search.</p>
    </section>
  </main>
  <footer class="site-footer">
    <span>Learning Library</span>
    <span>Keep exploring.</span>
  </footer>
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

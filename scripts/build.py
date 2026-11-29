"""Validate every record before publishing only public data to GitHub Pages."""
import json
import pathlib
import shutil
from library import MAX_BYTES, validate

root = pathlib.Path(__file__).resolve().parents[1]
output = root / "_site"
if output.exists():
    shutil.rmtree(output)
(output / "chapters").mkdir(parents=True)
records = list((root / "chapters").glob("*.json"))
for path in records:
    if path.is_symlink() or path.stat().st_size > MAX_BYTES:
        raise ValueError(f"Unsafe or oversized chapter file: {path.name}")
    validate(json.loads(path.read_text(encoding="utf-8")), path.stem)
    shutil.copyfile(path, output / "chapters" / path.name)
shutil.copyfile(root / "schema.json", output / "schema.json")
(output / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Shared YouTube Chapters</title><h1>Shared YouTube Chapters</h1><p>Public chapter files for Timestamps &amp; Summaries for YT.</p><p><a href="https://github.com/Hlbkomer/YouTube-Shared-Chapters">Repository and publishing instructions</a></p>\n', encoding="utf-8")
print(f"Validated and staged {len(records)} chapter files")

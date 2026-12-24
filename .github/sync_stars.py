"""Synchronize the profile's visible and accessible repository star counts."""
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPOSITORIES = ("wushanroam", "CyberClaw", "codojo", "IRIS")


def stars(name):
    request = Request(
        f"https://api.github.com/repos/ttguy0707/{name}",
        headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                 "Accept": "application/vnd.github+json"},
    )
    with urlopen(request, timeout=20) as response:
        count = json.load(response)["stargazers_count"]
    if type(count) is not int or count < 0:
        raise ValueError(f"Invalid star count for {name}")
    return count


def replace_count(text, pattern, count):
    if len(re.findall(pattern, text)) != 1:
        raise ValueError(f"Expected one star count matching {pattern}")
    return re.sub(pattern, lambda m: m[1] + format(count, ",") + m[2], text)


def update(counts, root=ROOT):
    readme = root / "README.md"
    markdown = readme.read_text(encoding="utf-8")
    pending = []
    for name, count in counts.items():
        print(f"{name}: {count} stars")
        label, unit = ("五山漫游", "颗星") if name == "wushanroam" else (name, "stars")
        markdown = replace_count(
            markdown, rf'(alt="{re.escape(label)} · )[0-9,]+( {unit} · )', count
        )
        for theme in ("light", "dark"):
            # Use a new URL when the count changes, including on GitHub's image CDN.
            prefix = f"assets/repos/{name.lower()}-{theme}-"
            matches = re.findall(re.escape(prefix) + r"[0-9]+\.svg", markdown)
            if len(matches) != 1:
                raise ValueError(f"Expected one image for {name} ({theme})")
            old = matches[0]
            new = f"{prefix}{count}.svg"
            original = (root / old).read_text(encoding="utf-8")
            updated = replace_count(
                original, r'(<text id="star-count"[^>]*>)[0-9,]+(</text>)', count
            )
            if old != new or original != updated:
                pending.append((root / old, root / new, updated))
                markdown = markdown.replace(old, new)

    # Validate all responses, filenames and markers before replacing any files.
    for old, new, content in pending:
        new.write_text(content, encoding="utf-8")
        if old != new:
            old.unlink()
    if markdown != readme.read_text(encoding="utf-8"):
        readme.write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    update({name: stars(name) for name in REPOSITORIES})

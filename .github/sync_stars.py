"""Synchronize the profile's visible and accessible repository star counts."""
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPOSITORIES = ("CyberClaw", "codojo", "IRIS")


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
    files = {readme: readme.read_text(encoding="utf-8")}
    for name, count in counts.items():
        print(f"{name}: {count} stars")
        files[readme] = replace_count(
            files[readme], rf'(alt="{re.escape(name)} · )[0-9,]+( stars · )', count
        )
        for theme in ("light", "dark"):
            path = root / "assets" / f"{name.lower()}-{theme}.svg"
            files[path] = replace_count(
                path.read_text(encoding="utf-8"),
                r'(<text id="star-count"[^>]*>)[0-9,]+(</text>)', count
            )
    # Validate all markers and responses before writing any files.
    for path, content in files.items():
        if content != path.read_text(encoding="utf-8"):
            path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    update({name: stars(name) for name in REPOSITORIES})

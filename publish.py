#!/usr/bin/env python3
"""The site of queve: its home, the page of the reports, and each edition of the report in a folder that never changes.

    publish.py <folder>        adds the edition that is built there, and writes the pages again
    publish.py                 only writes the pages, after a change of templates/
    publish.py --check <ref>   fails if an edition that <ref> has is not the same here, or the pages are not those of templates/
"""

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from string import Template

SITE = Path(__file__).resolve().parent
REPORTS = "engines-models"
ADDRESS = f"https://queve-ai.github.io/{REPORTS}/"
REPORTS_CARD = (f'<a class="card" href="{REPORTS}/"><h3>Engines and models</h3><p>What we measured of open models on each GPU: which one to choose, '
                "how to start it and what to expect of it.</p></a>\n")
VERSION = re.compile(r"\d+\.\d+")
LATEST = "latest"  # the address that opens the last edition, in the same place of it: latest/#matrix


def order(edition: dict) -> list[int]:
    return [int(part) for part in edition["version"].split(".")]


def editions(site: Path) -> list[dict]:
    """The published ones, the last one first."""
    listed = site / REPORTS / "editions.json"
    return json.loads(listed.read_text(encoding="utf-8"))["editions"] if listed.is_file() else []


def add(site: Path, built: Path) -> str:
    """Copies an edition to its folder. A draft, or one that is already there, is refused."""
    text = (built / "data.js").read_text(encoding="utf-8")
    version = json.loads(text.removeprefix("window.DATA = ").rstrip().removesuffix(";"))["version"]
    if version["draft"]:
        raise SystemExit("It is a draft: its data are not those of a published edition")
    its = version["editions"][0]
    if not VERSION.fullmatch(its["version"]):
        raise SystemExit(f"{its['version']}: it is not a version, as 1.0")
    folder = site / REPORTS / its["version"]
    if folder.exists():
        raise SystemExit(f"{its['version']} is already published, and an edition is never changed: make a new one")
    gpus = json.loads((built / "recipes.json").read_text(encoding="utf-8"))["gpus"]
    shutil.copytree(built, folder)
    one = {"version": its["version"], "date": its["date"], "changes": its["changes"], "digest": its["digest"],
           "gpus": {key: {"name": gpu["name"], "memory_gb": gpu["memory_gb"]} for key, gpu in gpus.items()}}
    every = sorted([one, *editions(site)], key=order, reverse=True)
    write_list(site, every)
    return its["version"]


def write_list(site: Path, every: list[dict]) -> None:
    listed = {"format": "queve-editions/1", "address": ADDRESS, "editions": every}
    (site / REPORTS / "editions.json").write_text(json.dumps(listed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pages(site: Path) -> dict[str, str]:
    """The home and the page of the reports, from the list of editions."""
    every = editions(site)
    fill = lambda name, **values: Template((SITE / "templates" / name).read_text(encoding="utf-8")).substitute(values)
    if not every:
        return {"index.html": fill("home.html", latest="", reports="")}
    last = {key: html.escape(every[0][key]) for key in ("version", "date", "changes")}
    latest = (f'<div class="card"><p class="muted">The last report · {last["date"]}</p><h3>Engines and models, edition {last["version"]}</h3>'
              f'<p>{last["changes"]}</p><p><a class="button" href="{REPORTS}/">See it</a></p></div>')
    gpus = "\n".join(f'<a class="card" href="{last["version"]}/#gpus/{html.escape(key)}"><h3>{html.escape(gpu["name"])}</h3>'
                     f'<p class="muted">{gpu["memory_gb"]:g} GB</p></a>' for key, gpu in every[0]["gpus"].items())
    rows = "\n".join('<tr><td><a href="{0}/">{0}</a>{3}</td><td>{1}</td><td>{2}</td></tr>'.format(
        *(html.escape(one[key]) for key in ("version", "date", "changes")), "" if n else " (the latest)") for n, one in enumerate(every))
    return {"index.html": fill("home.html", latest=latest, reports=REPORTS_CARD),
            f"{REPORTS}/index.html": fill("reports.html", **last, gpus=gpus, editions=rows, address=ADDRESS),
            f"{REPORTS}/{LATEST}/index.html": fill("latest.html", version=last["version"], address=ADDRESS)}


def write_pages(site: Path) -> None:
    for name, content in pages(site).items():
        (site / name).parent.mkdir(parents=True, exist_ok=True)
        (site / name).write_text(content, encoding="utf-8")


def problems(site: Path, ref: str) -> list[str]:
    """What a change may not do: touch an edition that is already published, or leave the pages without writing."""
    git = lambda *order: subprocess.run(["git", *order], cwd=site, capture_output=True, text=True, check=True).stdout
    found = []
    folders = {name.split("/")[1] for name in git("ls-tree", "-r", "--name-only", ref, "--", f"{REPORTS}/").split() if name.count("/") > 1} - {LATEST}
    for version in sorted(folders):
        if git("diff", "--name-only", ref, "--", f"{REPORTS}/{version}/") or git("ls-files", "--others", "--", f"{REPORTS}/{version}/"):
            found.append(f"{version} is published, and an edition is never changed")
    listed = {one["version"] for one in editions(site)}
    here = {folder.name for folder in (site / REPORTS).glob("*/")} - {LATEST} if (site / REPORTS).is_dir() else set()
    if listed != here:
        found.append(f"editions.json and the folders do not have the same editions: {sorted(listed ^ here)}")
    found += [f"{name} is not that of templates/: run publish.py" for name, content in pages(site).items()
              if not (site / name).is_file() or (site / name).read_text(encoding="utf-8") != content]
    return found


def main(arguments: list[str]) -> None:
    if arguments[:1] == ["--check"] and len(arguments) == 2:
        if found := problems(SITE, arguments[1]):
            raise SystemExit("\n".join(found))
        return
    if len(arguments) > 1 or any(one.startswith("-") for one in arguments):
        raise SystemExit(__doc__)
    if arguments:
        print("Added", add(SITE, Path(arguments[0])))
    write_pages(SITE)


if __name__ == "__main__":
    main(sys.argv[1:])

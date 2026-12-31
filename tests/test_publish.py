import json
import runpy
import subprocess
from pathlib import Path

import pytest

PUBLISH = runpy.run_path(str(Path(__file__).resolve().parent.parent / "publish.py"))


@pytest.fixture
def site(tmp_path):
    """A site under git, with nothing published yet."""
    folder = tmp_path / "site"
    folder.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
    PUBLISH["write_pages"](folder)
    keep(folder)
    return folder


def keep(site):
    subprocess.run(["git", "add", "-A"], cwd=site, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "x"], cwd=site, check=True)


def built(tmp_path, version, draft=False):
    folder = tmp_path / f"built-{version}"
    folder.mkdir()
    its = {"version": version, "date": "2027-01-31", "changes": "New <models>", "digest": "0"}
    (folder / "data.js").write_text("window.DATA = " + json.dumps({"version": {"draft": draft, "editions": [its]}}) + ";\n")
    (folder / "recipes.json").write_text(json.dumps({"gpus": {"one": {"name": "One GPU", "memory_gb": 24, "sm": "x"}}}))
    (folder / "index.html").write_text(version)
    return folder


def publish(site, folder):
    PUBLISH["add"](site, folder)
    PUBLISH["write_pages"](site)


def test_the_home_without_reports_says_nothing_of_one(site):
    home = (site / "index.html").read_text()
    assert "The last report" not in home and "engines-models" not in home and "queve-nano/" in home
    assert PUBLISH["problems"](site, "HEAD") == []


def test_the_last_edition_is_that_of_the_highest_version(site, tmp_path):
    for version in ("1.9", "1.10", "1.2"):
        publish(site, built(tmp_path, version))
    assert [one["version"] for one in PUBLISH["editions"](site)] == ["1.10", "1.9", "1.2"]
    page = (site / "engines-models" / "index.html").read_text()
    assert 'href="1.10/#gpus/one"' in page and 'href="1.2/"' in page and "New &lt;models&gt;" in page
    assert page.count("(the latest)") == 1 and '<a href="1.10/">1.10</a> (the latest)' in page
    assert '"../1.10/" + location.search + location.hash' in (site / "engines-models" / "latest" / "index.html").read_text()
    home = (site / "index.html").read_text()
    assert "edition 1.10" in home and 'class="card" href="engines-models/"' in home
    assert PUBLISH["problems"](site, "HEAD") == []


@pytest.mark.parametrize("version, draft, says", [("1.0", True, "draft"), ("../out", False, "not a version")])
def test_what_is_not_an_edition_is_refused(site, tmp_path, version, draft, says):
    folder = built(tmp_path, "2.0")
    text = (folder / "data.js").read_text().replace("2.0", version).replace('"draft": false', f'"draft": {str(draft).lower()}')
    (folder / "data.js").write_text(text)
    with pytest.raises(SystemExit, match=says):
        PUBLISH["add"](site, folder)
    assert not (site / "engines-models").exists()


def test_a_published_edition_is_never_changed(site, tmp_path):
    folder = built(tmp_path, "1.0")
    publish(site, folder)
    keep(site)
    with pytest.raises(SystemExit, match="already published"):
        PUBLISH["add"](site, folder)
    its = site / "engines-models" / "1.0"
    (its / "index.html").write_text("other")
    assert any("never changed" in one for one in PUBLISH["problems"](site, "HEAD"))
    (its / "index.html").write_text("1.0")
    assert PUBLISH["problems"](site, "HEAD") == []
    (its / "new.html").write_text("other")
    assert any("never changed" in one for one in PUBLISH["problems"](site, "HEAD"))


def test_the_latest_moves_and_the_editions_do_not(site, tmp_path):
    publish(site, built(tmp_path, "1.0"))
    keep(site)
    publish(site, built(tmp_path, "1.1"))
    assert "../1.1/" in (site / "engines-models" / "latest" / "index.html").read_text()
    assert (site / "engines-models" / "1.0" / "index.html").read_text() == "1.0"
    assert PUBLISH["problems"](site, "HEAD") == []


def test_a_page_written_by_hand_is_found(site):
    (site / "index.html").write_text("by hand")
    assert PUBLISH["problems"](site, "HEAD") == ["index.html is not that of templates/: run publish.py"]

"""Unit tests for the Developer Project Showcase service layer.

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest

Tests use a temporary data file (``showcase.DATA_FILE`` is pointed
at ``tmp_path``), so they never touch the real ``showcase.json``.
"""

from __future__ import annotations

import json
from datetime import date

import pytest

import showcase


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh empty temporary data file per test."""
    data_file = tmp_path / "showcase.json"
    data_file.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(showcase, "DATA_FILE", str(data_file))


def test_seed_projects_present_when_no_file(tmp_path, monkeypatch):
    """The showcase ships with three demo projects."""
    monkeypatch.setattr(showcase, "DATA_FILE", str(tmp_path / "missing.json"))
    projects = showcase.load_projects()
    assert len(projects) == 3
    assert projects[0]["title"].startswith("Kinetix")


def test_add_project_defaults():
    """A new project gets an id, zero stars and no feedback."""
    project = showcase.add_project(
        "My App", "Ayesha", "Does things.",
        "https://github.com/ayesha/my-app", tags="python, web")
    assert project["id"] == 1
    assert project["tags"] == ["python", "web"]
    assert project["stars"] == 0
    assert project["feedback"] == []
    assert project["created"] == date.today().isoformat()


def test_add_project_rejects_blank_fields():
    """Blank title, author or description is refused."""
    with pytest.raises(showcase.ShowcaseError, match="Title is required"):
        showcase.add_project("  ", "A", "D", "https://github.com/a/b")
    with pytest.raises(showcase.ShowcaseError, match="Author is required"):
        showcase.add_project("T", "  ", "D", "https://github.com/a/b")
    with pytest.raises(showcase.ShowcaseError, match="Description is required"):
        showcase.add_project("T", "A", "  ", "https://github.com/a/b")


def test_add_project_rejects_non_github_url():
    """Only github.com URLs are accepted."""
    with pytest.raises(showcase.ShowcaseError, match="Invalid GitHub URL"):
        showcase.add_project("T", "A", "D", "https://example.com/a/b")
    with pytest.raises(showcase.ShowcaseError, match="Invalid GitHub URL"):
        showcase.add_project("T", "A", "D", "github.com/a/b")


def test_parse_tags_cleans_input():
    """Tags are lowercased, stripped and empties dropped."""
    assert showcase.parse_tags(" Python,  Web ,, AI ") == ["python", "web", "ai"]
    assert showcase.parse_tags("") == []


def test_list_projects_filters_and_search():
    """Tag and search filters work; most-starred comes first."""
    showcase.add_project("Game", "A", "A fun game.",
                         "https://github.com/a/game", tags="game")
    showcase.add_project("Tool", "B", "A dev tool.",
                         "https://github.com/b/tool", tags="dev")
    assert [p["title"] for p in showcase.list_projects(tag="game")] == ["Game"]
    assert [p["title"] for p in showcase.list_projects(search="dev")] == ["Tool"]
    starred = showcase.list_projects()[0]
    showcase.star_project(2)
    assert showcase.list_projects()[0]["title"] == "Tool"


def test_get_project_and_missing_raises():
    """Getting a project works; a missing id is an error."""
    project = showcase.add_project("T", "A", "D", "https://github.com/a/b")
    assert showcase.get_project(project["id"])["title"] == "T"
    with pytest.raises(showcase.ShowcaseError, match="No project with id 9"):
        showcase.get_project(9)


def test_add_feedback_appends():
    """Feedback is appended with today's date."""
    project = showcase.add_project("T", "A", "D", "https://github.com/a/b")
    updated = showcase.add_feedback(project["id"], "Sara", "Great work!")
    assert len(updated["feedback"]) == 1
    assert updated["feedback"][0]["author"] == "Sara"
    assert updated["feedback"][0]["created"] == date.today().isoformat()


def test_add_feedback_validates():
    """Missing projects and blank author/text are refused."""
    with pytest.raises(showcase.ShowcaseError, match="No project with id 9"):
        showcase.add_feedback(9, "Sara", "Hi")
    project = showcase.add_project("T", "A", "D", "https://github.com/a/b")
    with pytest.raises(showcase.ShowcaseError, match="Your name is required"):
        showcase.add_feedback(project["id"], "  ", "Hi")
    with pytest.raises(showcase.ShowcaseError, match="Feedback text is required"):
        showcase.add_feedback(project["id"], "Sara", "  ")


def test_star_project_increments():
    """Starring adds one star at a time."""
    project = showcase.add_project("T", "A", "D", "https://github.com/a/b")
    assert showcase.star_project(project["id"])["stars"] == 1
    assert showcase.star_project(project["id"])["stars"] == 2


def test_star_missing_raises():
    """Starring a missing project is an error."""
    with pytest.raises(showcase.ShowcaseError, match="No project with id 9"):
        showcase.star_project(9)


def test_delete_project_removes_and_missing_raises():
    """Deleting removes the project; a missing id is an error."""
    project = showcase.add_project("Gone", "A", "D", "https://github.com/a/b")
    deleted = showcase.delete_project(project["id"])
    assert deleted["title"] == "Gone"
    assert showcase.load_projects() == []
    with pytest.raises(showcase.ShowcaseError, match="No project with id 1"):
        showcase.delete_project(1)


def test_showcase_stats_counts():
    """Stats count projects, stars, feedback and tags."""
    stats = showcase.showcase_stats()
    assert stats == {"total": 0, "stars": 0, "feedback": 0, "tags": 0}
    project = showcase.add_project("T", "A", "D", "https://github.com/a/b",
                                   tags="python, web")
    showcase.star_project(project["id"])
    showcase.add_feedback(project["id"], "Sara", "Nice!")
    stats = showcase.showcase_stats()
    assert stats == {"total": 1, "stars": 1, "feedback": 1, "tags": 2}


def test_load_projects_survives_corrupted_file(tmp_path, monkeypatch):
    """A corrupted showcase.json starts empty instead of crashing."""
    bad_file = tmp_path / "showcase.json"
    bad_file.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(showcase, "DATA_FILE", str(bad_file))
    assert showcase.load_projects() == []


def test_save_and_load_round_trip():
    """Saved projects load back exactly."""
    showcase.add_project("Round trip", "A", "D", "https://github.com/a/b")
    stored = json.loads(open(showcase.DATA_FILE, encoding="utf-8").read())
    assert stored[0]["title"] == "Round trip"
    assert showcase.load_projects()[0]["title"] == "Round trip"

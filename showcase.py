#!/usr/bin/env python3
"""Developer Project Showcase — publish projects, add GitHub links
and receive community feedback.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules (``load_projects`` / ``save_projects`` plus
``add_project``, ``list_projects``, ``add_feedback``,
``star_project``, ``delete_project`` and ``showcase_stats``). They
raise :class:`ShowcaseError` on bad input or a missing project
instead of printing or exiting, so the command-line app and the Flask
web app (``app.py``) can both use them.

The ``cmd_*`` functions at the bottom are the thin command-line
wrappers: they turn parsed arguments into service calls and print the
results. ``app.py`` does the same for HTTP requests.

Projects are stored in ``showcase.json`` next to this file, each with
its own feedback list. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "showcase.json")

SEED_PROJECTS = [
    {
        "id": 1,
        "title": "Kinetix — AI-native freelance marketplace",
        "author": "Arslan Nasir",
        "description": "Final-year project: a freelance marketplace where "
                       "AI matches clients with developers and drafts "
                       "proposals.",
        "github_url": "https://github.com/arslanchaudhary45/kinetix-2",
        "tags": ["nextjs", "ai", "marketplace"],
        "stars": 12,
        "created": "2026-11-01",
        "feedback": [
            {"author": "Ayesha", "text": "The AI matching idea is strong — "
             "would love to see a demo video.", "created": "2026-11-03"},
            {"author": "Bilal", "text": "Clean scope doc. Consider adding "
             "escrow payments next.", "created": "2026-11-05"},
        ],
    },
    {
        "id": 2,
        "title": "Roadster Rush — arcade browser game",
        "author": "Arslan Nasir",
        "description": "Dodge traffic in a red electric roadster, grab "
                       "nitro boosts, chase the high score. Keyboard and "
                       "touch controls, free on Vercel.",
        "github_url": "https://github.com/arslanchaudhary45/WORKSHOP",
        "tags": ["game", "javascript", "vercel"],
        "stars": 8,
        "created": "2026-11-08",
        "feedback": [
            {"author": "Sara", "text": "Fun to play! The nitro boost feels "
             "great.", "created": "2026-11-10"},
        ],
    },
    {
        "id": 3,
        "title": "Falling Snow — a romantic winter page",
        "author": "Arslan Nasir",
        "description": "A snowy, romantic one-pager with a wish wall "
                       "where visitors can pin wishes.",
        "github_url": "https://github.com/arslanchaudhary45/muse",
        "tags": ["html", "css", "romantic"],
        "stars": 15,
        "created": "2026-11-09",
        "feedback": [],
    },
]


class ShowcaseError(ValueError):
    """Raised when a showcase operation is invalid (bad input, missing project)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_projects() -> list[dict]:
    """Load all projects from :data:`DATA_FILE`.

    Returns the seed demo data when the file does not exist yet, and an
    empty list when it is corrupted (a warning is printed to stderr).
    """
    if not os.path.exists(DATA_FILE):
        return [dict(p) for p in SEED_PROJECTS]
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting with an "
                  "empty list.", file=sys.stderr)
            return []
    return data if isinstance(data, list) else []


def save_projects(projects: list[dict]) -> None:
    """Persist ``projects`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(projects, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Pure helpers (no I/O)
# ---------------------------------------------------------------------------

def next_id(projects: list[dict]) -> int:
    """Return the next free project id for ``projects``."""
    return max((p["id"] for p in projects), default=0) + 1


def find_project(projects: list[dict], project_id: int) -> dict | None:
    """Return the project with ``project_id``, or ``None``."""
    for project in projects:
        if project["id"] == project_id:
            return project
    return None


def parse_tags(value: str) -> list[str]:
    """Split a comma-separated tag string into a clean list."""
    return [tag.strip().lower() for tag in value.split(",") if tag.strip()]


def validate_github_url(value: str) -> str:
    """Validate that ``value`` is a GitHub URL.

    Raises :class:`ShowcaseError` on a bad value.
    """
    value = value.strip()
    if not value.startswith("https://github.com/"):
        raise ShowcaseError(
            f"Invalid GitHub URL {value!r}: must start with "
            "https://github.com/.")
    return value


def format_project(project: dict) -> str:
    """Render one project as a multi-line string for the CLI."""
    tags = ", ".join(project["tags"]) if project["tags"] else "-"
    lines = [
        f"[{project['id']}] {project['title']} — {project['stars']} stars",
        f"    by {project['author']} | tags: {tags} | {project['created']}",
        f"    {project['description']}",
        f"    {project['github_url']}",
    ]
    for comment in project.get("feedback", []):
        lines.append(f"    feedback from {comment['author']} "
                     f"({comment['created']}): {comment['text']}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Service operations
# ---------------------------------------------------------------------------

def add_project(title: str, author: str, description: str,
                github_url: str, tags: str = "") -> dict:
    """Create a project, persist it and return it.

    Raises :class:`ShowcaseError` when the title, author or
    description is blank, or the GitHub URL is invalid.
    """
    title = title.strip()
    author = author.strip()
    description = description.strip()
    if not title:
        raise ShowcaseError("Title is required.")
    if not author:
        raise ShowcaseError("Author is required.")
    if not description:
        raise ShowcaseError("Description is required.")
    projects = load_projects()
    project = {
        "id": next_id(projects),
        "title": title,
        "author": author,
        "description": description,
        "github_url": validate_github_url(github_url),
        "tags": parse_tags(tags),
        "stars": 0,
        "created": date.today().isoformat(),
        "feedback": [],
    }
    projects.append(project)
    save_projects(projects)
    return project


def list_projects(tag: str = "all", search: str = "") -> list[dict]:
    """Return projects filtered by tag and search text.

    Search matches the title, description and author. Results are
    sorted by stars, highest first.
    """
    projects = load_projects()
    if tag != "all":
        projects = [p for p in projects
                    if tag.strip().lower() in p["tags"]]
    query = search.strip().lower()
    if query:
        projects = [p for p in projects
                    if query in p["title"].lower()
                    or query in p["description"].lower()
                    or query in p["author"].lower()]
    projects.sort(key=lambda p: (-p["stars"], p["title"].lower()))
    return projects


def tags() -> list[str]:
    """Return the sorted list of tags used by stored projects."""
    return sorted({t for p in load_projects() for t in p["tags"]})


def get_project(project_id: int) -> dict:
    """Return one project.

    Raises :class:`ShowcaseError` when the project is missing.
    """
    project = find_project(load_projects(), project_id)
    if project is None:
        raise ShowcaseError(f"No project with id {project_id}.")
    return project


def add_feedback(project_id: int, author: str, text: str) -> dict:
    """Add community feedback to a project and return it.

    Raises :class:`ShowcaseError` when the project is missing or the
    author/text is blank.
    """
    author = author.strip()
    text = text.strip()
    if not author:
        raise ShowcaseError("Your name is required.")
    if not text:
        raise ShowcaseError("Feedback text is required.")
    projects = load_projects()
    project = find_project(projects, project_id)
    if project is None:
        raise ShowcaseError(f"No project with id {project_id}.")
    project["feedback"].append({
        "author": author,
        "text": text,
        "created": date.today().isoformat(),
    })
    save_projects(projects)
    return project


def star_project(project_id: int) -> dict:
    """Add one star to a project and return it.

    Raises :class:`ShowcaseError` when the project is missing.
    """
    projects = load_projects()
    project = find_project(projects, project_id)
    if project is None:
        raise ShowcaseError(f"No project with id {project_id}.")
    project["stars"] += 1
    save_projects(projects)
    return project


def delete_project(project_id: int) -> dict:
    """Delete a project and return it.

    Raises :class:`ShowcaseError` when the project is missing.
    """
    projects = load_projects()
    project = find_project(projects, project_id)
    if project is None:
        raise ShowcaseError(f"No project with id {project_id}.")
    projects.remove(project)
    save_projects(projects)
    return project


def showcase_stats() -> dict[str, int]:
    """Return ``{"total", "stars", "feedback", "tags"}``."""
    projects = load_projects()
    return {
        "total": len(projects),
        "stars": sum(p["stars"] for p in projects),
        "feedback": sum(len(p.get("feedback", [])) for p in projects),
        "tags": len({t for p in projects for t in p["tags"]}),
    }


# ---------------------------------------------------------------------------
# Command-line wrappers (thin: arguments -> service -> printed output)
# ---------------------------------------------------------------------------

def cmd_add(args: argparse.Namespace) -> int:
    """Add a project from parsed CLI arguments."""
    try:
        project = add_project(args.title, args.author, args.description,
                              args.github_url, args.tags)
    except ShowcaseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added project [{project['id']}] {project['title']!r}.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """List projects from parsed CLI arguments."""
    projects = list_projects(args.tag, args.search)
    if not projects:
        print("No projects found.")
        return 0
    for project in projects:
        print(format_project(project))
    return 0


def cmd_view(args: argparse.Namespace) -> int:
    """Show one project from parsed CLI arguments."""
    try:
        project = get_project(args.id)
    except ShowcaseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(format_project(project))
    return 0


def cmd_comment(args: argparse.Namespace) -> int:
    """Add feedback from parsed CLI arguments."""
    try:
        project = add_feedback(args.id, args.author, args.text)
    except ShowcaseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Added feedback to [{project['id']}] {project['title']!r}.")
    return 0


def cmd_star(args: argparse.Namespace) -> int:
    """Star a project from parsed CLI arguments."""
    try:
        project = star_project(args.id)
    except ShowcaseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Starred [{project['id']}] {project['title']!r} — now "
          f"{project['stars']} star(s).")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """Delete a project from parsed CLI arguments."""
    try:
        project = delete_project(args.id)
    except ShowcaseError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted project [{project['id']}] {project['title']!r}.")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Show showcase stats from parsed CLI arguments."""
    stats = showcase_stats()
    print(f"Total projects: {stats['total']}")
    print(f"Stars: {stats['stars']} | Feedback: {stats['feedback']} | "
          f"Tags: {stats['tags']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="showcase.py",
        description="Developer Project Showcase — publish projects with "
                    "GitHub links and community feedback.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Publish a project.")
    p_add.add_argument("title", help="Project title.")
    p_add.add_argument("author", help="Author name.")
    p_add.add_argument("--description", required=True, help="What it does.")
    p_add.add_argument("--github-url", required=True,
                       help="GitHub repo URL.")
    p_add.add_argument("--tags", default="",
                       help="Comma-separated tags, e.g. python,web.")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List projects.")
    p_list.add_argument("--tag", default="all", help="Filter by tag.")
    p_list.add_argument("--search", default="", help="Search title/description/author.")
    p_list.set_defaults(func=cmd_list)

    p_view = sub.add_parser("view", help="Show one project.")
    p_view.add_argument("id", type=int, help="Project id.")
    p_view.set_defaults(func=cmd_view)

    p_comment = sub.add_parser("comment", help="Leave feedback on a project.")
    p_comment.add_argument("id", type=int, help="Project id.")
    p_comment.add_argument("author", help="Your name.")
    p_comment.add_argument("text", help="Feedback text.")
    p_comment.set_defaults(func=cmd_comment)

    p_star = sub.add_parser("star", help="Star a project.")
    p_star.add_argument("id", type=int, help="Project id.")
    p_star.set_defaults(func=cmd_star)

    p_delete = sub.add_parser("delete", help="Delete a project.")
    p_delete.add_argument("id", type=int, help="Project id.")
    p_delete.set_defaults(func=cmd_delete)

    p_stats = sub.add_parser("stats", help="Show showcase statistics.")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Developer Project Showcase — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`showcase`, then renders a page
or redirects. All rules (validation, ids, stars, feedback) live in
``showcase.py``; nothing about projects is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before:
python3 showcase.py --help
"""

from __future__ import annotations

import os
import sys

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import showcase

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Developer Project Showcase"
APP_TAGLINE = "Publish projects, share GitHub links, get community feedback"


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, publish form and the project list."""
    tag = request.args.get("tag", "all")
    search = request.args.get("search", "")
    projects = showcase.list_projects(tag, search)
    stats = showcase.showcase_stats()
    return render_template("index.html", projects=projects, stats=stats,
                           tags=showcase.tags(), tag=tag, search=search)


@app.route("/project/<int:project_id>")
def project(project_id: int) -> str:
    """Show one project with its feedback."""
    try:
        item = showcase.get_project(project_id)
    except showcase.ShowcaseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("project.html", project=item)


@app.route("/add", methods=["POST"])
def add() -> str:
    """Publish a project, then go back to the list."""
    try:
        project = showcase.add_project(
            request.form.get("title", ""),
            request.form.get("author", ""),
            request.form.get("description", ""),
            request.form.get("github_url", ""),
            request.form.get("tags", ""))
    except showcase.ShowcaseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Published [{project['id']}] {project['title']!r}.", "success")
    return redirect(url_for("index"))


@app.route("/comment/<int:project_id>", methods=["POST"])
def comment(project_id: int) -> str:
    """Add feedback, then go back to the project."""
    try:
        project = showcase.add_feedback(project_id,
                                        request.form.get("author", ""),
                                        request.form.get("text", ""))
    except showcase.ShowcaseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added feedback to {project['title']!r}.", "success")
    return redirect(url_for("project", project_id=project_id))


@app.route("/star/<int:project_id>", methods=["POST"])
def star(project_id: int) -> str:
    """Star a project, then go back to it."""
    try:
        project = showcase.star_project(project_id)
    except showcase.ShowcaseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Starred {project['title']!r} — now {project['stars']} "
          "star(s).", "success")
    return redirect(url_for("project", project_id=project_id))


@app.route("/delete/<int:project_id>", methods=["POST"])
def delete(project_id: int) -> str:
    """Delete a project, then go back to the list."""
    try:
        project = showcase.delete_project(project_id)
    except showcase.ShowcaseError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted project [{project['id']}] {project['title']!r}.",
          "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)

# Developer Project Showcase

Let developers publish projects, add GitHub links, and receive
community feedback — browse by tag or search, star the projects you
like, and leave feedback on any project's page.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Web app

```bash
python app.py
# open http://127.0.0.1:5000 (or set PORT=5001 python app.py)
```

The dashboard shows stat cards, a form to publish a project, and the
showcase table sorted by stars. Each project has its own page with
the full description, GitHub link, a star button, and the feedback
list with a comment form. It ships with three demo projects so the
page is not empty on first run.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Architecture

- `showcase.py` — service layer: projects in `showcase.json` with
  per-project feedback, GitHub URL validation, stars and stats;
  thin `cmd_*` CLI wrappers on top.
- `app.py` — Flask app: thin routes that call the service functions.
- `templates/` — Jinja templates (`base.html`, `index.html`, `project.html`).
- `static/` — shared `style.css` and `app.js`.
- `tests/test_showcase.py` — pytest unit tests for the service layer.

## CLI

```bash
python3 showcase.py --help
python3 showcase.py add "My App" "Ayesha Khan" --description "Does things." --github-url https://github.com/ayesha/my-app --tags python,web
python3 showcase.py list
python3 showcase.py list --tag game --search arcade
python3 showcase.py view 1
python3 showcase.py comment 1 "Sara" "Great work!"
python3 showcase.py star 1
python3 showcase.py delete 1
python3 showcase.py stats
```

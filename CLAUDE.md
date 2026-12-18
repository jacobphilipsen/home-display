# CLAUDE.md

Project: kitchen info display for a Google Nest Hub (1024×600), see README.md.

- Current phase: **building** (since 2026-12-13). The app lives in `app/` (see `app/README.md`); requirements and open questions in `docs/requirements.md`. Next: always-on (`docs/always-on-prompt.md`).
- Planned stack: Python (web server + caster via catt/pychromecast), plain HTML/CSS/JS page, Docker/systemd for Raspberry Pi.
- Secrets live in `.env` (gitignored). Never commit the iCal URL or device details; use `.env.example` for placeholders.
- Order of work once building: browser preview with mock data → calendar parsing → casting/keep-alive.

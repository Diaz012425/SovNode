# Changelog

What changed since the last public version (20 September 2026). Measurements and their sample sizes are in the README; this file lists *what* changed.

**Size of this update** (compared with the version on GitHub, last commit 2026-09-20):

| | |
|---|---|
| Files added | 74 |
| Files changed | 15 |
| Files removed | 7 |
| Lines added (approx.) | +35,439 |
| Lines removed (approx.) | -9,484 |


## December 2026 — app polish, plugins and styles

- **Chat box:** send arrow inside the box that turns into a stop square; type while SovNode works (messages queue and are sent when the turn ends); Enter sends; drag images or code files anywhere in the window; the active folder shows as a chip inside the box.
- **Per-chat folders:** each chat keeps its own folders; a new chat starts with none (code then stays in the chat).
- **Arte:** a gallery section with everything SovNode created (pages, games, scripts, images), thumbnails and versions.
- **Plugins:** declarative plugin system (never executes plugin code) with its own format plus Claude-format skills installed from GitHub; verified-publisher badge; skills are picked per request by keywords and a small model call.
- **Settings redesign** and Arte/Plugins as sections of the main window instead of pop-up windows.
- **Full English mode:** logs, live steps and model "thinking" are translated when the interface is in English.
- **Style library:** 50 themes adapted from Hallmark (MIT) converted to the web kit's variables, contrast-checked, chosen by what the page is about (off by default).
- **Tailored web kit:** only the CSS/JS a page actually uses is embedded (on 35 real pages the kit shrank to 43 % of its size).
- **2D game kits:** an art kit for canvas games, a platformer kit and a sprite-sheet cutter connected to the chat.
- **Multi-file projects:** project map and two-step editing; pages split into several files now work.
- **Progress panel** (Cowork-style) and **live steps** in the terminal (direction → writing → code check → fixes → saved).
- **Tooling:** `verificar_sovnode.py` checks the whole app off-screen without spending API credit.

## Late November 2026 — the project lane and the web kit

- **One-call project lane:** a full page/game/script is written in one model call, then SovNode parses it, runs it (headless pygame / hidden browser), and sends back only the measured error for at most one fix call.
- **Web kit 1.0 → 1.9:** tested CSS/JS components (menus, filters, cart, forms, pricing, tabs, counters, reveal and intro animations, particles, hero compositions), an icon set, themes with WCAG-checked contrast, a contrast guard and automatic class review.
- **Page test bench:** generates fixed pages with the app's real prompt and checks them in a real browser (tool kept outside this repo).
- **Cost work:** found and removed a closing call that re-sent the kit (70 % of a turn's cost), prompt caching for Claude, shorter prompts.
- **Interface:** custom title bar, image viewer, tool cards, human-readable errors, lag detector.

## Mid November 2026 — measuring the cloud engine

- Claude (and Gemini) as the main engine with your own API key; the local Ollama mode is now hidden.
- **Measurement suite** (kept outside this repo to keep it small): regression scenarios with behaviour checks, an Exercism/Aider-style harness, A/B runner, cost per call, error-reproduction bench, interface snapshots.
- **Guards found by those tests:** search for usages before deleting a "unused" function, output-limit checks for large files, undo within the session, rename across files.

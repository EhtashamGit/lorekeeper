<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">Lorekeeper</h1>

<p align="center">A controller-first game hub with a Game Bar-style overlay that remembers where you left off in every game.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--06-f26a1b?style=flat-square" alt="Problem statement" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) |(https://youtu.be/2Ve_pLBsvEE) |
| Live app | Runs locally on Windows (needs an Xbox-style controller and the games installed). See [Run it locally](#run-it-locally). |
| Problem statement | PS-06 · Open Innovation ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

## The problem

Long, punishing games like Sekiro and Subnautica are played in bursts. Between sessions players forget which boss move killed them, where their base is, and what to do next. Notes end up scattered in phones and notebooks, and none of them know which game you are about to play. The user here is a gamer who returns to a game after days or weeks away.

## What we built

Lorekeeper is a local web app plus an in-game overlay. Every player has their own memory, and every game has a poster tile, a short "where you left off" recap, and a **Coach me** button that says what to collect, where to head next and what to fight, using only that player's own notes and deaths.

- **Hub:** add games by search (artwork from SteamGridDB), log matches and notes, ask "what do you remember?", and "Forget me".
- **Overlay:** hold **Select + Start** on an Xbox-style controller while playing. A small always-on-top panel shows the recap for the running game and lets you log a death or a find, or ask for coaching, without leaving the game.
- **Controller-first:** the whole hub works with the D-pad and A/B.

## How Geniffy is used

| Step | What happens | Code |
| --- | --- | --- |
| Save | Each note or match log the player writes is saved to their own Geniffy space. Only the player's words are saved, never model output. | [src/memory/memory.py](src/memory/memory.py) (`remember`), [src/server/app.py](src/server/app.py) (`/api/save`) |
| Return | Closing the app and coming back later, the hub and overlay open with that game's recap already loaded. | [src/server/app.py](src/server/app.py) (`/api/ask`) |
| Retrieve | The recap, Coach me and "What do you remember?" are answered from memory with `ask()`. "Show full details" shows the `briefing()`. | [src/memory/memory.py](src/memory/memory.py) (`answer`, `recall`) |
| Continue | Coach me turns past deaths and notes into what to collect, where to go and what to fight, in the hub and the overlay. | [src/server/app.py](src/server/app.py) (`PROMPTS`), [src/server/overlay.py](src/server/overlay.py) |

- **Spaces:** one per player (`user_<name>`), with the player list fixed on the server.
- **Data:** test data only, each player's memory kept separate, and "Forget me" erases a player's space.
- **Built with Geniffy:** the coding agent used while building was connected to Geniffy over MCP (screenshot in the submission).

## Impact

A player returns to a game and sees, in a few lines, what they already did and what to do next, instead of re-learning the game or hunting through notes. Deaths and finds are logged with one button from inside the game, so the memory fills itself while playing.

## How it works

1. The browser hub (`src/app/index.html`) talks to a small Flask server (`src/server/app.py`).
2. The Flask server is the only place that talks to Geniffy, through `src/memory/memory.py`. The API key never reaches the browser.
3. The overlay (`src/server/overlay.py`) reads the controller through Windows XInput, detects the running game by its process name, and shows a small Chrome app window on top of the game. That window uses the same memory routes as the hub.

## Project structure

```
.
├── README.md
├── .env.example         # every key the app needs, no values
├── .gitignore           # includes .env
├── requirements.txt
└── src/
    ├── memory/          # the only code that talks to Geniffy
    ├── app/             # hub page and overlay page (HTML)
    └── server/          # Flask routes, SteamGridDB lookups, controller overlay
```

## Run it locally

Needs Windows, Python 3.10+, Chrome or Edge, and an Xbox-style (XInput) controller for the overlay.

```bash
git clone <repo-url>
cd <project>
pip install -r requirements.txt
copy .env.example .env    # add GENIFFY_API_KEY (and STEAMGRIDDB_API_KEY for artwork)
python -m src.server.app
```

Open http://127.0.0.1:5000. Hold **Select + Start** on the controller to open the overlay. Games must run in windowed or borderless mode for the overlay to show on top.

Never commit `.env`. `GENIFFY_API_KEY` is used in server code only.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Plain HTML, CSS and JavaScript, browser Gamepad API |
| Backend | Python, Flask |
| AI model | None. Answers come from Geniffy `ask()` over the player's own notes |
| Memory | Geniffy |
| Artwork | SteamGridDB API |

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| Ethasham Raja | Solo builder | [EhtashamGit](https://github.com/EhtashamGit) |

## Submission checklist

- [x] The demo shows save, return, retrieve and continue
- [x] Geniffy is used in the core flow, with links to the files above
- [ ] The 3-minute video is linked
- [x] `.env.example` is included and no keys are committed
- [ ] The developer feedback form is submitted

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>

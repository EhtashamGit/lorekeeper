"""The only module that talks to Geniffy. Server side only."""
from geniffy import Geniffy

client = Geniffy()  # reads GENIFFY_API_KEY from the environment


def space_for(profile: str):
    return client.space(f"user_{profile}")  # one isolated space per profile


def recall(profile: str, game: str) -> str:
    """Fast briefing before the app shows a game: what we know about this player in this game."""
    return space_for(profile).briefing(cue=f"{game}: notes, mistakes, goals, where I left off") or ""


def remember(profile: str, game: str, kind: str, text: str) -> None:
    """Save only what the player said (never model output)."""
    label = "Match log" if kind == "match" else "Note"
    space_for(profile).memories.add(
        messages=[{"role": "user", "content": f"[{game}] {label}: {text}"}]
    )


def ask(profile: str, question: str) -> str:
    return str(space_for(profile).context(question))


def forget(profile: str) -> None:
    client.forget_space(f"user_{profile}")


def answer(profile: str, question: str) -> str:
    """Short answer drawn only from this player's memory (None when nothing supports one)."""
    r = space_for(profile).ask(question)
    return r.answer or "Nothing saved about this yet."
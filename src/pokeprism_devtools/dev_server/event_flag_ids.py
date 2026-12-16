from __future__ import annotations

from pathlib import Path

from pokeprism_devtools.prism.events import eventflags  # pyright: ignore[reportMissingTypeStubs]


def list_event_flags(root: Path) -> list[dict[str, str | int]]:
    values: dict[str, int] = eventflags.load(root).by_name
    return [{"name": name, "id": value} for name, value in values.items()]

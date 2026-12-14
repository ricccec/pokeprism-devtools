#!/usr/bin/env python3
"""Prism's player filters a quiet build by the diagnostic a line belongs to.

rgbasm prints a warning as a header plus an indented detail line. A player that
tests each line alone keeps every detail line, so a quiet build still shows the
detail of every warning. The player must remember whether the last header was an
error, so a detail line follows its header: an error's pair is kept, a warning's
is dropped.

Each check that pins this is an expected gap while the player is stateless: it
prints XFAIL and leaves the exit code alone, and prints XPASS and fails the file
once the player holds the filter, so the marker cannot outlive the fix.

    ./.venv/bin/python tests/test_prism_quiet_build.py
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from crystal_studio_api import Plays  # noqa: E402
from pokeprism_devtools.prism.save import play  # noqa: E402  # pyright: ignore[reportMissingTypeStubs]
from pret_toolkit.shared import make as make_mod  # noqa: E402

_failures = 0
_gap_counts: dict[str, int] = {"known": 0, "closed": 0}

_WARNING_PAIR = [
    "warning: main.asm(1) -> includes.asm(1) -> version.asm(4): [-Wobsolete]",
    "    `VERSION_MAJOR EQU` is deprecated; use `DEF VERSION_MAJOR EQU`",
]
_ERROR_PAIR = [
    "error: data/maps/map_data.asm(8) -> macros/scripts/maps.asm::connection(238):",
    "    syntax error, unexpected =",
]
_NO_TREE: Path = Path("/nonexistent")
_BUILD_TARGET = "prism"


def check(label: str, cond: bool, detail: str = "") -> None:
    global _failures
    print(f"  [{'OK  ' if cond else 'FAIL'}] {label}{f' — {detail}' if detail else ''}")
    if not cond:
        _failures += 1


def expected_gap(label: str, invariant_holds: bool, detail: str = "") -> None:
    """Assert an invariant we want but do not yet meet: an expected failure by hand."""
    if invariant_holds:
        _gap_counts["closed"] += 1
        check(f"{label} — XPASS, promote this to check()", False, detail)
    else:
        _gap_counts["known"] += 1
        print(f"  [XFAIL] {label}{f' — {detail}' if detail else ''}")


def _fresh_player() -> Plays:
    player: Plays = play.Player(_NO_TREE)
    return player


def _kept_in_order(player: Plays, lines: list[str]) -> list[str]:
    return [line for line in lines if player.keeps(line)]


def test_a_quiet_build_drops_a_warning_with_its_detail() -> None:
    print("\nprism's quiet filter keeps an error pair and drops warning pairs, in order")
    run: list[str] = _WARNING_PAIR + _ERROR_PAIR + _WARNING_PAIR
    player: Plays = _fresh_player()
    kept: list[str] = _kept_in_order(player, run)
    expected_gap("only the error pair of a warning, error, warning run is kept",
                 kept == _ERROR_PAIR, f"kept {kept}")


def test_a_warning_pair_alone_keeps_nothing() -> None:
    print("\na warning pair alone shows nothing on a quiet build")
    player: Plays = _fresh_player()
    kept: list[str] = _kept_in_order(player, _WARNING_PAIR)
    expected_gap("a warning pair alone keeps nothing, detail line included",
                 kept == [], f"kept {kept}")


def test_a_build_streams_only_the_error_pair_to_the_screen() -> None:
    print("\na build's streamed lines reach the screen filtered by the player")
    streamed: list[str] = ["$ make -j1 prism", *_WARNING_PAIR, *_ERROR_PAIR]

    def fake_run_make(root: Path, target: str, log: Callable[[str], None], *,
                      jobs: int, env: Mapping[str, str] | None = None) -> bool:
        for line in streamed:
            log(line)
        return True

    player: Plays = _fresh_player()
    kept: list[str] = []

    def log(line: str) -> None:
        if player.keeps(line):
            kept.append(line)

    original = make_mod.run_make
    make_mod.run_make = fake_run_make
    try:
        player.build(log, jobs=1, target=_BUILD_TARGET)
    finally:
        make_mod.run_make = original
    expected_gap("a build's warning pair never reaches the screen",
                 kept == _ERROR_PAIR, f"kept {kept}")


def main() -> int:
    test_a_quiet_build_drops_a_warning_with_its_detail()
    test_a_warning_pair_alone_keeps_nothing()
    test_a_build_streams_only_the_error_pair_to_the_screen()

    print()
    print(f"{_gap_counts['known']} expected failure(s), {_gap_counts['closed']} closed")
    if _failures:
        print(f"{_failures} check(s) FAILED")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    exit_code: int = main()
    sys.exit(exit_code)

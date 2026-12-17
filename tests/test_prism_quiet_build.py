#!/usr/bin/env python3
"""Prism's player filters a quiet build by the diagnostic a line belongs to.

rgbasm prints a warning as a header plus an indented detail line. A player that
tests each line alone keeps every detail line, so a quiet build still shows the
detail of every warning. The player must remember whether the last header was an
error, so a detail line follows its header: an error's pair is kept, a warning's
is dropped.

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
_QUIET_BUILD_START = "$ make -j4 prism"

# Real lines from a `make -j10` prism build, cut at the screen edge: each holds a
# `warning:` severity word and no error.
_INTERLEAVED_WARNINGS = [
    '(1) -> includes.asm(2) -> constants.asmwarning: warning: wram.asm(1) -> includes.asmgfx.asm(1) -> includes.asm(2) -> constants',
    '(1) -> macros.asm(4) -> macros/event.asm(445) -> macros/enum.asm::enum(18)warning: warning: text.asm(1) -> includes.asm(2) ->',
    '(20)warning: warning: gfx.asmmain.asm(1) -> includes.asm(1) -> includes.asm(2) -> constants.asm: [-Wobsolete]',
    '(4) -> macros/event.asm(195) -> macros/enum.asm::constwarning: warning: (38)main.asm: [-Wobsolete]',
    '(165)warning: warning: warning: wram.asmwarning: (1) -> includes.asmtext.asm: [-Wobsolete]',
    '(2) -> constants.asmwarning: warning: maps.asmgfx.asm(1) -> includes.asm`scriptstartasm_command =` is deprecated; use `DEF scr',
    '(41) -> constants/misc_constants.asmwarning: warning: warning: main.asmmaps.asm(1) -> includes.asm(1) -> includes.asm(2) -> co',
    'gfx.asm(1) -> includes.asmwarning: warning: main.asmwarning: (1) -> includes.asmmaps.asm(2) -> constants.asm(1) -> includes.as',
]

# Constructed from the same shape: the tail of one write glued to an error header,
# so only text precedes the severity word (never `: error:` or `: fatal:`).
_GLUED_ERROR_070 = "includes.asm(2) -> macros/event.asmerror: main.asm(3):"
_GLUED_ERROR_104 = "includes.asm(2) -> macros/event.asmerror: syntax error, unexpected end of line"
_GLUED_FATAL = "includes.asm(2) -> macros/event.asmFATAL: bad.asm(2):"
_GLUED_ERRORS = [_GLUED_ERROR_070, _GLUED_ERROR_104, _GLUED_FATAL]
_GLUED_ERROR_WITH_COLON = "includes.asm(2) -> macros/event.asmerror: error: x"
_MAKE_FAILURE = "make: *** [Makefile:12: prism] Error 1"
_gap_counts: dict[str, int] = {"known": 0, "closed": 0}


def check(label: str, cond: bool, detail: str = "") -> None:
    global _failures
    print(f"  [{'OK  ' if cond else 'FAIL'}] {label}{f' — {detail}' if detail else ''}")
    if not cond:
        _failures += 1


def expected_gap(label: str, invariant_holds: bool, detail: str = "") -> None:
    """Assert an invariant we want but do not yet meet: an expected failure by hand.

    While it fails it prints XFAIL and leaves the failure count alone. Once it
    holds it prints XPASS and counts as a failure, so the marker cannot outlive
    the fix.
    """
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
    check("only the error pair of a warning, error, warning run is kept",
                 kept == _ERROR_PAIR, f"kept {kept}")


def test_a_warning_pair_alone_keeps_nothing() -> None:
    print("\na warning pair alone shows nothing on a quiet build")
    player: Plays = _fresh_player()
    kept: list[str] = _kept_in_order(player, _WARNING_PAIR)
    check("a warning pair alone keeps nothing, detail line included",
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
    check("a build's warning pair never reaches the screen",
                 kept == _ERROR_PAIR, f"kept {kept}")


def _kept_after_build_start(player: Plays, lines: list[str]) -> list[str]:
    player.keeps(_QUIET_BUILD_START)
    return _kept_in_order(player, lines)


def test_an_interleaved_warning_is_dropped() -> None:
    print("\nprism's quiet filter drops a warning that arrives glued to other output")
    player: Plays = _fresh_player()
    kept: list[str] = _kept_after_build_start(player, _INTERLEAVED_WARNINGS)
    expected_gap("no interleaved warning line is kept",
                 kept == [], f"kept {len(kept)} of {len(_INTERLEAVED_WARNINGS)}: {kept}")


def test_a_glued_error_header_is_kept() -> None:
    print("\nprism's quiet filter keeps an error header that arrives glued to other output")
    for glued in _GLUED_ERRORS:
        player: Plays = _fresh_player()
        kept: list[str] = _kept_after_build_start(player, [glued])
        expected_gap(f"{glued[-40:]!r} is kept", kept == [glued], f"kept {kept}")


def test_a_build_streams_glued_errors_and_no_interleaved_warnings() -> None:
    print("\na build's streamed interleaved output reaches the screen filtered by the player")
    streamed: list[str] = ["$ make -j1 prism", *_INTERLEAVED_WARNINGS,
                           *_ERROR_PAIR, _GLUED_ERROR_070]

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
    expected_gap("a build shows the error pair and the glued error header only",
                 kept == [*_ERROR_PAIR, _GLUED_ERROR_070], f"kept {len(kept)} lines")


def test_guards_around_the_interleaved_warning_rule() -> None:
    print("\nguards: what a quiet build keeps and drops stays as it is")
    fatal_pair: list[str] = ["FATAL: bad.asm(2):", "    something went wrong"]
    keeps_expected: dict[str, tuple[list[str], list[str]]] = {
        "a glued line that carries `: error:` is kept":
            ([_GLUED_ERROR_WITH_COLON], [_GLUED_ERROR_WITH_COLON]),
        "an intact FATAL header and its detail are kept": (fatal_pair, fatal_pair),
        "an intact error pair is kept": (_ERROR_PAIR, _ERROR_PAIR),
        "a make failure line is kept": ([_MAKE_FAILURE], [_MAKE_FAILURE]),
        "an error-like detail line with no header open is dropped": ([_ERROR_PAIR[1]], []),
    }
    for label, (fed, expected) in keeps_expected.items():
        player: Plays = _fresh_player()
        kept: list[str] = _kept_after_build_start(player, fed)
        check(label, kept == expected, f"kept {kept}")


def main() -> int:
    test_a_quiet_build_drops_a_warning_with_its_detail()
    test_a_warning_pair_alone_keeps_nothing()
    test_a_build_streams_only_the_error_pair_to_the_screen()
    test_an_interleaved_warning_is_dropped()
    test_a_glued_error_header_is_kept()
    test_a_build_streams_glued_errors_and_no_interleaved_warnings()
    test_guards_around_the_interleaved_warning_rule()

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

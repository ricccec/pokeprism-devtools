#!/usr/bin/env python3
"""`EVENT_0` may be declared in constants.asm or at the top of event_flags.asm.

Flag values are save-file bit positions, so both layouts must read identically.

    python tests/test_event_flag_layouts.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import cast

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import prism_fixture  # noqa: E402  # pyright: ignore[reportMissingImports]

from pokeprism_devtools import maplint  # noqa: E402  # pyright: ignore[reportMissingTypeStubs]
from pokeprism_devtools.dev_server import event_flag_ids  # noqa: E402  # pyright: ignore[reportMissingTypeStubs]
from pokeprism_devtools.maplint.context import LintContext  # noqa: E402  # pyright: ignore[reportMissingTypeStubs]
from pokeprism_devtools.prism.edits import removal  # noqa: E402  # pyright: ignore[reportMissingTypeStubs]
from pokeprism_devtools.prism.events import eventflags  # noqa: E402  # pyright: ignore[reportMissingTypeStubs]

_TEMPORARY = [f"EVENT_{i}" for i in range(8)]
_EXPECTED = {
    **{name: i for i, name in enumerate(_TEMPORARY)},
    "EVENT_FIRST_PERMANENT": 8,
    "EVENT_AFTER_SKIP": 10,
}

_failures = 0


def check(label: str, cond: bool, detail: object = "") -> None:
    global _failures
    mark = "OK  " if cond else "FAIL"
    print(f"  [{mark}] {label}{'' if cond or detail == '' else f': {detail}'}")
    if not cond:
        _failures += 1


def _declare_flags(root: Path, *, zero_in_parent: bool) -> None:
    zero = "\tconst EVENT_0\n"
    include = 'INCLUDE "constants/event_flags.asm"\n'
    parent = "\tconst_def\n" + (zero if zero_in_parent else "") + include
    body = (
        ("" if zero_in_parent else zero)
        + "".join(f"\tconst {name}\n" for name in _TEMPORARY[1:])
        + "\tconst EVENT_FIRST_PERMANENT\n\tconst skip\n\tconst EVENT_AFTER_SKIP\n"
        + "NUM_EVENTS EQU const_value\n"
    )
    (root / "constants.asm").write_text(parent)
    (root / "constants" / "event_flags.asm").write_text(body)


def _check_values(root: Path) -> None:
    flags = eventflags.load(root)
    check("eventflags reads every value", flags.by_name == _EXPECTED, flags.by_name)
    check("NUM_EVENTS is 11", flags.num_events == 11, flags.num_events)

    listed = event_flag_ids.list_event_flags(root)
    ids = {f["name"]: f["id"] for f in listed}
    check("prism-dev's inventory has the same ids", ids == _EXPECTED, ids)


def _check_free_refuses_temporary_flags(root: Path) -> None:
    for name in _TEMPORARY:
        flags = eventflags.load(root)
        try:
            flags.free(name)
            refused = False
        except eventflags.FlagError:
            refused = True
        check(f"free() refuses {name}", refused)


def _check_unused_lint_ignores_temporary_flags(root: Path) -> None:
    findings = [d.message for d in maplint.run(LintContext(root))
                if d.code == "flag-unused"]
    reported = {message.split()[0] for message in findings}
    check("flag-unused reports only permanent flags",
          reported == {"EVENT_FIRST_PERMANENT", "EVENT_AFTER_SKIP"}, reported)


def _check_removal_leaves_temporary_flag(root: Path, name: str) -> None:
    (root / "maps" / "TownD.asm").write_text(
        "TownD_MapEventHeader:: db 0, 0\n\n"
        ".Warps\n\tdb 0\n\n.CoordEvents\n\tdb 0\n\n.BGEvents\n\tdb 0\n\n"
        ".ObjectEvents\n\tdb 1\n"
        "\tperson_event SPRITE_NPC, 3, 3, SPRITEMOVEDATA_STANDING_DOWN, 0, 0, -1, -1, "
        f"PAL_OW_RED, PERSONTYPE_TEXTFP, 0, SomeScript, {name}\n"
    )
    result = removal.remove(root, "TOWN_D", at=(3, 3))
    touched = [e.path for e in result.edits]
    check(f"removing the only object gated by {name} frees nothing",
          touched == ["maps/TownD.asm"], touched)


def main() -> int:
    for zero_in_parent in (True, False):
        where = "constants.asm" if zero_in_parent else "event_flags.asm"
        print(f"\nEVENT_0 declared in {where}")
        with tempfile.TemporaryDirectory() as tmp:
            root = cast(Path, prism_fixture._fixture(Path(tmp)))  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            _declare_flags(root, zero_in_parent=zero_in_parent)
            _check_values(root)
            _check_free_refuses_temporary_flags(root)
            _check_unused_lint_ignores_temporary_flags(root)
            for name in ("EVENT_0", "EVENT_3"):
                _check_removal_leaves_temporary_flag(root, name)

    print()
    if _failures:
        print(f"{_failures} check(s) FAILED")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Ten-minute non-legendary sims: average adventurer kills per defender lifespan."""

from __future__ import annotations

import statistics

import pytest

from dungeons_desktops.core.geometry import Rect
from dungeons_desktops.desktop.session import DEFENDERS, DesktopSession
from dungeons_desktops.desktop.windows import FakeWindowSource, WindowRecord
from dungeons_desktops.game.unlocks import DEFENDER_NAMES

STEP = 1 / 60
DURATION = 600.0
"""Simulated seconds of desktop play per defender."""


def _windows() -> FakeWindowSource:
    return FakeWindowSource(
        [
            WindowRecord(1, Rect(180, 180, 420, 260)),
            WindowRecord(2, Rect(680, 320, 360, 240)),
            WindowRecord(3, Rect(420, 520, 300, 180)),
        ]
    )


def _simulate(kind: str, *, duration: float = DURATION, seed: int = 1) -> dict:
    """Run one non-legendary defender alone for `duration` seconds of play."""
    screen, usable = Rect(0, 0, 1400, 900), Rect(0, 30, 1400, 800)
    session = DesktopSession(
        screen,
        usable,
        _windows(),
        seed=seed,
        defenders=(kind,),
        legendary_prefs=(),
        enforce_unlocks=False,
    )
    assert session.defender == kind
    assert not session.is_legendary(kind)

    lives: list[int] = []
    life_start = session.kills
    cohort = frozenset(id(monster) for monster in session.live_monsters)
    assert cohort, f"{kind} did not summon"

    steps = round(duration / STEP)
    for _ in range(steps):
        session.advance(STEP)
        current = frozenset(id(monster) for monster in session.live_monsters)
        if cohort and not cohort & current:
            lives.append(session.kills - life_start)
            life_start = session.kills
            cohort = current

    if cohort:
        lives.append(session.kills - life_start)

    return {
        "kind": kind,
        "name": DEFENDER_NAMES[kind],
        "kills": session.kills,
        "deaths": max(0, len(lives) - (1 if cohort else 0)),
        "lifespans": lives,
        "average": statistics.mean(lives) if lives else 0.0,
        "alive": bool(cohort),
    }


@pytest.mark.slow
def test_default_defender_average_kills_per_lifespan(capsys):
    """Each non-legendary roster monster plays alone for ten simulated minutes."""
    rows = [_simulate(kind) for kind in DEFENDERS]
    width = max(len(row["name"]) for row in rows)
    with capsys.disabled():
        print()
        print(f"Non-legendary defenders, {DURATION:.0f}s simulated each")
        print(f"{'Defender':<{width}}  avg kills/life  deaths  total kills  lives")
        print("-" * (width + 48))
        for row in rows:
            print(
                f"{row['name']:<{width}}  {row['average']:13.2f}  {row['deaths']:6d}  "
                f"{row['kills']:11d}  {row['lifespans']}"
            )

    assert len(rows) == len(DEFENDERS)
    assert all(row["lifespans"] for row in rows)

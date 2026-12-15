"""pipeline.evkit.locate: a quote in Cyrillic (or Greek) with numbers is not "only numbers" (block MK, 2026-10-27)."""

from __future__ import annotations

from pipeline.evkit.locate import _thin


def test_a_russian_quote_with_numbers_is_not_thin():
    assert _thin(["выпуск чипов вырос в 2,6 раза до 7,5 млн штук"]) == ""


def test_numbers_alone_are_still_thin():
    assert _thin(["2,6 7,5 2023 1250"]) != ""

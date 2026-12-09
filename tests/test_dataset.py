"""Tests for vehicle damage dataset conversion."""

import pytest

from scripts.prepare_dataset import (
    discover_classes,
    polygon_to_bbox,
)


def test_polygon_to_bbox():
    result = polygon_to_bbox(
        [100, 300, 300, 100],
        [100, 100, 300, 300],
        400,
        400,
    )

    assert result == pytest.approx((0.5, 0.5, 0.5, 0.5))


def test_outside_coordinates():
    result = polygon_to_bbox(
        [-100, 500, 500, -100],
        [-100, -100, 500, 500],
        400,
        400,
    )

    assert result == pytest.approx((0.5, 0.5, 1.0, 1.0))


def test_degenerate_polygon():
    assert (
        polygon_to_bbox(
            [100, 100, 100],
            [100, 200, 300],
            400,
            400,
        )
        is None
    )


def test_mismatched_coordinates():
    assert (
        polygon_to_bbox(
            [100, 200, 300],
            [100, 200],
            400,
            400,
        )
        is None
    )


def test_empty_polygon():
    assert (
        polygon_to_bbox(
            [],
            [],
            400,
            400,
        )
        is None
    )


def test_nonfinite_coordinates():
    assert (
        polygon_to_bbox(
            [100, float("nan"), 300],
            [100, 200, 300],
            400,
            400,
        )
        is None
    )


def test_discover_classes():
    dataset = {
        "image.jpg": {
            "regions": [
                {"class": "rach"},
                {"class": "mop_lom"},
                {"class": "rach"},
            ]
        }
    }

    assert discover_classes(dataset) == [
        "mop_lom",
        "rach",
    ]

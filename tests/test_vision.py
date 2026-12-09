"""Tests for vehicle image extraction."""

import pytest
from PIL import Image

from src.agents.vision import (
    VisionAgent,
    VisionExtractionError,
)
from src.config import SAMPLE_DIR


def test_left_side_damage():
    evidence = VisionAgent().extract(SAMPLE_DIR / "damage-left-side.svg")[0]

    assert evidence.attributes["damage_status"] == "indicated"
    assert evidence.attributes["damage_zone"] == "front_left_door"
    assert evidence.attributes["synthetic"] is True


def test_front_bumper():
    evidence = VisionAgent().extract(SAMPLE_DIR / "damage-front-bumper.svg")[0]

    assert evidence.attributes["damage_status"] == "not_indicated"
    assert evidence.attributes["damage_zone"] == "front_bumper"


def test_rear_view():
    evidence = VisionAgent().extract(SAMPLE_DIR / "damage-rear-view.svg")[0]

    assert evidence.attributes["damage_status"] == "not_indicated"
    assert evidence.attributes["damage_zone"] == "rear_body"


def test_raster_without_backend(tmp_path):
    path = tmp_path / "vehicle.png"

    Image.new("RGB", (640, 480), "white").save(path)

    evidences = VisionAgent().extract(path)

    assert evidences[0].attributes["width"] == 640
    assert evidences[1].attributes["damage_status"] == "unknown"
    assert evidences[1].confidence == 0.0


def test_corrupted_image(tmp_path):
    path = tmp_path / "invalid.png"
    path.write_text("Not an image")

    with pytest.raises(VisionExtractionError):
        VisionAgent().extract(path)


def test_missing_image(tmp_path):
    with pytest.raises(VisionExtractionError):
        VisionAgent().extract(tmp_path / "missing.jpg")


def test_invalid_svg(tmp_path):
    path = tmp_path / "invalid.svg"
    path.write_text("<invalid/>")

    with pytest.raises(VisionExtractionError):
        VisionAgent().extract(path)


def test_low_resolution(tmp_path):
    path = tmp_path / "small.png"

    Image.new("RGB", (32, 32), "white").save(path)

    evidences = VisionAgent().extract(path)

    assert evidences[0].attributes["quality"] == "low"


def test_unannotated_svg(tmp_path):
    path = tmp_path / "unknown.svg"

    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><rect width="100" height="100"/></svg>'
    )

    evidence = VisionAgent().extract(path)[0]

    assert evidence.attributes["damage_status"] == "unknown"


def test_mock_vision_backend(tmp_path):
    class MockBackend:
        def predict(self, path):
            return [
                {
                    "damage_zone": "front_bumper",
                    "confidence": 0.85,
                }
            ]

    path = tmp_path / "vehicle.png"

    Image.new("RGB", (640, 480), "white").save(path)

    evidences = VisionAgent(backend=MockBackend()).extract(path)

    assert evidences[1].confidence == 0.85
    assert evidences[1].attributes["damage_zone"] == "front_bumper"

"""Tests for the Sunsa sensors."""

from custom_components.sunsa.sensor import SENSORS, SunsaSensor

from .conftest import DEVICE_ID


def read_sensors(coordinator) -> dict:
    """Return the value of every sensor of the wand, by key."""
    return {
        description.key: SunsaSensor(coordinator, DEVICE_ID, description).native_value
        for description in SENSORS
    }


def test_sensor_values(coordinator):
    assert read_sensors(coordinator) == {
        "batteryPercentage": "75",
        "temperature": 83.0,
        "defaultSmartHomeDirection": "left",
        "blindType": "vertical",
    }


def test_missing_reading_is_unknown(coordinator, device):
    del device["temperature"]

    assert read_sensors(coordinator)["temperature"] is None

"""Fixtures for the Sunsa tests. No Home Assistant instance and no Sunsa cloud is needed."""

from unittest.mock import AsyncMock, Mock

import pytest

from custom_components.sunsa.coordinator import SunsaDataUpdateCoordinator

DEVICE_ID = 101


@pytest.fixture
def device() -> dict:
    """Return a made-up wand, shaped like the ones in the Sunsa response."""
    return {
        "idDevice": DEVICE_ID,
        "name": "Test Blind",
        "isConnected": True,
        "position": 0,
        "defaultSmartHomeDirection": {"value": 1, "text": "Left"},
        "blindType": {"value": 3, "text": "Vertical"},
        "batteryPercentage": "75",
        "temperature": {"value": 83.0, "text": "83°F"},
    }


@pytest.fixture
def coordinator(device) -> SunsaDataUpdateCoordinator:
    """
    Return a coordinator that holds the wand and has a mocked Sunsa client.

    It skips Home Assistant's own setup, which needs a running instance and changes
    between versions.
    """
    coordinator = object.__new__(SunsaDataUpdateCoordinator)
    coordinator.data = {DEVICE_ID: device}
    coordinator.last_update_success = True
    coordinator.sunsa = AsyncMock()
    # By default Sunsa accepts the requested position as it is
    coordinator.sunsa.update_device.side_effect = lambda device_id, position: position
    coordinator.async_update_listeners = Mock()
    coordinator._accepted_positions = {}
    return coordinator

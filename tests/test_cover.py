"""Tests for the Sunsa covers."""

import asyncio

import pytest
from pysunsa.exceptions import PysunsaError

from homeassistant.exceptions import HomeAssistantError

from custom_components.sunsa.cover import SunsaCover, SunsaTiltCover

from .conftest import DEVICE_ID


@pytest.mark.parametrize(
    ("direction", "sign"),
    [("Right", 1), ("Left", -1), ("Down", 1), ("Up", -1)],
)
def test_positions_follow_the_closing_direction(coordinator, device, direction, sign):
    device["defaultSmartHomeDirection"]["text"] = direction
    cover = SunsaCover(coordinator, DEVICE_ID)

    asyncio.run(cover.async_set_cover_position(position=60))
    assert device["position"] == 40 * sign
    assert cover.current_cover_position == 60

    asyncio.run(cover.async_close_cover())
    assert device["position"] == 100 * sign
    assert cover.is_closed

    asyncio.run(cover.async_open_cover())
    assert device["position"] == 0
    assert not cover.is_closed


@pytest.mark.parametrize(
    ("tilt", "position"),
    [(0, 100), (30, 40), (50, 0), (70, -40), (100, -100)],
)
def test_tilt_covers_both_closing_directions(coordinator, device, tilt, position):
    cover = SunsaTiltCover(coordinator, DEVICE_ID)

    asyncio.run(cover.async_set_cover_tilt_position(tilt_position=tilt))

    assert device["position"] == position
    assert cover.current_cover_tilt_position == tilt
    assert cover.is_closed == (tilt in (0, 100))


def test_unique_ids_do_not_change(coordinator):
    """A new unique id would give existing installations new, duplicate entities."""
    assert SunsaCover(coordinator, DEVICE_ID).unique_id == "101"
    assert SunsaTiltCover(coordinator, DEVICE_ID).unique_id == "101-tilt"


def test_move_shows_the_position_that_sunsa_accepted(coordinator):
    coordinator.sunsa.update_device.side_effect = None
    coordinator.sunsa.update_device.return_value = -50
    cover = SunsaCover(coordinator, DEVICE_ID)

    asyncio.run(cover.async_set_cover_position(position=55))

    coordinator.sunsa.update_device.assert_awaited_once_with(DEVICE_ID, -45)
    assert cover.current_cover_position == 50
    coordinator.async_update_listeners.assert_called_once()


@pytest.mark.parametrize("error", [PysunsaError(500, "Server error"), TimeoutError()])
def test_failed_move_raises_and_keeps_the_position(coordinator, device, error):
    coordinator.sunsa.update_device.side_effect = error
    cover = SunsaCover(coordinator, DEVICE_ID)

    with pytest.raises(HomeAssistantError):
        asyncio.run(cover.async_close_cover())

    assert device["position"] == 0


def test_disconnected_wand_is_unavailable(coordinator, device):
    cover = SunsaCover(coordinator, DEVICE_ID)
    assert cover.available

    device["isConnected"] = False

    assert not cover.available


def test_tilt_cover_has_the_blind_name_and_a_tilt_entity_id(coordinator):
    cover = SunsaTiltCover(coordinator, DEVICE_ID)

    assert cover.name is None
    assert cover.suggested_object_id == "tilt"

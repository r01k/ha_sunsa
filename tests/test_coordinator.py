"""Tests for the Sunsa coordinator."""

import asyncio

from .conftest import DEVICE_ID


def test_move_during_a_fetch_is_not_overwritten(coordinator, device):
    """The fetched position is older than a move that was accepted in the meantime."""

    async def fetch_while_moving():
        stale = dict(device)
        await coordinator.async_move(DEVICE_ID, 100)
        return [stale]

    coordinator.sunsa.get_devices.side_effect = fetch_while_moving

    data = asyncio.run(coordinator._async_update_data())

    assert data[DEVICE_ID]["position"] == 100

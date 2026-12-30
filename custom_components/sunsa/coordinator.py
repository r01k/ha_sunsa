
# https://developers.home-assistant.io/docs/integration_fetching_data/#coordinated-single-api-poll-for-data-for-all-entities

"""Provides the Sunsa DataUpdateCoordinator."""


import asyncio
from typing import Any

from pysunsa import Pysunsa
from pysunsa.exceptions import PysunsaError

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ATTR_POSITION,
    DOMAIN,
    IDDEVICE,
    LOGGER,
    UPDATE_INTERVAL,
    UPDATE_TIMEOUT,
    USER_ID,
)


class SunsaDataUpdateCoordinator(DataUpdateCoordinator):
    """Coordinator is responsible for updating devices."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.sunsa = Pysunsa(
            async_get_clientsession(hass),
            entry.data[USER_ID],
            entry.data[CONF_API_KEY]
        )
        # Positions accepted since the last fetch started, by device id
        self._accepted_positions: dict[int, int] = {}

    async def async_move(self, sunsa_device_id: int, position: int) -> None:
        """Move a blind and show the position that Sunsa accepted without waiting."""
        accepted = await self.sunsa.update_device(sunsa_device_id, position)
        if accepted is None:
            return
        self._accepted_positions[sunsa_device_id] = accepted
        if sunsa_device_id in self.data:
            self.data[sunsa_device_id][ATTR_POSITION] = accepted
        self.async_update_listeners()

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch devices data from Sunsa."""
        self._accepted_positions.clear()
        try:
            async with asyncio.timeout(UPDATE_TIMEOUT):
                devices = await self.sunsa.get_devices()
        except PysunsaError as error:
            if error.status_code == 401:
                raise ConfigEntryAuthFailed() from error
            raise UpdateFailed(error) from error

        # Updated info for all devices
        data = {dev[IDDEVICE]: dev for dev in devices}
        # A move during the fetch is newer than the position that was fetched
        for sunsa_device_id, position in self._accepted_positions.items():
            if sunsa_device_id in data:
                data[sunsa_device_id][ATTR_POSITION] = position
        return data

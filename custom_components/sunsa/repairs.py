"""Repairs for the Sunsa integration."""


from __future__ import annotations

from homeassistant.components import automation, script
from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from .const import CONF_TILT_OFFERED, DEFAULT_SMART_HOME_DIRECTION, DOMAIN, TILT_KEY
from .cover import SunsaTiltCover

from pysunsa import DOWN, RIGHT


class TiltOffer:
    """The one-time offer to enable the tilt covers on an existing installation."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the offer."""
        self._hass = hass
        self._entry = entry
        self._registry = er.async_get(hass)
        self._issue_id = f"tilt_covers_{entry.entry_id}"

    @property
    def is_available(self) -> bool:
        """Return true if the wands are loaded, which the repair needs."""
        return self._entry.state is ConfigEntryState.LOADED

    @property
    def _covers(self) -> list[tuple[er.RegistryEntry, er.RegistryEntry]]:
        """Return the position and tilt cover of each wand."""
        covers = {
            cover.unique_id: cover
            for cover in er.async_entries_for_config_entry(
                self._registry, self._entry.entry_id
            )
            if cover.domain == Platform.COVER
        }
        return [
            (cover, covers[f"{unique_id}-{TILT_KEY}"])
            for unique_id, cover in covers.items()
            if f"{unique_id}-{TILT_KEY}" in covers
        ]

    def update_issue(self) -> None:
        """Raise the repair unless the user already answered or enabled a tilt cover."""
        if self._entry.options.get(CONF_TILT_OFFERED):
            return
        if not SunsaTiltCover.is_supported() or not self._covers:
            self.delete_issue()
            return
        if any(tilt.disabled_by is None for _, tilt in self._covers):
            self.close()
            return
        ir.async_create_issue(
            self._hass,
            DOMAIN,
            self._issue_id,
            data={"entry_id": self._entry.entry_id},
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key="tilt_covers",
            translation_placeholders={"account": self._entry.title},
        )

    def close(self) -> None:
        """Never raise the repair again."""
        self._hass.config_entries.async_update_entry(
            self._entry, options={**self._entry.options, CONF_TILT_OFFERED: True}
        )
        self.delete_issue()

    def delete_issue(self) -> None:
        """Delete the repair."""
        ir.async_delete_issue(self._hass, DOMAIN, self._issue_id)

    def enable_tilt(self) -> None:
        """Enable the tilt covers, except the ones the user disabled himself."""
        for _, tilt in self._covers:
            if tilt.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
                self._registry.async_update_entity(tilt.entity_id, disabled_by=None)

    def describe_covers(self) -> str:
        """Return a table with the tilt cover and tilt values of each wand."""
        devices = self._hass.data[DOMAIN][self._entry.entry_id].data
        rows = [
            "| Position cover | Tilt cover | Tilt | Position 60 becomes |",
            "| --- | --- | --- | --- |",
        ]
        for position, tilt in self._covers:
            device = devices.get(int(position.unique_id))
            if device is None:
                continue
            closes_forwards = device[DEFAULT_SMART_HOME_DIRECTION]["text"] in (
                RIGHT,
                DOWN,
            )
            values = "position / 2 | 30" if closes_forwards else "100 - position / 2 | 70"
            rows.append(f"| `{position.entity_id}` | `{tilt.entity_id}` | {values} |")
        return "\n".join(rows)

    def find_users(self) -> list[str]:
        """Return the automations and scripts using the position covers."""
        users: set[str] = set()
        for position, _ in self._covers:
            users.update(automation.automations_with_entity(self._hass, position.entity_id))
            users.update(script.scripts_with_entity(self._hass, position.entity_id))
            if position.device_id:
                users.update(
                    automation.automations_with_device(self._hass, position.device_id)
                )
                users.update(script.scripts_with_device(self._hass, position.device_id))
        return [self._describe_user(user) for user in sorted(users)]

    def _describe_user(self, entity_id: str) -> str:
        """Return the name and entity id of an automation or script."""
        state = self._hass.states.get(entity_id)
        return f"{state.name} (`{entity_id}`)" if state else f"`{entity_id}`"


class TiltRepairFlow(RepairsFlow):
    """Lets the user enable the tilt covers or keep only the position covers."""

    def __init__(self, offer: TiltOffer) -> None:
        """Initialize the flow."""
        self._offer = offer

    async def async_step_init(self, user_input: dict[str, str] | None = None) -> FlowResult:
        """Ask the user to choose."""
        if not self._offer.is_available:
            return self.async_abort(reason="not_loaded")
        return self.async_show_menu(
            step_id="init", menu_options=["enable_tilt", "keep_position"]
        )

    async def async_step_enable_tilt(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        """Show what uses the position covers, then enable the tilt covers."""
        if not self._offer.is_available:
            return self.async_abort(reason="not_loaded")
        if user_input is not None:
            self._offer.enable_tilt()
            return self._finish()
        users = self._offer.find_users()
        return self.async_show_form(
            step_id="enable_tilt",
            description_placeholders={
                "covers": self._offer.describe_covers(),
                "user_count": str(len(users)),
                "users": "\n".join(f"- {user}" for user in users),
            },
        )

    async def async_step_keep_position(
        self, user_input: dict[str, str] | None = None
    ) -> FlowResult:
        """Leave the tilt covers disabled."""
        return self._finish()

    def _finish(self) -> FlowResult:
        """Close the repair for good."""
        self._offer.close()
        return self.async_create_entry(title="", data={})


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict[str, str | int | float | None] | None,
) -> RepairsFlow:
    """Create the flow that fixes an issue."""
    entry = hass.config_entries.async_get_entry(data["entry_id"])
    return TiltRepairFlow(TiltOffer(hass, entry))

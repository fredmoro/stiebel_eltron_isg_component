"""Button platform for stiebel_eltron_isg."""

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from pystiebeleltron import ControllerModel

from .const import RESET_HEATPUMP
from .coordinator import StiebelEltronConfigEntry, StiebelEltronDataCoordinator
from .entity import StiebelEltronISGEntity

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class StiebelEltronISGButtonDescription(ButtonEntityDescription):
    """Stiebel Eltron ISG button description."""

    press_action: Callable[[StiebelEltronDataCoordinator], Coroutine[Any, Any, None]]


BUTTONS = [
    StiebelEltronISGButtonDescription(
        key=RESET_HEATPUMP,
        translation_key=RESET_HEATPUMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        press_action=lambda coordinator: coordinator.async_reset_heatpump(),
    ),
]


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: StiebelEltronConfigEntry,
    async_add_devices: AddEntitiesCallback,
) -> None:
    """Set up the button platform."""
    coordinator = entry.runtime_data
    if coordinator.model is ControllerModel.WPM_2:
        if entry.data.get("wpm2_local_registers", False):
            async_add_devices([
                Wpm2ClockSyncButton(
                    coordinator,
                    entry,
                    StiebelEltronISGButtonDescription(
                        key="wpm2_sync_clock",
                        translation_key="wpm2_sync_clock",
                        icon="mdi:clock-sync-outline",
                        press_action=lambda coordinator: (
                            coordinator.async_sync_wpm2_clock()
                        ),
                    ),
                )
            ])
        return

    async_add_devices(
        StiebelEltronISGButtonEntity(coordinator, entry, description)
        for description in BUTTONS
    )


class StiebelEltronISGButtonEntity(StiebelEltronISGEntity, ButtonEntity):
    """stiebel_eltron_isg button class."""

    entity_description: StiebelEltronISGButtonDescription

    def __init__(
        self,
        coordinator: StiebelEltronDataCoordinator,
        config_entry: StiebelEltronConfigEntry,
        description: StiebelEltronISGButtonDescription,
    ) -> None:
        """Initialize the button."""
        self.entity_description = description
        super().__init__(coordinator, config_entry)

    async def async_press(self) -> None:
        """Trigger the button action."""
        await self.entity_description.press_action(self.coordinator)

    @property
    def available(self) -> bool:
        """Follow connectivity without requiring a data field like other entities."""
        return self.coordinator.last_update_success


class Wpm2ClockSyncButton(StiebelEltronISGButtonEntity):
    """Offer clock writes only after the configured local map is detected."""

    @property
    def available(self) -> bool:
        """Require both a matching write-map signature and a ready CAN bus."""
        return self.coordinator.wpm2_clock_write_available

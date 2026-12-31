"""Coordinator class for Ariston module."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
import logging

from .ariston_nimbus_api.base_device import AristonBaseDevice
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

# Failed polls in a row tolerated before entities become unavailable.
MAX_TOLERATED_FAILURES = 3


class DeviceDataUpdateCoordinator(DataUpdateCoordinator):
    """Manages polling for state changes from the device."""

    def __init__(
        self,
        hass: HomeAssistant,
        device: AristonBaseDevice,
        scan_interval_seconds: int,
        coordinator_name: str,
        async_update_state: Callable,
    ) -> None:
        """Initialize the data update coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}-{device.name}-{coordinator_name}",
            update_interval=timedelta(seconds=scan_interval_seconds),
            update_method=self._async_update_tolerant,
        )

        self.device = device
        self._async_update_state = async_update_state
        self._consecutive_failures = 0
        self.failed_updates = 0
        self.skipped_failures = 0
        # Time of the last poll that returned fresh data from the cloud, and
        # of the last poll attempt (successful or not).
        self.last_success_time = None
        self.last_attempt_time = None

    async def _async_update_tolerant(self):
        """Keep the last values through short Ariston cloud outages.

        The cloud often fails a single poll (HTTP 500, timeout). Entities
        stay available with their previous values until
        MAX_TOLERATED_FAILURES polls in a row fail; then the error is raised
        and entities become unavailable as usual.
        """
        self.last_attempt_time = dt_util.utcnow()
        try:
            result = await self._async_update_state()
        except Exception as err:
            self._consecutive_failures += 1
            self.failed_updates += 1
            if self.last_update_success and self._consecutive_failures <= MAX_TOLERATED_FAILURES:
                self.skipped_failures += 1
                _LOGGER.debug(
                    "%s: update failed (%s), keeping previous values (%s/%s)",
                    self.name,
                    err,
                    self._consecutive_failures,
                    MAX_TOLERATED_FAILURES,
                )
                return self.data
            raise
        self._consecutive_failures = 0
        self.last_success_time = dt_util.utcnow()
        return result

    @property
    def consecutive_failures(self) -> int:
        """Failed polls in a row since the last successful one."""
        return self._consecutive_failures

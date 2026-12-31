"""Tests for the last sync time kept by the update coordinator."""

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parent / "custom_components" / "ariston_nimbus"

# Minimal Home Assistant stand-ins: the coordinator only needs the base
# DataUpdateCoordinator interface and dt_util.utcnow().
_now = [datetime(2026, 12, 31, 17, 0, tzinfo=timezone.utc)]


class _FakeCoordinator:
    def __init__(self, hass, logger, name, update_interval, update_method):
        self.name = name
        self.update_interval = update_interval
        self.update_method = update_method
        self.last_update_success = True
        self.data = None

    async def refresh(self):
        try:
            self.data = await self.update_method()
            self.last_update_success = True
        except Exception:  # noqa: BLE001
            self.last_update_success = False


def _stub(name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    sys.modules[name] = module
    return module


_stub("homeassistant")
_stub("homeassistant.core", HomeAssistant=object)
_stub("homeassistant.helpers")
_stub("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=_FakeCoordinator)
_stub("homeassistant.util")
_stub("homeassistant.util.dt", utcnow=lambda: _now[0])
sys.modules["homeassistant.util"].dt = sys.modules["homeassistant.util.dt"]
pkg = _stub("ariston_pkg")
pkg.__path__ = [str(ROOT)]
_stub("ariston_pkg.const", DOMAIN="ariston_nimbus")
_stub("ariston_pkg.ariston_nimbus_api")
_stub("ariston_pkg.ariston_nimbus_api.base_device", AristonBaseDevice=object)

import importlib  # noqa: E402

coordinator_module = importlib.import_module("ariston_pkg.coordinator")


class _Device:
    name = "Nimbus"


class LastSyncTest(unittest.TestCase):
    def test_last_sync_tracks_only_fresh_data(self):
        results = []

        async def update():
            outcome = results.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        coordinator = coordinator_module.DeviceDataUpdateCoordinator(
            None, _Device(), 60, "coordinator", update
        )
        self.assertIsNone(coordinator.last_success_time)

        async def run():
            start = _now[0]
            results.append({"t": 1})
            await coordinator.refresh()
            self.assertEqual(coordinator.last_success_time, start)

            # A transient cloud error keeps the old data and the old sync time.
            _now[0] = start + timedelta(minutes=1)
            results.append(RuntimeError("HTTP 500"))
            await coordinator.refresh()
            self.assertEqual(coordinator.data, {"t": 1})
            self.assertEqual(coordinator.last_success_time, start)
            self.assertEqual(coordinator.last_attempt_time, _now[0])
            self.assertEqual(coordinator.consecutive_failures, 1)

            # The next successful poll moves the sync time forward.
            _now[0] = start + timedelta(minutes=2)
            results.append({"t": 2})
            await coordinator.refresh()
            self.assertEqual(coordinator.last_success_time, _now[0])
            self.assertEqual(coordinator.consecutive_failures, 0)
            self.assertEqual(coordinator.failed_updates, 1)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()

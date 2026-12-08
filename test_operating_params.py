"""Tests for the GALEVO operating-parameter helpers and the menu scan API."""

import asyncio
from pathlib import Path
import sys
import types
import unittest

# The API package imports aiohttp/requests at module level; the helpers under
# test never use them, so lightweight stand-ins are enough here.
for _name in ("aiohttp", "requests"):
    sys.modules.setdefault(_name, types.ModuleType(_name))

sys.path.insert(
    0, str(Path(__file__).resolve().parent / "custom_components" / "ariston_nimbus")
)

from ariston_nimbus_api.ariston_api import AristonAPI, ConnectionException, RateLimitedException  # noqa: E402
import ariston_nimbus_api.ariston_api as api_module  # noqa: E402
from ariston_nimbus_api.galevo_device import AristonGalevoDevice  # noqa: E402
from runpy import run_path  # noqa: E402

MENU_SCAN = run_path(
    str(
        Path(__file__).resolve().parent
        / "custom_components"
        / "ariston_nimbus"
        / "menu_scan.py"
    )
)
scan_menu_items = MENU_SCAN["async_scan_menu_items"]


def _device(items, menu_items=None):
    device = AristonGalevoDevice(None, {"gw": "GW123"})
    device.data = {"items": items}
    device.menu_items = menu_items or []
    return device


class OperatingParameterTests(unittest.TestCase):
    """Helpers exposed as new Home Assistant entities."""

    def test_flow_return_delta(self):
        device = _device(
            [{"id": "ChFlowTemp", "zone": 0, "value": 38.5}],
            [{"id": 124, "value": 33.2}],
        )
        self.assertEqual(device.ch_flow_return_delta_value, 5.3)

    def test_flow_return_delta_missing_return(self):
        device = _device([{"id": "ChFlowTemp", "zone": 0, "value": 38.5}])
        self.assertIsNone(device.ch_flow_return_delta_value)

    def test_zone_heat_request(self):
        device = _device([{"id": "ZoneHeatRequest", "zone": 1, "value": True}])
        self.assertTrue(device.has_zone_heat_request(1))
        self.assertFalse(device.has_zone_heat_request(2))

    def test_heat_generator_presence(self):
        self.assertTrue(
            _device([{"id": "IsFlameOn", "zone": 0, "value": False}]).has_flame_on_value
        )
        self.assertFalse(_device([]).has_flame_on_value)

    def test_antilegionella(self):
        device = _device(
            [
                {"id": "AntilegionellaOnOff", "zone": 0, "value": 1},
                {"id": "AntilegionellaTemp", "zone": 0, "value": 60, "unit": "°C"},
                {
                    "id": "AntilegionellaFreq",
                    "zone": 0,
                    "value": 2,
                    "options": [1, 2],
                    "optTexts": ["Daily", "Weekly"],
                },
            ]
        )
        self.assertTrue(device.antilegionella_on_off_value)
        self.assertEqual(device.antilegionella_temp_value, 60)
        self.assertEqual(device.antilegionella_temp_unit, "°C")
        self.assertEqual(device.antilegionella_freq_value, "Weekly")

    def test_antilegionella_absent(self):
        device = _device([])
        self.assertIsNone(device.antilegionella_on_off_value)
        self.assertIsNone(device.antilegionella_freq_value)


class MenuScanTests(unittest.TestCase):
    """The diagnostics menu scan requests arbitrary item ids."""

    def test_menu_items_by_ids(self):
        api = AristonAPI.__new__(AristonAPI)
        api._AristonAPI__api_url = "https://example/api/v2/"
        requested = []

        async def fake_get(path):
            requested.append(path)
            return [{"id": 3, "value": 1}]

        api._async_get_no_retry = fake_get
        items = asyncio.run(api.async_get_menu_items_by_ids("GW1", [1, 2, 3]))
        self.assertEqual(items, [{"id": 3, "value": 1}])
        self.assertEqual(requested, ["https://example/api/v2/menuItems/GW1?menuItems=1,2,3"])

    def test_menu_items_by_ids_non_list(self):
        api = AristonAPI.__new__(AristonAPI)
        api._AristonAPI__api_url = "https://example/api/v2/"

        async def fake_get(path):
            return None

        api._async_get_no_retry = fake_get
        self.assertEqual(asyncio.run(api.async_get_menu_items_by_ids("GW1", [1])), [])



HP_MODE_ITEM = {
    "id": 340,
    "value": 9.0,
    "options": {"1": "Standby", "3": "Heating", "9": "Defrost"},
}


class MenuItemValueTests(unittest.TestCase):
    """Operating parameters read from the polled technical menu."""

    def test_enum_text(self):
        device = _device([], [HP_MODE_ITEM])
        self.assertEqual(device.get_menu_item_text(340), "Defrost")

    def test_numeric_value_and_missing(self):
        device = _device([], [{"id": 348, "value": 26.0}, {"id": 1, "error": True, "value": 5}])
        self.assertEqual(device.get_menu_item_value(348), 26.0)
        self.assertIsNone(device.get_menu_item_value(349))
        self.assertIsNone(device.get_menu_item_value(1))
        self.assertTrue(device.has_menu_item(348))
        self.assertFalse(device.has_menu_item(124))

    def test_defrost(self):
        for value, expected in ((9.0, True), (17.0, True), (3.0, False), (1.0, False)):
            device = _device([], [{"id": 340, "value": value}])
            self.assertEqual(device.is_defrost_active, expected, value)
        self.assertFalse(_device([]).is_defrost_active)

    def test_room_sensor(self):
        device = _device([])
        device.features = {"zones": [{"num": 1, "roomSens": False}, {"num": 2, "roomSens": True}]}
        self.assertFalse(device.zone_has_room_sensor(1))
        self.assertTrue(device.zone_has_room_sensor(2))


class MenuMergeTests(unittest.TestCase):
    """Missing or failed menu polls keep recent values for a while."""

    def test_failed_poll_keeps_values(self):
        device = _device([])
        device._merge_menu_items([{"id": 340, "value": 3.0}, {"id": 119, "value": 90}], now=0)
        device._merge_menu_items(RuntimeError(500), now=60)
        self.assertEqual(device.get_menu_item_text(340), "3")
        self.assertEqual(device.menu_poll_stats, {"ok": 1, "failed": 1})

    def test_fallback_poll_keeps_extended_items(self):
        device = _device([])
        device._merge_menu_items([{"id": 340, "value": 3.0}, {"id": 119, "value": 90}], now=0)
        device._merge_menu_items([{"id": 119, "value": 80}], now=180)
        self.assertEqual(device.get_menu_item_value(340), 3.0)
        self.assertEqual(device.get_menu_item_value(119), 80)

    def test_values_expire(self):
        device = _device([])
        device._merge_menu_items([{"id": 340, "value": 3.0}], now=0)
        device._merge_menu_items([], now=16 * 60)
        self.assertFalse(device.has_menu_item(340))

    def test_new_value_replaces_old(self):
        device = _device([])
        device._merge_menu_items([{"id": 340, "value": 3.0}], now=0)
        device._merge_menu_items([{"id": 340, "value": 9.0}], now=60)
        self.assertTrue(device.is_defrost_active)


class FakeResponse:
    def __init__(self, status):
        self.status = status
        self.ok = status < 400
        self.headers = {}
        self.content_length = 0

        class C:
            async def read(self_inner):
                return b"Requests are blocked"
        self.content = C()


class FakeSession:
    calls = 0
    status = 429

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def request(self, *a, **k):
        FakeSession.calls += 1
        return FakeResponse(FakeSession.status)


class RateLimitTests(unittest.TestCase):
    """HTTP 429 pauses all requests instead of retrying."""

    def setUp(self):
        api_module.aiohttp.ClientSession = FakeSession
        api_module.aiohttp.ClientTimeout = lambda **k: None
        FakeSession.calls = 0
        FakeSession.status = 429
        self.api = AristonAPI("u", "p")

    def test_429_no_retry_and_cooldown(self):
        with self.assertRaises(RateLimitedException):
            asyncio.run(self.api._async_get("https://x/menuItems"))
        self.assertEqual(FakeSession.calls, 1)
        self.assertGreater(self.api.blocked_until, 0)
        # During the pause nothing is sent at all.
        with self.assertRaises(RateLimitedException):
            asyncio.run(self.api._async_post("https://x/set", {}))
        self.assertEqual(FakeSession.calls, 1)

    def test_menu_items_do_not_fall_back_when_blocked(self):
        with self.assertRaises(RateLimitedException):
            asyncio.run(self.api.async_get_menu_items("GW"))
        self.assertEqual(FakeSession.calls, 1)


class FailedPollKeepsDataTests(unittest.TestCase):
    """Regression: a failed cloud poll must not replace device data (v0.1.16 bug)."""

    def test_failed_properties_poll(self):
        class Api:
            async def async_get_properties(self, *a):
                raise ConnectionException(500)

            async def async_get_menu_items(self, gw):
                return []

        device = AristonGalevoDevice(Api(), {"gw": "GW"})
        device.features = {"zones": []}
        device.data = {"items": [{"id": "DhwTemp", "zone": 0, "value": 45, "min": 35, "max": 65}]}
        with self.assertRaises(ConnectionException):
            asyncio.run(device.async_update_state())
        self.assertIsInstance(device.data, dict)
        self.assertEqual(device.water_heater_target_temperature, 45)
        self.assertEqual(device.water_heater_maximum_temperature, 65)


class EnsureMenuItemsTests(unittest.TestCase):
    """Startup retries the extended menu until it succeeds."""

    def test_retries_until_ok(self):
        class Api:
            last_menu_extended_ok = False
            calls = 0

            async def async_get_menu_items(self, gw):
                Api.calls += 1
                if Api.calls < 2:
                    return [{"id": 119, "value": 90}]
                self.last_menu_extended_ok = True
                return [{"id": 340, "value": 3.0}]

        device = AristonGalevoDevice(Api(), {"gw": "GW"})
        asyncio.run(device.async_ensure_menu_items(attempts=3, delay=0))
        self.assertEqual(Api.calls, 2)
        self.assertTrue(device.has_menu_item(340))

    def test_no_retry_when_ok(self):
        class Api:
            last_menu_extended_ok = True

            async def async_get_menu_items(self, gw):
                raise AssertionError("should not be called")

        asyncio.run(AristonGalevoDevice(Api(), {"gw": "GW"}).async_ensure_menu_items(delay=0))


class MenuPollingFallbackTests(unittest.TestCase):
    """A rejected extended menu request falls back to the basic items."""

    def _api(self):
        api = AristonAPI.__new__(AristonAPI)
        api._AristonAPI__api_url = "https://example/api/v2/"
        api._AristonAPI__menu_fallback_logged = False
        return api

    def test_extended_ok(self):
        api = self._api()

        async def no_retry(path):
            return [{"id": 340, "value": 3}]

        api._async_get_no_retry = no_retry
        self.assertEqual(asyncio.run(api.async_get_menu_items("GW"))[0]["id"], 340)

    def test_fallback_to_basic(self):
        api = self._api()
        calls = []

        async def no_retry(path):
            raise ConnectionException(500)

        async def retrying(path, params=None):
            calls.append(path)
            return [{"id": 119, "value": 90}]

        api._async_get_no_retry = no_retry
        api._async_get = retrying
        items = asyncio.run(api.async_get_menu_items("GW"))
        self.assertEqual(items, [{"id": 119, "value": 90}])
        self.assertTrue(calls[0].endswith("menuItems=119,124"))


class FakeMenuApi:
    """Cloud that rejects a whole request when it contains an unknown id."""

    def __init__(self, known, max_ids=None):
        self.known = known
        self.max_ids = max_ids
        self.calls = 0

    async def async_get_menu_items_by_ids(self, gw_id, ids):
        self.calls += 1
        if self.max_ids is not None and len(ids) > self.max_ids:
            raise RuntimeError(500)
        if any(i not in self.known for i in ids):
            raise RuntimeError(500)
        return [{"id": i, "value": self.known[i]} for i in ids]


class MenuScanBisectTests(unittest.TestCase):
    """Bisecting rejected batches isolates the ids the cloud accepts."""

    def _scan(self, api, last=100, **kwargs):
        return asyncio.run(
            scan_menu_items(api, "GW", 1, last, pause_seconds=0, **kwargs)
        )

    def test_finds_known_ids_among_rejected(self):
        api = FakeMenuApi({119: 80, 124: 34.5, 230: 3})
        result = self._scan(api, last=250, max_requests=1000)
        self.assertEqual([i["id"] for i in result["items"]], [119, 124, 230])
        self.assertTrue(result["complete"])
        self.assertIn(1, result["rejected_ids"])

    def test_request_limit_marks_incomplete(self):
        api = FakeMenuApi({124: 34.5})
        result = self._scan(api, last=100, max_requests=5)
        self.assertFalse(result["complete"])
        self.assertLessEqual(api.calls, 5)
        self.assertTrue(result["not_scanned_ids"])

    def test_all_valid_needs_one_request_per_batch(self):
        api = FakeMenuApi({i: i for i in range(1, 51)})
        result = self._scan(api, last=50)
        self.assertEqual(result["items_found"], 50)
        self.assertEqual(api.calls, 2)

    def test_batch_size_limit_is_handled(self):
        api = FakeMenuApi({i: i for i in range(1, 26)}, max_ids=10)
        result = self._scan(api, last=25, max_requests=100)
        self.assertEqual(result["items_found"], 25)


if __name__ == "__main__":
    unittest.main()

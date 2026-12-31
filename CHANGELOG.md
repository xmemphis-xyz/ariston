# Changelog

## 0.1.23

- New diagnostic sensor "last sync" (timestamp): when the integration last
  received fresh data from the Ariston cloud. Failed polls do not move it, so it
  shows how old the values are while the cloud is unreachable. It stays available
  during outages. Attributes: last attempt, consecutive failures, failed updates,
  scan interval.
- Metered devices also get "energy last sync" for the energy data.

## 0.1.22

- New configuration select "heating flow offset list": choose the heating curve
  offset (parallel shift) from a list of the values the heat pump allows
  (min to max by its step, e.g. -7 … +7), instead of a slider.
- The "heating flow offset" number entity is shown as an input box instead of a
  slider.

## 0.1.21

- New configuration switch "automatic thermoregulation" (the Ariston AUTO
  function, `AutomaticThermoregulation`). When on, the heat pump calculates the
  heating flow temperature from the heating curve; when off, it heats to a fixed
  flow temperature. Changes are recorded in the entity history.

## 0.1.20

- Log a single failed Ariston cloud request that succeeds on retry at debug level
  instead of a warning; an error is still logged when all retries fail.
- Thermostat and water heater use the `native_temperature_unit`,
  `native_current_temperature` and `native_target_temperature` properties
  (the old names stop working in Home Assistant 2027.11). Older Home Assistant
  versions keep working through compatibility aliases.

## 0.1.19

- Handle Ariston cloud blocking ("429 Requests are blocked"): instead of retrying,
  the integration pauses all requests for 5 minutes (doubling up to 60 minutes
  on repeated blocks). Retries only extended the block. Controls used during the
  pause fail immediately with a clear message.
- Poll every 180 s by default again (was 60 s in 0.1.15); the minimum interval in
  the options is now 60 s. The higher request rate contributed to the blocking.

## 0.1.18

- Fix a regression from 0.1.16: after a failed Ariston cloud poll the device data
  was replaced by the error, so setting the DHW temperature, DHW boost and other
  controls failed with `'ConnectionException' object has no attribute 'get'`
  until the next successful poll. The last good data is now kept.

## 0.1.17

- Fix heat-pump sensors disappearing ("no longer being provided") after a restart
  when the first technical-menu request to the Ariston cloud failed. Heat pump
  mode, defrost, heat pump outside air / water flow temperature, CH flow
  temperature and CH backup resistance are now always created on heat-pump
  systems and become available as soon as the cloud returns their values.
- At startup the extended menu request is retried up to 3 times before entities
  are set up. Existing entity IDs and history are kept.

## 0.1.16

- Fix operating sensors flickering to unavailable. The Ariston cloud often
  fails single polls or omits menu items; now:
  - a failed or partial menu poll no longer fails the whole update, and each
    menu value keeps its last reading for up to 15 minutes;
  - the extended menu request is retried once before falling back;
  - up to 3 failed polls in a row are ridden out with the previous values
    before entities become unavailable.
- Diagnostics include poll statistics (menu polls ok/failed, failed updates).

## 0.1.15

- Add a **defrost** binary sensor, on while the heat pump mode reports Defrost.
- Poll the heat pump every 60 s by default (was 180 s), so short defrost cycles
  are less likely to be missed. The interval can be changed in the integration
  options; the minimum is now 30 s to avoid Ariston cloud rate limiting.

## 0.1.14

- Add heat-pump operating sensors read from the technical menu (found with the
  menu scan on a Nimbus Compact S NET R32): heat pump mode (Heating, Standby,
  Defrost, Freeze protection, …), heat pump outside air temperature, heat pump
  water flow temperature, CH flow temperature, zone humidity, CH backup
  resistance and HV input 1.
- Poll the extended menu items without retries and fall back to the basic items
  (signal strength) if the cloud rejects them, so other models keep working.
- Do not create the CH return temperature sensor when the device does not report
  it, nor humidity sensors for zones without a humidity sensor.
- Climate entities show an unknown current temperature instead of 0 °C for zones
  without a room sensor.
- Diagnostics now also redact the plant address and coordinates.

## 0.1.13

- Fix Download diagnostics hanging: the technical-menu scan no longer runs during
  the download. The Ariston cloud rejects requests containing unknown ids with
  HTTP 500, and retrying every batch with backoff took several minutes.
- New `ariston_nimbus.scan_menu_items` service runs the scan in the background
  (fail-fast requests, falls back to single ids for rejected batches, capped
  requests and run time). The result appears as a notification, is saved to
  `ariston_nimbus_menu_scan.json` in the config folder and is included in
  Download diagnostics.
- Operating entities added in 0.1.12 are no longer created when the cloud does
  not report their value for the device.
- Log an unknown weather code only once instead of on every update.
- Fix the device picker of the `create_vacation` and `set_item_by_id` services
  (it pointed at the original `ariston` integration).

## 0.1.12

- Add Home Assistant diagnostics (device page → Download diagnostics). Besides the
  data already polled, it scans technical-menu items 1–500 so further heat-pump
  operating parameters can be identified and added as sensors.
- Add GALEVO operating entities: heat generator on, per-zone heat request,
  anti-legionella enabled / temperature / frequency, and the CH flow–return
  temperature difference.
- New entities stay unavailable when the Ariston cloud does not report the
  underlying value; existing entity IDs are unchanged.

## 0.1.11

- Fix the daily heating and hot-water energy totals: the 24 readings in Ariston's
  `p=1` report are rolling two-hour periods, not 24 readings for the current day.
- Sum only completed two-hour periods since local midnight (Home Assistant time
  zone), excluding energy from previous days and the unfinished period.
- Preserve the existing energy sensor entity IDs and all other Ariston entities.

## 0.1.10

- Add separate heating and hot-water daily energy totals from the API's hourly consumption sequences.
- Expose the new daily sensors as kWh `total_increasing` energy entities for Home Assistant statistics.
- Preserve the existing period-reading energy sensors without changing their values or entity IDs.

## 0.1.9

- Prevent HTTP 500 responses from the optional `busErrors` endpoint from blocking all Ariston Nimbus entities during setup.
- Treat a failed initial energy-data refresh as non-fatal, allowing temperature, DHW and controls to load.
- Preserve periodic coordinators so optional diagnostic and energy data can recover after the cloud service is available again.

## 0.1.0

Initial Ariston Nimbus release.

- Separate `ariston_nimbus` Home Assistant integration domain.
- Can coexist with the original `ariston` integration.
- Nimbus / GALEVO DHW Boost support.
- Python API dependency pinned to the tested companion commit.

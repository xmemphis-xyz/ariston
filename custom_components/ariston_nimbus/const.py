"""Constants for the Ariston integration."""

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any, Final

from .ariston_nimbus_api.const import (
    ARISTON_BUS_ERRORS,
    ConsumptionType,
    CustomDeviceFeatures,
    DeviceAttribute,
    DeviceFeatures,
    DeviceProperties,
    EvoDeviceProperties,
    EvoLydosDeviceProperties,
    EvoOneDeviceProperties,
    MedDeviceSettings,
    MenuItemNames,
    NuosSplitProperties,
    SeDeviceSettings,
    SlpDeviceSettings,
    SystemType,
    ThermostatProperties,
    VelisDeviceProperties,
    WheType,
)
from homeassistant.components.binary_sensor import BinarySensorEntityDescription
from homeassistant.components.climate import ClimateEntityDescription
from homeassistant.components.number import NumberEntityDescription, NumberMode
from homeassistant.components.select import SelectEntityDescription
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.components.switch import SwitchEntityDescription
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfTemperature, UnitOfTime
from homeassistant.helpers.entity import EntityCategory, EntityDescription
from homeassistant.util import dt as dt_util

try:
    from homeassistant.components.water_heater import WaterHeaterEntityDescription
except ImportError:
    # compatibility code for HA < 2025.1
    from homeassistant.components.water_heater import WaterHeaterEntityEntityDescription

    WaterHeaterEntityDescription = WaterHeaterEntityEntityDescription

import datetime as dt

DOMAIN: Final[str] = "ariston_nimbus"
NAME: Final[str] = "Ariston Nimbus"
COORDINATOR: Final[str] = "coordinator"
ENERGY_COORDINATOR: Final[str] = "energy_coordinator"
ENERGY_SCAN_INTERVAL: Final[str] = "energy_scan_interval"
BUS_ERRORS_COORDINATOR: Final[str] = "bus_errors_coordinator"
BUS_ERRORS_SCAN_INTERVAL: Final[str] = "bus_errors_scan_interval"
API_URL_SETTING: Final[str] = "api_url_setting"
API_USER_AGENT: Final[str] = "api_user_agent"
MENU_SCAN_RESULT: Final[str] = "menu_scan_result"
MENU_SCAN_FILE: Final[str] = "ariston_nimbus_menu_scan.json"

DEFAULT_SCAN_INTERVAL_SECONDS: Final[int] = 180
# Lower values risk HTTP 429 rate limiting by the Ariston cloud.
MIN_SCAN_INTERVAL_SECONDS: Final[int] = 60
DEFAULT_ENERGY_SCAN_INTERVAL_MINUTES: Final[int] = 60
DEFAULT_BUS_ERRORS_SCAN_INTERVAL_SECONDS: Final[int] = 600

ATTR_TARGET_TEMP_STEP: Final[str] = "target_temp_step"
ATTR_HEAT_REQUEST: Final[str] = "heat_request"
ATTR_ECONOMY_TEMP: Final[str] = "economy_temp"
ATTR_HOLIDAY: Final[str] = "holiday"
ATTR_ZONE: Final[str] = "zone_number"
ATTR_ERRORS: Final[str] = "errors"

EXTRA_STATE_ATTRIBUTE: Final[str] = "Attribute"
EXTRA_STATE_DEVICE_METHOD: Final[str] = "DeviceMethod"


@dataclass(kw_only=True, frozen=True)
class AristonBaseEntityDescription(EntityDescription):
    """An abstract class that describes Ariston entites."""

    device_features: list[str] | None = None
    coordinator: str = COORDINATOR
    extra_states: list[dict[str, Any]] | None = None
    system_types: list[SystemType] | None = None
    whe_types: list[WheType] | None = None
    zone: bool = False
    get_is_available: Callable[[Any], bool] | None = None
    # Do not create the entity when get_is_available is False at setup,
    # i.e. the cloud does not report this value for the device at all.
    skip_if_unavailable: bool = False
    # Stay available while the cloud is unreachable (e.g. the last sync time).
    available_without_data: bool = False


@dataclass(kw_only=True, frozen=True)
class AristonClimateEntityDescription(
    ClimateEntityDescription, AristonBaseEntityDescription
):
    """A class that describes climate entities."""


@dataclass(kw_only=True, frozen=True)
class AristonWaterHeaterEntityDescription(
    WaterHeaterEntityDescription, AristonBaseEntityDescription
):
    """A class that describes climate entities."""


@dataclass(kw_only=True, frozen=True)
class AristonBinarySensorEntityDescription(
    BinarySensorEntityDescription, AristonBaseEntityDescription
):
    """A class that describes binary sensor entities."""

    get_is_on: Callable[[Any], bool]


@dataclass(kw_only=True, frozen=True)
class AristonSwitchEntityDescription(
    SwitchEntityDescription, AristonBaseEntityDescription
):
    """A class that describes switch entities."""

    set_value: Callable[[Any, bool], Coroutine]
    get_is_on: Callable[[Any], bool]


@dataclass(kw_only=True, frozen=True)
class AristonNumberEntityDescription(
    NumberEntityDescription, AristonBaseEntityDescription
):
    """A class that describes switch entities."""

    set_native_value: Callable[[Any, float], Coroutine]
    get_native_value: Callable[[Any], Coroutine]
    get_native_min_value: Callable[[Any], float] | None = None
    get_native_max_value: Callable[[Any], float | None] | None = None
    get_native_step: Callable[[Any], Coroutine] | None = None
    max_zones: int | None = None


@dataclass(kw_only=True, frozen=True)
class AristonSensorEntityDescription(
    SensorEntityDescription, AristonBaseEntityDescription
):
    """A class that describes sensor entities."""

    get_native_unit_of_measurement: Callable[[Any], str] | None = None
    get_last_reset: Callable[[Any], dt.datetime] | None = None
    get_native_value: Callable[[Any], Any]


@dataclass(kw_only=True, frozen=True)
class AristonSelectEntityDescription(
    SelectEntityDescription, AristonBaseEntityDescription
):
    """A class that describes select entities."""

    get_current_option: Callable[[Any], str]
    get_options: Callable[[Any], list[str]]
    select_option: Callable[[Any, str], Coroutine]


ARISTON_CLIMATE_TYPES: list[AristonClimateEntityDescription] = [
    AristonClimateEntityDescription(
        key="AristonClimate",
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_HEAT_REQUEST,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.device.get_zone_heat_request_value(
                    entity.zone
                ),
            },
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_ECONOMY_TEMP,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.device.get_zone_economy_temp_value(
                    entity.zone
                ),
            },
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_ZONE,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.zone,
            },
        ],
        system_types=[SystemType.GALEVO],
    ),
    AristonClimateEntityDescription(
        key="AristonClimate",
        system_types=[SystemType.BSB],
    ),
]

ARISTON_WATER_HEATER_TYPES: list[AristonWaterHeaterEntityDescription] = [
    AristonWaterHeaterEntityDescription(
        key="AristonWaterHeater",
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_TARGET_TEMP_STEP,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.device.water_heater_temperature_step,
            }
        ],
        device_features=[CustomDeviceFeatures.HAS_DHW],
        system_types=[SystemType.GALEVO, SystemType.BSB],
    ),
    AristonWaterHeaterEntityDescription(
        key="AristonWaterHeater",
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_TARGET_TEMP_STEP,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.device.water_heater_temperature_step,
            }
        ],
        device_features=[CustomDeviceFeatures.HAS_DHW],
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Andris2,
            WheType.Evo2,
            WheType.Lux,
            WheType.Lux2,
            WheType.Lydos,
            WheType.LydosHybrid,
            WheType.NuosSplit,
        ],
    ),
]

ARISTON_SENSOR_TYPES: list[AristonSensorEntityDescription] = [
    AristonSensorEntityDescription(
        key="LastSync",
        name=f"{NAME} last sync",
        icon="mdi:cloud-sync-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        available_without_data=True,
        get_native_value=lambda entity: entity.coordinator.last_success_time,
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: "last_attempt",
                EXTRA_STATE_DEVICE_METHOD: lambda entity: (
                    entity.coordinator.last_attempt_time.isoformat()
                    if entity.coordinator.last_attempt_time
                    else None
                ),
            },
            {
                EXTRA_STATE_ATTRIBUTE: "consecutive_failures",
                EXTRA_STATE_DEVICE_METHOD: lambda entity: (
                    entity.coordinator.consecutive_failures
                ),
            },
            {
                EXTRA_STATE_ATTRIBUTE: "failed_updates",
                EXTRA_STATE_DEVICE_METHOD: lambda entity: (
                    entity.coordinator.failed_updates
                ),
            },
            {
                EXTRA_STATE_ATTRIBUTE: "scan_interval_seconds",
                EXTRA_STATE_DEVICE_METHOD: lambda entity: (
                    int(entity.coordinator.update_interval.total_seconds())
                    if entity.coordinator.update_interval
                    else None
                ),
            },
        ],
    ),
    AristonSensorEntityDescription(
        key="EnergyLastSync",
        name=f"{NAME} energy last sync",
        icon="mdi:cloud-sync-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        coordinator=ENERGY_COORDINATOR,
        available_without_data=True,
        get_native_value=lambda entity: entity.coordinator.last_success_time,
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: "consecutive_failures",
                EXTRA_STATE_DEVICE_METHOD: lambda entity: (
                    entity.coordinator.consecutive_failures
                ),
            },
        ],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.WEATHER,
        name=f"{NAME} weather",
        entity_category=EntityCategory.DIAGNOSTIC,
        device_class=SensorDeviceClass.ENUM,
        options=[
            "unavailable",
            "clear",
            "variable",
            "cloudy",
            "rainy",
            "rainstorm",
            "snow",
            "fog",
            "windy",
            "clear_by_night",
            "variable_by_night",
            "cloudy_by_night",
            "rainy_by_night",
            "rainstorm_by_night",
            "snow_by_night",
            "fog_by_night",
            "windy_by_night",
        ],
        icon="mdi:weather-partly-cloudy",
        get_native_value=lambda entity: (
            entity.device.weather_value.lower()
            if entity.device.weather_value is not None
            else None
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.HEATING_CIRCUIT_PRESSURE,
        name=f"{NAME} heating circuit pressure",
        device_class=SensorDeviceClass.PRESSURE,
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.heating_circuit_pressure_value,
        get_native_unit_of_measurement=lambda entity: entity.device.heating_circuit_pressure_unit,
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.CH_FLOW_SETPOINT_TEMP,
        name=f"{NAME} CH flow setpoint temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.ch_flow_setpoint_temp_value,
        get_native_unit_of_measurement=lambda entity: entity.device.ch_flow_setpoint_temp_unit,
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.CH_FLOW_TEMP,
        name=f"{NAME} CH flow temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.ch_flow_temp_value,
        get_native_unit_of_measurement=lambda entity: entity.device.ch_flow_temp_unit,
        device_features=[DeviceProperties.CH_FLOW_TEMP],
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.DHW_STORAGE_TEMPERATURE,
        name=f"{NAME} DHW current temperature",
        icon="mdi:thermometer-water",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.water_heater_current_temperature,
        get_native_unit_of_measurement=lambda entity: entity.device.water_heater_temperature_unit,
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.DHW_TEMP,
        name=f"{NAME} DHW set temperature",
        icon="mdi:thermometer",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.water_heater_target_temperature,
        get_native_unit_of_measurement=lambda entity: entity.device.water_heater_temperature_unit,
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=str(MenuItemNames.SIGNAL_STRENGTH),
        name=f"{NAME} signal strength",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        get_native_value=lambda entity: entity.device.signal_strength_value,
        get_native_unit_of_measurement=lambda entity: entity.device.signal_strength_unit,
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=str(MenuItemNames.CH_RETURN_TEMP),
        skip_if_unavailable=True,
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.CH_RETURN_TEMP
        ),
        name=f"{NAME} CH return temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.ch_return_temp_value,
        get_native_unit_of_measurement=lambda entity: entity.device.ch_return_temp_unit,
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=str(MenuItemNames.HEAT_PUMP_MODE),
        name=f"{NAME} heat pump mode",
        icon="mdi:heat-pump",
        device_features=[DeviceFeatures.HP_SYS],
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.HEAT_PUMP_MODE
        ),
        get_native_value=lambda entity: entity.device.get_menu_item_text(
            MenuItemNames.HEAT_PUMP_MODE
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=str(MenuItemNames.HP_OUTSIDE_AIR_TEMP),
        name=f"{NAME} heat pump outside air temp",
        icon="mdi:thermometer",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_features=[DeviceFeatures.HP_SYS],
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.HP_OUTSIDE_AIR_TEMP
        ),
        get_native_value=lambda entity: entity.device.get_menu_item_value(
            MenuItemNames.HP_OUTSIDE_AIR_TEMP
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=str(MenuItemNames.HP_WATER_FLOW_TEMP),
        name=f"{NAME} heat pump water flow temp",
        icon="mdi:thermometer-water",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_features=[DeviceFeatures.HP_SYS],
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.HP_WATER_FLOW_TEMP
        ),
        get_native_value=lambda entity: entity.device.get_menu_item_value(
            MenuItemNames.HP_WATER_FLOW_TEMP
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=str(MenuItemNames.CH_FLOW_TEMP_MENU),
        name=f"{NAME} CH flow temperature",
        icon="mdi:thermometer-chevron-up",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_features=[DeviceFeatures.HP_SYS],
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.CH_FLOW_TEMP_MENU
        ),
        get_native_value=lambda entity: entity.device.get_menu_item_value(
            MenuItemNames.CH_FLOW_TEMP_MENU
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key="ZoneHumidity",
        name=f"{NAME} zone humidity",
        icon="mdi:water-percent",
        zone=True,
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        skip_if_unavailable=True,
        # Zones without a humidity sensor report 0 %.
        get_is_available=lambda entity: bool(
            entity.device.get_menu_item_value(
                MenuItemNames.ZONE_1_HUMIDITY + entity.zone - 1
            )
        ),
        get_native_value=lambda entity: entity.device.get_menu_item_value(
            MenuItemNames.ZONE_1_HUMIDITY + entity.zone - 1
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key="ChFlowReturnDelta",
        skip_if_unavailable=True,
        name=f"{NAME} CH flow-return delta",
        icon="mdi:thermometer-lines",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        get_native_value=lambda entity: entity.device.ch_flow_return_delta_value,
        get_native_unit_of_measurement=lambda entity: entity.device.ch_flow_temp_unit,
        get_is_available=lambda entity: (
            entity.device.ch_flow_return_delta_value is not None
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.ANTILEGIONELLA_TEMP,
        skip_if_unavailable=True,
        name=f"{NAME} anti-legionella temperature",
        icon="mdi:bacteria-outline",
        device_class=SensorDeviceClass.TEMPERATURE,
        entity_category=EntityCategory.DIAGNOSTIC,
        get_native_value=lambda entity: entity.device.antilegionella_temp_value,
        get_native_unit_of_measurement=lambda entity: (
            entity.device.antilegionella_temp_unit
        ),
        get_is_available=lambda entity: (
            entity.device.antilegionella_temp_value is not None
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.ANTILEGIONELLA_FREQ,
        skip_if_unavailable=True,
        name=f"{NAME} anti-legionella frequency",
        icon="mdi:calendar-refresh",
        entity_category=EntityCategory.DIAGNOSTIC,
        get_native_value=lambda entity: entity.device.antilegionella_freq_value,
        get_is_available=lambda entity: (
            entity.device.antilegionella_freq_value is not None
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSensorEntityDescription(
        key=DeviceProperties.OUTSIDE_TEMP,
        name=f"{NAME} Outside temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        device_features=[CustomDeviceFeatures.HAS_OUTSIDE_TEMP],
        get_native_value=lambda entity: entity.device.outside_temp_value,
        get_native_unit_of_measurement=lambda entity: entity.device.outside_temp_unit,
        system_types=[SystemType.GALEVO, SystemType.BSB],
    ),
    AristonSensorEntityDescription(
        key=EvoLydosDeviceProperties.AV_SHW,
        name=f"{NAME} average showers",
        icon="mdi:shower-head",
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.av_shw_value,
        native_unit_of_measurement="",
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Lux,
            WheType.Evo,
            WheType.Evo2,
            WheType.Lydos,
            WheType.LydosHybrid,
            WheType.Andris2,
            WheType.Lux2,
        ],
    ),
    AristonSensorEntityDescription(
        key="Central heating energy today",
        name=f"{NAME} heating energy today",
        icon="mdi:radiator",
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.CENTRAL_HEATING_TOTAL_ENERGY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.central_heating_energy_today(
            dt_util.now().hour
        ),
    ),
    AristonSensorEntityDescription(
        key="Domestic hot water energy today",
        name=f"{NAME} hot water energy today",
        icon="mdi:water-boiler",
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.DOMESTIC_HOT_WATER_TOTAL_ENERGY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.domestic_hot_water_energy_today(
            dt_util.now().hour
        ),
    ),
    AristonSensorEntityDescription(
        key="Central heating total energy consumption",
        name=f"{NAME} central heating total energy consumption",
        icon="mdi:cash",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.CENTRAL_HEATING_TOTAL_ENERGY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.central_heating_total_energy_consumption,
        get_last_reset=lambda entity: entity.device.consumption_sequence_last_changed_utc,
    ),
    AristonSensorEntityDescription(
        key="Domestic hot water total energy consumption",
        name=f"{NAME} domestic hot water total energy consumption",
        icon="mdi:cash",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.DOMESTIC_HOT_WATER_TOTAL_ENERGY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.domestic_hot_water_total_energy_consumption,
        get_last_reset=lambda entity: entity.device.consumption_sequence_last_changed_utc,
    ),
    AristonSensorEntityDescription(
        key="Domestic hot water heating pump electricity consumption",
        name=f"{NAME} domestic hot water heating pump electricity consumption",
        icon="mdi:cash",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.DOMESTIC_HOT_WATER_HEATING_PUMP_ELECTRICITY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.domestic_hot_water_heating_pump_electricity_consumption,
        get_last_reset=lambda entity: entity.device.consumption_sequence_last_changed_utc,
    ),
    AristonSensorEntityDescription(
        key="Domestic hot water resistor electricity consumption",
        name=f"{NAME} domestic hot water resistor electricity consumption",
        icon="mdi:cash",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.DOMESTIC_HOT_WATER_RESISTOR_ELECTRICITY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.domestic_hot_water_resistor_electricity_consumption,
        get_last_reset=lambda entity: entity.device.consumption_sequence_last_changed_utc,
    ),
    AristonSensorEntityDescription(
        key="Central heating electricity consumption",
        name=f"{NAME} central heating electricity consumption",
        icon="mdi:cash",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.CENTRAL_HEATING_ELECTRICITY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.central_heating_electricity_consumption,
        get_last_reset=lambda entity: entity.device.consumption_sequence_last_changed_utc,
    ),
    AristonSensorEntityDescription(
        key="Domestic hot water electricity consumption",
        name=f"{NAME} domestic hot water electricity consumption",
        icon="mdi:cash",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_features=[
            DeviceFeatures.HAS_METERING,
            ConsumptionType.DOMESTIC_HOT_WATER_ELECTRICITY.name,
        ],
        coordinator=ENERGY_COORDINATOR,
        get_native_value=lambda entity: entity.device.domestic_hot_water_electricity_consumption,
        get_last_reset=lambda entity: entity.device.consumption_sequence_last_changed_utc,
    ),
    AristonSensorEntityDescription(
        key=ARISTON_BUS_ERRORS,
        name=f"{NAME} errors count",
        icon="mdi:alert-outline",
        coordinator=BUS_ERRORS_COORDINATOR,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        get_native_value=lambda entity: len(entity.device.bus_errors),
        native_unit_of_measurement="",
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_ERRORS,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.device.bus_errors,
            },
        ],
    ),
    AristonSensorEntityDescription(
        key=EvoOneDeviceProperties.TEMP,
        name=f"{NAME} current temperature",
        icon="mdi:thermometer-auto",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        get_native_value=lambda entity: entity.device.water_heater_current_temperature,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Evo,
        ],
    ),
]

ARISTON_BINARY_SENSOR_TYPES: list[AristonBinarySensorEntityDescription] = [
    AristonBinarySensorEntityDescription(
        key=DeviceProperties.IS_HEATING_PUMP_ON,
        name=f"{NAME} is heating pump on",
        icon="mdi:heat-pump-outline",
        get_is_on=lambda entity: entity.device.is_heating_pump_on_value,
        device_features=[DeviceFeatures.HP_SYS],
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=DeviceProperties.IS_HEATING_PUMP_ON,
        name=f"{NAME} is heating pump on",
        icon="mdi:heat-pump-outline",
        get_is_on=lambda entity: entity.device.is_heating_pump_on_value,
        get_is_available=lambda entity: entity.device.has_heat_pump,
        system_types=[SystemType.BSB],
    ),
    AristonBinarySensorEntityDescription(
        key=DeviceProperties.IS_RESISTOR_ON,
        name=f"{NAME} is resistor on",
        icon="mdi:radiator",
        get_is_on=lambda entity: entity.device.is_resistor_on_value,
        device_features=[DeviceFeatures.HP_SYS],
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=DeviceProperties.IS_FLAME_ON,
        skip_if_unavailable=True,
        name=f"{NAME} heat generator on",
        icon="mdi:heat-wave",
        get_is_on=lambda entity: bool(entity.device.is_flame_on_value),
        get_is_available=lambda entity: entity.device.has_flame_on_value,
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=ThermostatProperties.ZONE_HEAT_REQUEST,
        skip_if_unavailable=True,
        name=f"{NAME} zone heat request",
        icon="mdi:home-thermometer",
        zone=True,
        get_is_on=lambda entity: bool(
            entity.device.get_zone_heat_request_value(entity.zone)
        ),
        get_is_available=lambda entity: entity.device.has_zone_heat_request(
            entity.zone
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=DeviceProperties.ANTILEGIONELLA_ON_OFF,
        skip_if_unavailable=True,
        name=f"{NAME} anti-legionella enabled",
        icon="mdi:bacteria-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        get_is_on=lambda entity: bool(entity.device.antilegionella_on_off_value),
        get_is_available=lambda entity: (
            entity.device.antilegionella_on_off_value is not None
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key="Defrost",
        name=f"{NAME} defrost",
        icon="mdi:snowflake-melt",
        device_features=[DeviceFeatures.HP_SYS],
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.HEAT_PUMP_MODE
        ),
        get_is_on=lambda entity: entity.device.is_defrost_active,
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=str(MenuItemNames.CH_BACKUP_RESISTANCE_1),
        name=f"{NAME} CH backup resistance",
        icon="mdi:radiator",
        device_features=[DeviceFeatures.HP_SYS],
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.CH_BACKUP_RESISTANCE_1
        ),
        get_is_on=lambda entity: bool(
            entity.device.get_menu_item_value(MenuItemNames.CH_BACKUP_RESISTANCE_1)
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=str(MenuItemNames.HV_INPUT_1_STATE),
        name=f"{NAME} HV input 1",
        icon="mdi:electric-switch",
        entity_category=EntityCategory.DIAGNOSTIC,
        skip_if_unavailable=True,
        get_is_available=lambda entity: entity.device.has_menu_item(
            MenuItemNames.HV_INPUT_1_STATE
        ),
        get_is_on=lambda entity: bool(
            entity.device.get_menu_item_value(MenuItemNames.HV_INPUT_1_STATE)
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=DeviceProperties.HOLIDAY,
        name=f"{NAME} holiday mode",
        icon="mdi:island",
        extra_states=[
            {
                EXTRA_STATE_ATTRIBUTE: ATTR_HOLIDAY,
                EXTRA_STATE_DEVICE_METHOD: lambda entity: entity.device.holiday_expires_on,
            }
        ],
        get_is_on=lambda entity: entity.device.holiday_mode_value,
        system_types=[SystemType.GALEVO],
    ),
    AristonBinarySensorEntityDescription(
        key=EvoLydosDeviceProperties.HEAT_REQ,
        name=f"{NAME} is heating",
        icon="mdi:fire",
        get_is_on=lambda entity: entity.device.is_heating,
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Lux,
            WheType.Evo,
            WheType.Evo2,
            WheType.Lydos,
            WheType.LydosHybrid,
            WheType.Andris2,
            WheType.Lux2,
        ],
    ),
    AristonBinarySensorEntityDescription(
        key=EvoLydosDeviceProperties.ANTI_LEG,
        name=f"{NAME} anti-legionella cycle",
        icon="mdi:bacteria",
        get_is_on=lambda entity: entity.device.is_antileg,
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Evo2,
            WheType.Lydos,
            WheType.LydosHybrid,
            WheType.Andris2,
        ],
    ),
]

ARISTON_SWITCH_TYPES: list[AristonSwitchEntityDescription] = [
    AristonSwitchEntityDescription(
        key=DeviceProperties.IS_DHW_BOOST,
        name=f"{NAME} DHW boost",
        icon="mdi:water-boiler",
        set_value=lambda entity, value: entity.device.async_set_dhw_boost(value),
        get_is_on=lambda entity: entity.device.is_dhw_boost_on_value,
        system_types=[SystemType.GALEVO],
    ),
    AristonSwitchEntityDescription(
        key=DeviceProperties.AUTOMATIC_THERMOREGULATION,
        name=f"{NAME} automatic thermoregulation",
        icon="mdi:thermostat-auto",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity,
        value: entity.device.async_set_automatic_thermoregulation(value),
        get_is_on=lambda entity: (
            None
            if entity.device.automatic_thermoregulation is None
            else bool(entity.device.automatic_thermoregulation)
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSwitchEntityDescription(
        key=DeviceProperties.IS_QUIET,
        name=f"{NAME} is quiet",
        icon="mdi:volume-off",
        entity_category=EntityCategory.CONFIG,
        device_features=[DeviceProperties.IS_QUIET],
        set_value=lambda entity, value: entity.device.async_set_is_quiet(value),
        get_is_on=lambda entity: entity.device.is_quiet_value,
        system_types=[SystemType.GALEVO],
    ),
    AristonSwitchEntityDescription(
        key=EvoDeviceProperties.ECO,
        name=f"{NAME} eco mode",
        icon="mdi:leaf",
        set_value=lambda entity, value: entity.device.async_set_eco_mode(value),
        get_is_on=lambda entity: entity.device.water_heater_eco_value,
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Lux,
            WheType.Evo,
            WheType.Evo2,
            WheType.Lydos,
            WheType.Andris2,
            WheType.Lux2,
        ],
    ),
    AristonSwitchEntityDescription(
        key=EvoDeviceProperties.PWR_OPT,
        name=f"{NAME} power option",
        icon="mdi:leaf",
        set_value=lambda entity,
        value: entity.device.async_set_water_heater_power_option(value),
        get_is_on=lambda entity: entity.device.water_heater_power_option_value,
        system_types=[SystemType.VELIS],
        whe_types=[WheType.Lux2],
    ),
    AristonSwitchEntityDescription(
        key=VelisDeviceProperties.ON,
        name=f"{NAME} power",
        icon="mdi:power",
        set_value=lambda entity, value: entity.device.async_set_power(value),
        get_is_on=lambda entity: entity.device.water_heater_power_value,
        system_types=[SystemType.VELIS],
    ),
    AristonSwitchEntityDescription(
        key=MedDeviceSettings.MED_ANTILEGIONELLA_ON_OFF,
        name=f"{NAME} anti legionella",
        icon="mdi:bacteria-outline",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity, value: entity.device.async_set_antilegionella(value),
        get_is_on=lambda entity: entity.device.water_anti_leg_value,
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Andris2,
            WheType.Evo2,
            WheType.Lux,
            WheType.Lux2,
            WheType.Lydos,
            WheType.LydosHybrid,
            WheType.NuosSplit,
        ],
    ),
    AristonSwitchEntityDescription(
        key=SlpDeviceSettings.SLP_PRE_HEATING_ON_OFF,
        name=f"{NAME} preheating",
        icon="mdi:heat-wave",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity, value: entity.device.async_set_preheating(value),
        get_is_on=lambda entity: entity.device.water_heater_preheating_on_off,
        system_types=[SystemType.VELIS],
        whe_types=[WheType.NuosSplit],
    ),
    AristonSwitchEntityDescription(
        key=NuosSplitProperties.BOOST_ON,
        name=f"{NAME} boost",
        icon="mdi:car-turbocharger",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity, value: entity.device.async_set_water_heater_boost(
            value
        ),
        get_is_on=lambda entity: entity.device.water_heater_boost,
        system_types=[SystemType.VELIS],
        whe_types=[WheType.NuosSplit],
    ),
    AristonSwitchEntityDescription(
        key=SeDeviceSettings.SE_PERMANENT_BOOST_ON_OFF,
        name=f"{NAME} permanent boost",
        icon="mdi:car-turbocharger",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity, value: entity.device.async_set_permanent_boost_value(
            value
        ),
        get_is_on=lambda entity: entity.device.permanent_boost_value,
        system_types=[SystemType.VELIS],
        whe_types=[WheType.LydosHybrid],
    ),
    AristonSwitchEntityDescription(
        key=SeDeviceSettings.SE_ANTI_COOLING_ON_OFF,
        name=f"{NAME} anti cooling",
        icon="mdi:snowflake-thermometer",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity, value: entity.device.async_set_anti_cooling_value(
            value
        ),
        get_is_on=lambda entity: entity.device.anti_cooling_value,
        system_types=[SystemType.VELIS],
        whe_types=[WheType.LydosHybrid],
    ),
    AristonSwitchEntityDescription(
        key=SeDeviceSettings.SE_NIGHT_MODE_ON_OFF,
        name=f"{NAME} night mode",
        icon="mdi:weather-night",
        entity_category=EntityCategory.CONFIG,
        set_value=lambda entity, value: entity.device.async_set_night_mode_value(value),
        get_is_on=lambda entity: entity.device.night_mode_value,
        system_types=[SystemType.VELIS],
        whe_types=[WheType.LydosHybrid],
    ),
]

ARISTON_NUMBER_TYPES: list[AristonNumberEntityDescription] = [
    AristonNumberEntityDescription(
        key=DeviceProperties.DHW_TIMEPROG_COMFORT_TEMP,
        name=f"{NAME} DHW time prog comfort temp",
        icon="mdi:thermometer-high",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.dhw_time_prog_comfort_temp_min,
        get_native_max_value=lambda entity: entity.device.dhw_time_prog_comfort_temp_max,
        native_step=1,
        get_native_value=lambda entity: entity.device.dhw_time_prog_comfort_temp_value,
        set_native_value=lambda entity,
        value: entity.device.async_set_dhw_time_prog_comfort_temp(value),
        system_types=[SystemType.GALEVO],
    ),
    AristonNumberEntityDescription(
        key=DeviceProperties.DHW_TIMEPROG_ECONOMY_TEMP,
        name=f"{NAME} DHW time prog economy temp",
        icon="mdi:thermometer-low",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.dhw_time_prog_economy_temp_min,
        get_native_max_value=lambda entity: entity.device.dhw_time_prog_economy_temp_max,
        native_step=1,
        get_native_value=lambda entity: entity.device.dhw_time_prog_economy_temp_value,
        set_native_value=lambda entity,
        value: entity.device.async_set_dhw_time_prog_economy_temp(value),
        system_types=[SystemType.GALEVO],
    ),
    AristonNumberEntityDescription(
        key=DeviceProperties.BUFFER_TIME_PROG_COMFORT_HEATING_TEMP,
        name=f"{NAME} buffer time prog comfort heating temp",
        icon="mdi:thermometer-high",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.buffer_time_prog_comfort_heating_temp_min,
        get_native_max_value=lambda entity: entity.device.buffer_time_prog_comfort_heating_temp_max,
        native_step=1,
        get_native_value=lambda entity: entity.device.buffer_time_prog_comfort_heating_temp_value,
        set_native_value=lambda entity,
        value: entity.device.async_set_buffer_time_prog_comfort_heating_temp(value),
        device_features=[DeviceFeatures.BUFFER_TIME_PROG_AVAILABLE],
        system_types=[SystemType.GALEVO],
    ),
    AristonNumberEntityDescription(
        key=DeviceProperties.BUFFER_TIME_PROG_ECONOMY_HEATING_TEMP,
        name=f"{NAME} buffer time prog economy heating temp",
        icon="mdi:thermometer-low",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.buffer_time_prog_economy_heating_temp_min,
        get_native_max_value=lambda entity: entity.device.buffer_time_prog_economy_heating_temp_max,
        native_step=1,
        get_native_value=lambda entity: entity.device.buffer_time_prog_economy_heating_temp_value,
        set_native_value=lambda entity,
        value: entity.device.async_set_buffer_time_prog_economy_heating_temp(value),
        device_features=[DeviceFeatures.BUFFER_TIME_PROG_AVAILABLE],
        system_types=[SystemType.GALEVO],
    ),
    AristonNumberEntityDescription(
        key=MedDeviceSettings.MED_MAX_SETPOINT_TEMPERATURE,
        name=f"{NAME} max setpoint temperature",
        icon="mdi:thermometer-high",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.water_heater_maximum_setpoint_temperature_minimum,
        get_native_max_value=lambda entity: entity.device.water_heater_maximum_setpoint_temperature_maximum,
        native_step=1,
        get_native_value=lambda entity: entity.device.water_heater_maximum_setpoint_temperature,
        set_native_value=lambda entity,
        value: entity.device.async_set_max_setpoint_temp(value),
        system_types=[SystemType.VELIS],
        whe_types=[
            WheType.Andris2,
            WheType.Evo2,
            WheType.Lux,
            WheType.Lux2,
            WheType.Lydos,
            WheType.LydosHybrid,
            WheType.NuosSplit,
        ],
    ),
    AristonNumberEntityDescription(
        key=SlpDeviceSettings.SLP_MIN_SETPOINT_TEMPERATURE,
        name=f"{NAME} min setpoint temperature",
        icon="mdi:thermometer-low",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.water_heater_minimum_setpoint_temperature_minimum,
        get_native_max_value=lambda entity: entity.device.water_heater_minimum_setpoint_temperature_maximum,
        native_step=1,
        get_native_value=lambda entity: entity.device.water_heater_minimum_setpoint_temperature,
        set_native_value=lambda entity,
        value: entity.device.async_set_min_setpoint_temp(value),
        system_types=[SystemType.VELIS],
        whe_types=[WheType.NuosSplit],
    ),
    AristonNumberEntityDescription(
        key=NuosSplitProperties.REDUCED_TEMP,
        name=f"{NAME} reduced temperature",
        icon="mdi:thermometer-chevron-down",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.water_heater_minimum_temperature,
        get_native_max_value=lambda entity: entity.device.water_heater_maximum_temperature,
        native_step=1,
        get_native_value=lambda entity: entity.device.water_heater_reduced_temperature,
        set_native_value=lambda entity,
        value: entity.device.async_set_water_heater_reduced_temperature(value),
        system_types=[SystemType.VELIS],
        whe_types=[WheType.NuosSplit],
    ),
    AristonNumberEntityDescription(
        key=ThermostatProperties.HEATING_FLOW_TEMP,
        name=f"{NAME} heating flow temperature",
        icon="mdi:thermometer",
        entity_category=EntityCategory.CONFIG,
        zone=True,
        get_native_min_value=lambda entity: entity.device.get_heating_flow_temp_min(
            entity.zone
        ),
        get_native_max_value=lambda entity: entity.device.get_heating_flow_temp_max(
            entity.zone
        ),
        get_native_step=lambda entity: entity.device.get_heating_flow_temp_step(
            entity.zone
        ),
        get_native_value=lambda entity: entity.device.get_heating_flow_temp_value(
            entity.zone
        ),
        set_native_value=lambda entity,
        value: entity.device.async_set_heating_flow_temp(value, entity.zone),
        system_types=[SystemType.GALEVO],
    ),
    AristonNumberEntityDescription(
        key=ThermostatProperties.HEATING_FLOW_OFFSET,
        name=f"{NAME} heating flow offset",
        icon="mdi:progress-wrench",
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        zone=True,
        max_zones=1,
        get_native_min_value=lambda entity: entity.device.get_heating_flow_offset_min(
            entity.zone
        ),
        get_native_max_value=lambda entity: entity.device.get_heating_flow_offset_max(
            entity.zone
        ),
        get_native_step=lambda entity: entity.device.get_heating_flow_offset_step(
            entity.zone
        ),
        get_native_value=lambda entity: entity.device.get_heating_flow_offset_value(
            entity.zone
        ),
        set_native_value=lambda entity,
        value: entity.device.async_set_heating_flow_offset(value, entity.zone),
        system_types=[SystemType.GALEVO],
    ),
    AristonNumberEntityDescription(
        key=EvoOneDeviceProperties.AV_SHW,
        name=f"{NAME} requested number of showers",
        icon="mdi:shower-head",
        native_min_value=0,
        get_native_max_value=lambda entity: entity.device.max_req_shower,
        native_step=1,
        get_native_value=lambda entity: entity.device.req_shower,
        set_native_value=lambda entity,
        value: entity.device.async_set_water_heater_number_of_showers(int(value)),
        whe_types=[WheType.Evo],
    ),
    AristonNumberEntityDescription(
        key=SeDeviceSettings.SE_ANTI_COOLING_TEMPERATURE,
        name=f"{NAME} anti cooling temperature",
        icon="mdi:thermometer-alert",
        entity_category=EntityCategory.CONFIG,
        get_native_min_value=lambda entity: entity.device.anti_cooling_temperature_minimum,
        get_native_max_value=lambda entity: entity.device.anti_cooling_temperature_maximum,
        native_step=1,
        get_native_value=lambda entity: entity.device.anti_cooling_temperature_value,
        set_native_value=lambda entity,
        value: entity.device.async_set_cooling_temperature_value(int(value)),
        whe_types=[WheType.LydosHybrid],
    ),
]

def _first_zone(device) -> int:
    """First thermostat zone of the device (the offset is set per zone)."""
    zones = device.zone_numbers
    return zones[0] if zones else 1


def _fmt_offset(value) -> str:
    """Offset option label: whole numbers without decimals, sign for positives."""
    value = float(value)
    text = f"{value:g}" if value == int(value) else f"{value:.1f}"
    return f"+{text}" if value > 0 else text


def _heating_flow_offset_options(entity) -> list[str]:
    """All offset values allowed by the device, from min to max by step."""
    zone = _first_zone(entity.device)
    low = entity.device.get_heating_flow_offset_min(zone)
    high = entity.device.get_heating_flow_offset_max(zone)
    step = entity.device.get_heating_flow_offset_step(zone) or 1
    if low is None or high is None:
        current = _heating_flow_offset_current(entity)
        return [current] if current is not None else []
    count = int(round((float(high) - float(low)) / float(step)))
    options = [_fmt_offset(float(low) + i * float(step)) for i in range(count + 1)]
    current = _heating_flow_offset_current(entity)
    if current is not None and current not in options:
        options.append(current)
    return options


def _heating_flow_offset_current(entity) -> str | None:
    value = entity.device.get_heating_flow_offset_value(_first_zone(entity.device))
    return None if value is None else _fmt_offset(value)


ARISTON_SELECT_TYPES: list[AristonSelectEntityDescription] = [
    AristonSelectEntityDescription(
        key=f"{ThermostatProperties.HEATING_FLOW_OFFSET}_select",
        name=f"{NAME} heating flow offset list",
        icon="mdi:format-list-numbered",
        entity_category=EntityCategory.CONFIG,
        get_current_option=_heating_flow_offset_current,
        get_options=_heating_flow_offset_options,
        select_option=lambda entity, option: entity.device.async_set_heating_flow_offset(
            float(option), _first_zone(entity.device)
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSelectEntityDescription(
        key=DeviceProperties.HYBRID_MODE,
        name=f"{NAME} hybrid mode",
        icon="mdi:cog",
        entity_category=EntityCategory.CONFIG,
        device_features=[DeviceFeatures.HYBRID_SYS],
        get_current_option=lambda entity: entity.device.hybrid_mode,
        get_options=lambda entity: entity.device.hybrid_mode_opt_texts,
        select_option=lambda entity, option: entity.device.async_set_hybrid_mode(
            option
        ),
        system_types=[SystemType.GALEVO],
    ),
    AristonSelectEntityDescription(
        key=DeviceProperties.BUFFER_CONTROL_MODE,
        name=f"{NAME} buffer control mode",
        icon="mdi:cup-water",
        entity_category=EntityCategory.CONFIG,
        device_features=[DeviceFeatures.BUFFER_TIME_PROG_AVAILABLE],
        get_current_option=lambda entity: entity.device.buffer_control_mode,
        get_options=lambda entity: entity.device.buffer_control_mode_opt_texts,
        select_option=lambda entity,
        option: entity.device.async_set_buffer_control_mode(option),
        system_types=[SystemType.GALEVO],
    ),
    AristonSelectEntityDescription(
        key=EvoOneDeviceProperties.MODE,
        name=f"{NAME} operation mode",
        icon="mdi:cog",
        get_current_option=lambda entity: entity.device.water_heater_current_mode_text,
        get_options=lambda entity: entity.device.water_heater_mode_operation_texts,
        select_option=lambda entity,
        option: entity.device.async_set_water_heater_operation_mode(option),
        system_types=[SystemType.VELIS],
        whe_types=[WheType.Evo],
    ),
]

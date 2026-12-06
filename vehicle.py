from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Optional

from utils import safe_float, safe_str


TRUE_VALUES = {True, 1, "1", "true", "True", "TRUE", "yes", "on", "locked", "closed"}
FALSE_VALUES = {False, 0, "0", "false", "False", "FALSE", "no", "off", "unlocked", "open"}


def first(data, *paths, default=None):
    for path in paths:
        current = data
        try:
            for part in path.split("."):
                if isinstance(current, dict):
                    current = current.get(part)
                else:
                    current = None
                if current is None:
                    break
            if current is not None:
                return current
        except Exception:
            continue
    return default


def boolish(value, default=None):
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    if isinstance(value, str):
        lower = value.strip().lower()
        if lower in {"true", "1", "yes", "on", "locked", "closed", "active", "available", "yes"}:
            return True
        if lower in {"false", "0", "no", "off", "unlocked", "open", "inactive", "unavailable"}:
            return False
    return default


def state_text(value, default="Unknown"):
    if value is None:
        return default
    if isinstance(value, bool):
        return "ON" if value else "OFF"
    if isinstance(value, dict):
        nested = first(value, "state", "status", default=None)
        if nested is not None:
            return state_text(nested, default)
    return safe_str(value, default)


def number_from(value, *keys):
    if isinstance(value, dict):
        return safe_float(first(value, *keys, default=None))
    return safe_float(value)


@dataclass
class VehicleState:
    vin: str = ""
    name: str = ""
    license_plate: str = ""
    doors_locked: Optional[bool] = None
    doors: str = "Unknown"
    windows: str = "Unknown"
    lights: str = "Unknown"
    trunk: str = "Unknown"
    bonnet: str = "Unknown"
    sunroof: str = "Unknown"
    fuel_level: Optional[float] = None
    fuel_range: Optional[float] = None
    total_range: Optional[float] = None
    odometer: Optional[float] = None
    vehicle_state: str = "Unknown"
    parking_state: str = "Unknown"
    parking_address: str = ""
    parking_latitude: Optional[float] = None
    parking_longitude: Optional[float] = None
    air_conditioning: str = "Unknown"
    air_conditioning_active: Optional[bool] = None
    target_temperature: Optional[float] = None
    auxiliary_heating: str = "Unknown"
    auxiliary_heating_active: Optional[bool] = None
    active_ventilation: str = "Unknown"
    active_ventilation_active: Optional[bool] = None
    fuel_type: str = "Unknown"
    charging_state: str = "Unknown"
    battery_soc: Optional[float] = None
    electric_range: Optional[float] = None
    charging_connected: Optional[bool] = None
    charge_target: Optional[float] = None
    charge_mode: str = "Unknown"
    charging_power: Optional[float] = None
    remaining_charging_time: Optional[float] = None
    charge_type: str = "Unknown"
    plug_lock_state: Optional[bool] = None
    charging_error_reason: str = ""
    operation_parameters: dict = field(default_factory=dict)
    operations_requiring_spin: list = field(default_factory=list)
    charging_captured_at: str = ""
    fuel_captured_at: str = ""
    odometer_captured_at: str = ""
    api_errors: list = field(default_factory=list)
    supported_operations: list = field(default_factory=list)
    captured_at: str = ""
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    def to_dict(self):
        result = asdict(self)
        result.pop("raw", None)
        return result

    @classmethod
    def from_api(cls, data):
        # Current API response wraps all vehicle fields below "vehicle".
        root = data.get("vehicle") if isinstance(data, dict) else None
        if not isinstance(root, dict):
            root = data if isinstance(data, dict) else {}

        info = root.get("info") or {}
        status = root.get("status") or {}
        overall = status.get("overall") or {}
        detail = status.get("detail") or {}
        fuel = root.get("fuelStatus") or root.get("fuel_status") or {}
        primary = fuel.get("primaryEngineRange") or {}
        odo = root.get("odometer") or {}
        parking = root.get("parkingPosition") or root.get("parking_position") or {}
        gps = parking.get("gpsCoordinates") or parking.get("gps_coordinates") or {}
        ac = root.get("airConditioning") or root.get("air_conditioning") or {}
        heat = root.get("auxiliaryHeating") or root.get("auxiliary_heating") or {}
        vent = root.get("activeVentilation") or root.get("active_ventilation") or {}
        charging = root.get("charging") or {}
        errors = data.get("errors") if isinstance(data, dict) else []
        operations = root.get("operations") or []
        if not isinstance(errors, list):
            errors = []

        vin = safe_str(first(root, "vin", default=first(info, "vin", "vehicleIdentificationNumber", default="")))
        name = safe_str(first(root, "name", default=first(info, "name", "vehicleName", "nickname", default="")))
        plate = safe_str(first(root, "licensePlate", "license_plate", default=first(info, "licensePlate", "license_plate", "registrationNumber", default="")))

        locked = boolish(first(overall, "doorsLocked", "reliableLockStatus", "locked", default=first(status, "doorsLocked", "reliableLockStatus", "locked", default=None)))
        doors = first(overall, "doors", "doorState", "doorStatus", default=first(status, "doors", "doorState", "doorStatus", default="Unknown"))
        windows = first(overall, "windows", "windowState", "windowStatus", default=first(status, "windows", "windowState", "windowStatus", default="Unknown"))
        lights = first(overall, "lights", "lightState", "lightStatus", default=first(status, "lights", "lightState", "lightStatus", default="Unknown"))
        trunk = first(detail, "trunk", "trunkState", "trunkStatus", default=first(status, "trunk", "trunkState", "trunkStatus", default="Unknown"))
        bonnet = first(detail, "bonnet", "hood", "bonnetState", "bonnetStatus", default=first(status, "bonnet", "hood", "bonnetState", "bonnetStatus", default="Unknown"))
        sunroof = first(detail, "sunroof", "sunroofState", "sunroofStatus", default=first(status, "sunroof", "sunroofState", "sunroofStatus", default="Unknown"))

        fuel_level = safe_float(first(primary, "currentFuelLevelInPercent", default=first(fuel, "currentFuelLevel", "fuelLevel", "level", "fuelLevelPercent", default=None)))
        fuel_type = safe_str(first(primary, "engineType", default=first(fuel, "carType", "engineType", default="Unknown")))
        fuel_range = safe_float(first(primary, "remainingRangeInKm", default=first(fuel, "fuelRange", "range", "remainingRange", default=None)))
        total_range = safe_float(first(fuel, "totalRangeInKm", "totalRange", default=first(root, "totalRangeInKm", "totalRange", default=None)))
        odometer = safe_float(first(odo, "mileageInKm", "value", "distance", "odometer", default=first(root, "odometer", default=None)))

        vehicle_state = state_text(first(root, "state", default=first(overall, "vehicleState", default="Unknown")))
        parking_state = state_text(first(parking, "state", "parkingState", default="Unknown"))
        address = first(parking, "formattedAddress", "address", "location.address", default="")
        latitude = safe_float(first(gps, "latitude", "lat", default=first(parking, "latitude", "lat", default=None)))
        longitude = safe_float(first(gps, "longitude", "lon", "lng", default=first(parking, "longitude", "lon", "lng", default=None)))

        ac_state = state_text(first(ac, "state", "status", "active", default="Unknown"))

        # CONFIRMED against the real OpenAPI spec: AirConditioning.state is
        # an 8-value enum (OFF, COOLING, HEATING, HEATING_AUXILIARY,
        # VENTILATION, COMPLETED, UNKNOWN, UNSUPPORTED), not a simple on/off
        # - ac_state above (and unit 16's existing display) keeps showing
        # that raw value unchanged. air_conditioning_active collapses it to
        # a plain tri-state on/off/unknown signal, used only for the
        # selector_on_off-mode remote-control device (unit 49 in
        # devices.py), whose UI only has Unknown/Off/On to show.
        raw_ac_state = ac_state.strip().upper() if isinstance(ac_state, str) else ""
        if raw_ac_state in ("COOLING", "HEATING", "HEATING_AUXILIARY", "VENTILATION"):
            ac_active = True
        elif raw_ac_state in ("OFF", "COMPLETED"):
            ac_active = False
        else:
            # UNKNOWN, UNSUPPORTED, "Unknown" (no data at all), or any value
            # not yet in the documented enum - left as Unknown rather than
            # guessed.
            ac_active = None

        target = first(ac, "targetTemperature", "targetTemperatureCelsius", "temperature", default=first(heat, "targetTemperature", "targetTemperatureCelsius", "temperature", default=None))
        target_temp = number_from(target, "value", "celsius", "temperature")
        heat_state = state_text(first(heat, "state", "status", "active", default="Unknown"))
        vent_state = state_text(first(vent, "state", "status", "active", default="Unknown"))

        # Same CONFIRMED-against-the-real-spec reasoning as air_conditioning_active
        # above, applied to the other two climate enums:
        #   AuxiliaryHeating.state: OFF, PREHEATING, HEATING_AUXILIARY,
        #     VENTILATION, UNKNOWN, UNSUPPORTED
        #   ActiveVentilation.state: OFF, PREHEATING, VENTILATION, UNKNOWN,
        #     UNSUPPORTED
        # Both collapse to the same tri-state on/off/unknown signal, used
        # only by their respective *_control selectors in devices.py.
        raw_heat_state = heat_state.strip().upper() if isinstance(heat_state, str) else ""
        if raw_heat_state in ("PREHEATING", "HEATING_AUXILIARY", "VENTILATION"):
            heat_active = True
        elif raw_heat_state == "OFF":
            heat_active = False
        else:
            heat_active = None

        raw_vent_state = vent_state.strip().upper() if isinstance(vent_state, str) else ""
        if raw_vent_state in ("PREHEATING", "VENTILATION"):
            vent_active = True
        elif raw_vent_state == "OFF":
            vent_active = False
        else:
            vent_active = None
        captured = safe_str(first(status, "carCapturedTimestamp", default=first(root, "carCapturedTimestamp", default=first(odo, "carCapturedTimestamp", default=""))))
        fuel_captured = safe_str(first(primary, "carCapturedTimestamp", default=first(fuel, "carCapturedTimestamp", default="")))
        odo_captured = safe_str(first(odo, "carCapturedTimestamp", default=""))

        # 2026-09-17/18/19: three real API dumps from a plug-in-hybrid Kodiaq
        # (reported via GitHub issue #9 - idle/CONNECT_CABLE, actively
        # CHARGING, and READY_FOR_CHARGING right after a session ended)
        # confirmed this endpoint nests charging data one level deeper than
        # the flat lookups below originally assumed:
        #   charging.status.state                                    (was read as flat charging.state)
        #   charging.status.battery.stateOfChargeInPercent           (was read as flat charging.stateOfChargeInPercent)
        #   charging.status.battery.remainingCruisingRangeInMeters   (METERS; no flat equivalent existed)
        #   charging.status.chargePowerInKw                          (was read as flat charging.chargingPowerInKw - also misnamed)
        #   charging.status.remainingTimeToFullyChargedInMinutes     (confirmed by the CHARGING dump; was a guess before)
        #   charging.settings.targetStateOfChargeInPercent           (was read as flat charging.targetStateOfChargeInPercent)
        #   charging.settings.preferredChargeMode                    (key wasn't in the candidate list at all)
        # The nested paths are added alongside the old flat candidates (first()
        # already supports dotted paths) rather than replacing them, so a
        # response shape that does have them flat still works.
        charging_state = state_text(first(charging, "status.state", "state", "chargingState", "status", default="Unknown"))
        # API v1.2.0: optional, present only together with state CHARGING_ERROR.
        charging_error_reason = state_text(first(
            charging, "status.chargingErrorReason", "chargingErrorReason", default=""
        )).strip()
        if charging_error_reason.upper() == "UNKNOWN":
            charging_error_reason = ""
        # API v1.2.0: operations[].vehicleDependentParameters (list of strings).
        operation_parameters = {}
        # API v1.3.0: operations[].requiresSpin - the request must carry the S-PIN.
        operations_requiring_spin = [
            str(x["name"]) for x in operations
            if isinstance(x, dict) and x.get("name") and x.get("requiresSpin") is True
        ]
        for x in operations:
            if isinstance(x, dict) and x.get("name"):
                vdp = x.get("vehicleDependentParameters")
                if isinstance(vdp, list):
                    # v1.2.0 spec: array of {"name": "<field>"} objects.
                    names = [str(v.get("name")) if isinstance(v, dict) else str(v)
                             for v in vdp if (v.get("name") if isinstance(v, dict) else v)]
                    if names:
                        operation_parameters[str(x["name"])] = names
        battery_soc = safe_float(first(
            charging,
            "status.battery.stateOfChargeInPercent",
            "batteryLevelInPercent", "stateOfChargeInPercent", "currentSoCInPercent", "socInPercent",
            default=first(charging, "battery", "soc", default=None),
        ))

        electric_range_m = safe_float(first(charging, "status.battery.remainingCruisingRangeInMeters", default=None))
        if electric_range_m is not None:
            electric_range = electric_range_m / 1000.0
        else:
            # Fallback for hybrids: fuelStatus.secondaryEngineRange carries the
            # electric side's range in km already, confirmed in the same dump.
            electric_range = safe_float(first(
                charging, "remainingRangeInKm", "electricRangeInKm", "rangeInKm",
                default=first(fuel, "secondaryEngineRange.remainingRangeInKm", default=None),
            ))

        # Confirmed via a real Elroq dump (pure BEV): the API's fuelStatus
        # object is absent entirely for a vehicle with no combustion engine
        # at all, so total_range above (which only looks under
        # fuelStatus/root) never finds anything and stays None forever, even
        # though electric_range correctly resolves. For a pure BEV, total
        # range and electric range are the same number - only fall back when
        # there's no fuel-side contribution at all (fuel_range is also None),
        # so a PHEV/hybrid with real fuel telemetry is unaffected.
        if total_range is None and fuel_range is None and electric_range is not None:
            total_range = electric_range

        # Computed once and reused below: the raw (unformatted) state text,
        # or "" if no state key was found anywhere. "" is deliberately
        # distinct from a known state value - it means we have no
        # information at all, so nothing should be inferred from it.
        raw_charge_state = state_text(first(charging, "status.state", "state", default="")).strip().upper()

        # v1.1.0 API release: charging.status can now optionally carry the
        # plug state directly - plugConnectionState (CONNECTED/DISCONNECTED)
        # and plugLockState (LOCKED/UNLOCKED) - instead of requiring it to be
        # inferred from the derived state above. Per the API's own release
        # notes: an omitted derived state must never be read as
        # "disconnected", and new derived-state values may appear over time.
        # Both were already true of the fallback below (it only acts on
        # states it explicitly recognizes, and "" from an omitted state is
        # never treated as CONNECT_CABLE) - this just adds the more direct,
        # authoritative source and prefers it when present.
        raw_plug_connection_state = state_text(first(charging, "status.plugConnectionState", "plugConnectionState", default="")).strip().upper()
        raw_plug_lock_state = state_text(first(charging, "status.plugLockState", "plugLockState", default="")).strip().upper()
        plug_lock_state = True if raw_plug_lock_state == "LOCKED" else (False if raw_plug_lock_state == "UNLOCKED" else None)

        charging_connected = boolish(first(charging, "connected", "isConnected", "pluggedIn", "chargingCableConnected", default=None))
        if charging_connected is None and raw_plug_connection_state:
            if raw_plug_connection_state == "CONNECTED":
                charging_connected = True
            elif raw_plug_connection_state == "DISCONNECTED":
                charging_connected = False
        if charging_connected is None:
            # Fallback for responses without plugConnectionState (it's
            # optional, so older API versions or some vehicles may omit it).
            # "CONNECT_CABLE" (not connected - the API telling the user to
            # plug in) and "CHARGING" (must be connected to be charging) are
            # confirmed, unambiguous signals. "READY_FOR_CHARGING" (issue #9
            # - session just ended, cable still in) implies connected too.
            # Other/unknown state values are left as None (Unknown) rather
            # than guessed.
            if raw_charge_state in ("CONNECT_CABLE",):
                charging_connected = False
            elif raw_charge_state in ("CHARGING", "READY_FOR_CHARGING"):
                charging_connected = True
        charge_target = safe_float(first(
            charging,
            "settings.targetStateOfChargeInPercent",
            "targetStateOfChargeInPercent", "targetSoCInPercent", "targetBatteryLevelInPercent", "targetSoc",
            default=None,
        ))
        charge_mode = state_text(first(
            charging,
            "settings.preferredChargeMode", "preferredChargeMode",
            "mode", "chargeMode", "chargingMode",
            default="Unknown",
        ))
        charging_captured = safe_str(first(charging, "carCapturedTimestamp", "capturedAt", default=""))
        charging_power = safe_float(first(
            charging,
            "status.chargePowerInKw",
            "chargePowerInKw", "chargingPowerInKw", "chargingPowerInKW", "powerInKw", "chargingPower",
            default=None,
        ))

        # Issue #9: once a charge session ends, remainingTimeToFullyChargedInMinutes
        # disappears from the API response entirely rather than being reported
        # as 0 (confirmed by the READY_FOR_CHARGING dump - chargePowerInKw is
        # still explicitly 0.0 there, but remainingTimeToFullyChargedInMinutes
        # is simply absent). devices.py's _update_custom_numeric skips writes
        # when the parsed value is None, so without this the device kept
        # showing whatever the last real "minutes remaining" reading was,
        # indefinitely, long after charging had actually finished. The key
        # only appears to exist while state == CHARGING, so any other *known*
        # state resets it to 0; a genuinely unknown state (raw_charge_state
        # == "", i.e. no state key found at all) is left alone rather than
        # guessed, since we have no information to act on in that case.
        remaining_charging_time = safe_float(first(
            charging,
            "status.remainingTimeToFullyChargedInMinutes",
            "remainingTimeToFullyChargedInMinutes", "remainingChargingTimeInMinutes", "remainingChargingTime",
            default=None,
        ))
        if remaining_charging_time is None and raw_charge_state and raw_charge_state != "CHARGING":
            remaining_charging_time = 0.0

        # CONFIRMED against the real OpenAPI spec: ChargingStatus.chargeType
        # is an AC/DC/OFF enum at exactly the status.chargeType path already
        # checked first below. None of the three real dumps captured so far
        # (CONNECT_CABLE, CHARGING, READY_FOR_CHARGING) happened to contain
        # it, so it may still be absent for some vehicles/states, but the
        # lookup path itself is correct - no change needed here.
        charge_type = state_text(first(
            charging,
            "status.chargeType", "status.chargingType",
            "chargeType", "type", "chargingType",
            default="Unknown",
        ))

        return cls(
            vin=vin, name=name, license_plate=plate,
            doors_locked=locked, doors=state_text(doors), windows=state_text(windows),
            lights=state_text(lights), trunk=state_text(trunk), bonnet=state_text(bonnet),
            sunroof=state_text(sunroof), fuel_level=fuel_level, fuel_range=fuel_range,
            total_range=total_range, odometer=odometer, vehicle_state=vehicle_state,
            parking_state=parking_state, parking_address=safe_str(address),
            parking_latitude=latitude, parking_longitude=longitude,
            air_conditioning=ac_state, air_conditioning_active=ac_active, target_temperature=target_temp,
            auxiliary_heating=heat_state, auxiliary_heating_active=heat_active,
            active_ventilation=vent_state, active_ventilation_active=vent_active,
            fuel_type=fuel_type, charging_state=charging_state, battery_soc=battery_soc,
            electric_range=electric_range, charging_connected=charging_connected,
            charge_target=charge_target, charge_mode=charge_mode,
            charging_power=charging_power, remaining_charging_time=remaining_charging_time,
            charge_type=charge_type, plug_lock_state=plug_lock_state,
            charging_error_reason=charging_error_reason, operation_parameters=operation_parameters,
            operations_requiring_spin=operations_requiring_spin,
            charging_captured_at=charging_captured, fuel_captured_at=fuel_captured,
            odometer_captured_at=odo_captured, api_errors=errors,
            supported_operations=[(x.get("name") if isinstance(x, dict) else str(x)) for x in operations],
            captured_at=captured, raw=data,
        )

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            return cls()
        allowed = {k: v for k, v in data.items() if k in cls.__dataclass_fields__ and k != "raw"}
        return cls(**allowed)

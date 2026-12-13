MySkoda API Integration for Domoticz

**Version 0.4.5.0**

A Domoticz Python plugin for the official Škoda MySkoda Public API: vehicle telemetry is always read-only, plus three optional, off-by-default remote commands.

## Highlights

- Vehicle telemetry is always read-only; three remote commands (Air Conditioning, Active Ventilation, Auxiliary Heating Control) are opt-in and off by default - see "Remote vehicle commands" below.
- Authentication with the API's `X-API-Key` header.
- Current API response format with `vehicle` data and optional partial-response `errors`.
- Retry handling for transient 5xx responses; HTTP 429 is scheduled by the plugin instead of retried inline.
- `Retry-After` and exponential backoff support.
- Last-known-good vehicle state cache.
- API rate-limit and API-key expiry diagnostics.
- RFC-style API problem types exposed in API Status when supplied by the API.
- Native Domoticz selector devices for semantic states.
- Native Domoticz Alert sensor for API-key health.
- Daily and previous-day distance tracking as informational Custom Sensors; cumulative distance statistics remain on the odometer counter (unit 12).
- Charging, battery, climate, security, fuel and telemetry diagnostics.
- Charging power, remaining charging time and charge type (AC/DC), sourced from the same charging data already polled - no extra API call.
- Python standard library only; no third-party runtime dependencies.
- Existing Domoticz units 1–44 are preserved for upgrade compatibility; units 45–47 are new in 0.4.3.1-001-alpha, unit 48 in 0.4.3.1-003-alpha, unit 49 (Air Conditioning Control) in 0.4.4.0, units 50–51 (Active Ventilation / Auxiliary Heating Control) in 0.4.4.002, unit 52 (Charging Error Reason) in 0.4.4.4, and unit 53 (Charge Target Control) in 0.4.5.0. Units 16, 18, 19 and 34 were retired in 0.4.5.0 (see "Upgrading to 0.4.5.0" below); their numbers are not reused.

## Requirements

- Domoticz with Python plugin support (2026.3 tested).
- Python 3.
- A valid MySkoda API key.
- The vehicle VIN.
- Network access from Domoticz to the MySkoda API.

No third-party Python package is required by the plugin.

## Supported vehicles

The plugin talks to the same `vehicles/{vin}` MySkoda Public API endpoint for every model, so it should work for any Škoda in principle. This table tracks which models have actually been exercised against real API responses, versus ones still assumed to work.

| Model | Code | Status |
|---|---|---|
| Octavia 4 Facelift | NX | In development |
| Kodiaq II PHEV | PS | In development |
| Karoq Sportline 2.0 TFSI 140kW (MY2020) | NU | In development |
| Elroq (pure BEV) | — | In development |

- **Checked** — confirmed against a real captured API response for that model/powertrain.
- **In development** — plugin is expected to work, but the raw API shape for this specific model/powertrain hasn't been confirmed yet; if you hit missing/zero values, please open an issue with a raw `charging`/`fuelStatus` dump (see [`verify_charging_fields.py`](./verify_charging_fields.py)).
- **Elroq (pure BEV)** — the fixes in 0.4.4.2 were verified against a real API response dump from a tester, but not yet on a live fresh install; see [issue #12](https://github.com/janreimen/Domoticz-MySkodaAPI/issues/12).

### Known-compatible models (not yet tried with this plugin)

Škoda's own MyŠkoda app description states which models currently have MyŠkoda/Škoda Connect support at all - a prerequisite for reaching the API this plugin uses, independent of whether anyone has confirmed the exact JSON shape for it. Nobody has tested these with this plugin yet, so treat them as "should work" rather than verified; the model codes below are left blank rather than guessed - please open a PR or issue if you can confirm one.

| Model | Code | Source |
|---|---|---|
| Enyaq / Enyaq Coupé | — | Škoda MyŠkoda app description |
| Scala | — | Škoda MyŠkoda app description |
| Kamiq | — | Škoda MyŠkoda app description |
| Fabia (4th generation) | — | Škoda MyŠkoda app description |
| Octavia iV (PHEV) | NX | Škoda MyŠkoda app description; same body/code as the Octavia 4 Facelift above, different powertrain |
| Superb / Superb iV (PHEV) | — | Škoda MyŠkoda app description |
| Karoq (produced late 2020 onward) | — | Škoda MyŠkoda app description; note this plugin's own Karoq test above is a specific MY2020 unit, not a blanket confirmation for the whole model line |

Not listed because Škoda's own description doesn't claim MyŠkoda support for them: any Škoda older than roughly the early-2020s connected-services rollout (older Fabia/Rapid/Yeti/Citigo generations, pre-2020 Karoq, etc.). If your car isn't in either table, the safest first step is confirming it actually has MyŠkoda app connectivity before troubleshooting the plugin itself.

## Installation

Copy the complete plugin directory into the Domoticz `plugins` directory:

```text
<domoticz>/plugins/Domoticz-MySkodaAPI/
```

The directory must contain `plugin.py` and the supporting Python modules shipped with this release.

Restart Domoticz after installing or replacing the plugin.

## Configure the Domoticz hardware

Add a new hardware instance for **MySkoda API Integration**.

The plugin configuration fields are:

| Field | Description |
|---|---|
| API Key | MySkoda Public API key; stored by Domoticz as a password field |
| VIN | Vehicle VIN |
| Poll Interval (minutes) | Polling interval, default 30 minutes; accepted range 15–60 minutes |
| Enable Remote Commands | Off (default) or On. Gates all `*_control` units (see "Remote vehicle commands" below); leave Off for a purely read-only installation |
| Auxiliary Heating PIN (S-PIN) | Optional; stored by Domoticz as a password field. Only required to *start* Auxiliary Heating Control (unit 51) - not needed for Air Conditioning, Active Ventilation, or to stop Auxiliary Heating |
| Debug | Off, Basic or Verbose |

Almost every selector device is a **telemetry display, not a control**: clicking one in the Domoticz UI does nothing to the vehicle, and the selector is restored to the last API-reported state. The three exceptions are **Air Conditioning Control** (unit 49), **Active Ventilation Control** (unit 50) and **Auxiliary Heating Control** (unit 51) - see "Remote vehicle commands" below.

## Device units

The plugin deliberately keeps the established unit numbers:

| Unit | Device |
|---:|---|
| 1 | Vehicle |
| 2 | Doors Locked |
| 3 | Doors |
| 4 | Windows |
| 5 | Lights |
| 6 | Trunk |
| 7 | Bonnet |
| 8 | Sunroof |
| 9 | Fuel Level |
| 10 | Fuel Range |
| 11 | Total Range |
| 12 | Odometer / Mileage — cumulative RFXMeter counter used for Domoticz statistics |
| 13 | Vehicle State |
| 14 | Parking Address |
| 15 | Parking GPS |
| 16 | *Retired in 0.4.5.0 — use unit 49* |
| 17 | Target Temperature |
| 18 | *Retired in 0.4.5.0 — use unit 51* |
| 19 | *Retired in 0.4.5.0 — use unit 50* |
| 20 | Vehicle Captured |
| 21 | API Key Expiry |
| 22 | API Rate Limit |
| 23 | API Status |
| 24 | Today Distance — informational Custom Sensor; resets at local midnight |
| 25 | Yesterday Distance — informational Custom Sensor; previous completed day |
| 26 | Vehicle Security |
| 27 | Climate State |
| 28 | Data Quality |
| 29 | Fuel / Engine Type |
| 30 | Charging State |
| 31 | Battery SoC |
| 32 | Electric Range |
| 33 | Charging Connected |
| 34 | *Retired in 0.4.5.0 — use unit 53* |
| 35 | Charge Mode |
| 36 | Charging Captured |
| 37 | Fuel Captured |
| 38 | Odometer Captured |
| 39 | API Capabilities |
| 40 | API Data Errors |
| 41 | Supported Operations |
| 42 | API Rate Remaining |
| 43 | API Rate Reset In |
| 44 | API Key Status |
| 45 | Charging Power |
| 46 | Remaining Charging Time |
| 47 | Charge Type |
| 48 | Plug Lock State |
| 49 | Air Conditioning Control — writable; see "Remote vehicle commands" |
| 50 | Active Ventilation Control — writable; see "Remote vehicle commands" |
| 51 | Auxiliary Heating Control — writable; see "Remote vehicle commands" |
| 52 | Charging Error Reason |
| 53 | Charge Target Control — writable; see "Charge Target Control" |

### Distance tracking and Domoticz statistics

- **Unit 12 — Odometer / Mileage** remains the cumulative RFXMeter counter. It must only move upward (apart from a genuine odometer reset) and is the distance source for Domoticz daily/monthly/yearly statistics.
- **Unit 24 — Today Distance** is an informational Custom Sensor and resets to zero at local midnight.
- **Unit 25 — Yesterday Distance** is an informational Custom Sensor containing the completed previous day.
- Units 24 and 25 are deliberately not RFXMeter counters, preventing negative midnight counter deltas.

### Unit 44 — API Key Status

Unit 44 is a native Domoticz General/Alert sensor:

- **Green** — API key OK.
- **Yellow** — API key expires within the warning threshold.
- **Red** — API key expired.
- **Gray** — expiry status is unknown.

The default warning threshold is **30 days** (`API_KEY_EXPIRY_WARNING_DAYS`).

### API diagnostics

- **Unit 21 — API Key Expiry:** numeric days remaining.
- **Unit 22 — API Rate Limit:** API request limit reported/used by the integration.
- **Unit 23 — API Status:** HTTP status code and meaning; includes the short RFC problem type when the API supplies one.
- **Unit 40 — API Data Errors:** partial-response/API data errors.
- **Unit 42 — API Rate Remaining:** remaining requests in the current rate-limit window.
- **Unit 43 — API Rate Reset In:** seconds until the rate-limit quota resets.
- **Unit 44 — API Key Status:** visual API-key health.

### Units 45–47 — Charging diagnostics (0.4.3.1-001-alpha)

- **Unit 45 — Charging Power:** current charging power in kW.
- **Unit 46 — Remaining Charging Time:** minutes until fully charged.
- **Unit 47 — Charge Type:** `AC` or `DC`.

These are parsed from the `charging` object already fetched for units 30–35; no new API call or `API_INCLUDE` entry was needed.

The JSON field names used to extract these three values were not available in the published API documentation at the time of writing and have not yet been confirmed against a live response for every vehicle/account. Run `python3 verify_charging_fields.py <API_KEY> <VIN>` once (see "Development and tests" below) to confirm the field names for your vehicle before relying on these units; if they don't match, add the real key names to the candidate lists in `vehicle.py`.

### Unit 48 — Plug Lock State (0.4.3.1-003-alpha)

- **Unit 48 — Plug Lock State:** `Locked` or `Unlocked`, from the API's `plugLockState` field.

Added following the MySkoda API's v1.1.0 release, which introduced two new optional fields under `charging.status`:

- **`plugConnectionState`** (`CONNECTED`/`DISCONNECTED`) - now the preferred, authoritative source for **Unit 33 — Charging Connected**, used ahead of the older heuristic that inferred it from the derived charging state. That heuristic is kept as a fallback for responses without this field.
- **`plugLockState`** (`LOCKED`/`UNLOCKED`) - new information with no prior equivalent, exposed as Unit 48 above.

The v1.1.0 release notes also clarify two things about the *derived* charging state (`charging.status.state` - `CONNECT_CABLE`, `CHARGING`, `READY_FOR_CHARGING`, etc.): an omitted value never means the plug was reported as disconnected, and new values may be added over time. Both were already true of this plugin's fallback logic (it only acts on states it explicitly recognizes, and never infers "disconnected" from an absent state) - no behavior change was needed there, only confirmation.

Both new fields are optional, so vehicles/accounts on an older API revision will simply have `charging_connected` fall back to the existing heuristic and `plug_lock_state` stay `Unknown`.

### Unit 52 — Charging Error Reason (0.4.4.4, API v1.2.0)

MyŠkoda API v1.2.0 adds a `CHARGING_ERROR` value to the derived charging state (`charging.status.state`). It is reported when the vehicle signals a charging error while the cable is still connected, for example when a phase of the charging station is switched off during charging. Previously the state was simply omitted in that case.

- **Unit 30 — Charging State** shows `CHARGING_ERROR` as **Error**.
- **Unit 52 — Charging Error Reason** shows the optional `charging.status.chargingErrorReason` (for example `NO_GRID_VOLTAGE`, `ERROR_LOCK`, `ERROR_CHARGING_SYSTEM`), or `NONE` when no reason is reported. The API lists many possible values and says new ones may be added, so the plugin displays whatever the vehicle reports without translating it.
- **Unit 41 — Supported Operations** now also shows the API's new `vehicleDependentParameters`, e.g. `startAuxiliaryHeating(targetTemperature/startMode)`. The plugin itself never sends `targetTemperature` or `startMode` when starting Auxiliary Heating, so the API's new 422 for unsupported fields does not affect it.

### Supported Operations — S-PIN marker and new operations (0.4.4.5, API v1.3.0)

API v1.3.0 adds two things to the `operations` list that feeds **Unit 41 — Supported Operations**:

- **`requiresSpin`** per operation. Operations that need the vehicle's S-PIN in the request show `[S-PIN]` after their name. Currently only `startAuxiliaryHeating` does, which matches what the plugin already does (it sends the PIN configured in the hardware settings, and only when starting).
- **`setChargingCurrent`** is a new operation on vehicles with charging support. Its parameter, either `chargingCurrent` or `maxChargingCurrentAmpere` depending on the vehicle, is shown in brackets. The API leaves the parameter list empty while the vehicle's charging settings cannot be retrieved, in which case only the name is shown. The plugin only **lists** this operation; it does not send it yet (see ROADMAP). For reference, the API accepts exactly one of `chargingCurrent` (`REDUCED` or `MAXIMUM`) or `maxChargingCurrentAmpere` (5, 10, 13 or 32 A) on `PUT /api/v1/vehicles/{vin}/charging/current`.

Unit 41 holds at most 250 characters. With all 12 operations listed it first drops the parameter details, then the `[S-PIN]` markers, so the operation names are never cut off.

Example: `startAuxiliaryHeating[S-PIN](targetTemperature/startMode),stopAuxiliaryHeating,setChargingCurrent(maxChargingCurrentAmpere)`

### Charging State and Charge Mode mapping (0.4.4.3)

Charging State (unit 30) maps every value the API documents: `CONNECT_CABLE`, `READY_FOR_CHARGING` and `NOT_READY_FOR_CHARGING` show as *Not Charging*; `CHARGING` as *Charging*; `CONSERVING`, `DISCHARGING` and `CHARGING_INTERRUPTED` have their own labels. Charge Mode (unit 35) maps `MANUAL` to *Manual*; `TIMER`, `TIMER_CHARGING_WITH_CLIMATISATION` and `PREFERRED_CHARGING_TIMES` to *Scheduled*; `ONLY_OWN_CURRENT`, `IMMEDIATE_DISCHARGING` and `HOME_STORAGE_CHARGING` to *Other*. A value the plugin does not know shows as *Unknown*.

Unit 41 (Supported Operations) relies on the API's `operations` part, which the plugin now requests with every poll. If the API ever rejects it with HTTP 400, the plugin retries once without it and stops requesting it until the next restart.

### Upgrading to 0.4.5.0: retired devices

Four read-only devices were redundant or wrong and are no longer provided:

| Retired unit | Name | Use instead |
|---|---|---|
| 16 | Air Conditioning | Air Conditioning Control (unit 49) |
| 18 | Auxiliary Heating | Auxiliary Heating Control (unit 51) |
| 19 | Active Ventilation | Active Ventilation Control (unit 50) |
| 34 | Charge Target | Charge Target Control (unit 53) |

Why: the three climate selectors showed no label or "Unknown" for real API values such as `COOLING`, `VENTILATION` or `PREHEATING`, while the Control units read the same API fields and show on/off correctly. The Control units update on every poll even with *Enable Remote Commands* Off, so they also work as plain read-only displays. The Charge Target percentage showed the same value as Charge Target Control.

**The plugin does not delete anything.** It simply no longer creates or updates these four devices. On an existing install they stay in Domoticz and keep showing their **last value, frozen**, so do not trust them. Each start writes one line per leftover device to the log, for example `Retired device unit 16 (Air Conditioning) is no longer updated; use Air Conditioning Control (unit 49) instead and delete the old device in Setup > Devices when it is not needed any more`. A fresh install never creates them.

**Before you delete the old devices**, check what still uses them: dashboards and floorplans, scenes and groups, dzVents, Lua, Blockly and notification rules, and any external system that reads them by idx or name. Point those at the new unit first. Deleting a device also removes its history graph, so keep the old one until you no longer need the history.

**To remove the four old devices in the Domoticz web interface:**

1. Open **Setup → Devices**.
2. In the *Hardware* filter, pick this plugin's hardware. Find the rows named `<hardware name> - Air Conditioning`, `- Auxiliary Heating`, `- Active Ventilation` and `- Charge Target` (the Idx column shows the device number, and the Unit shows 16, 18, 19 and 34). Take care not to select the `… Control` devices, which have the same start of the name.
3. Tick the boxes of the four rows (or use the red trash can on each row).
4. Click **Delete** (the red button above the list) and confirm.

If you delete a retired device by hand, the plugin does not recreate it.

### Unit 53 — Charge Target Control (0.4.5.0)

Sets the vehicle's charge target. It is a selector with the levels **Unknown, 50%, 60%, 70%, 80%, 90%, 100%** and sends `PUT {vehicle}/charging/limit` with `{"targetStateOfChargeInPercent": <percent>}` (the API operation `setChargingLimit`). The spec says vehicles typically accept 50–100% in steps of 10, which is also what the MyŠkoda app offers, so those are the only choices.

- It follows the same rules as the other control units: it only works with **Enable Remote Commands** set to On, and otherwise the selector snaps back to the reported value.
- It shows the vehicle's **current** target and replaces the old read-only *Charge Target* percentage (unit 34, retired). A target the selector cannot show, for example 85%, appears as *Unknown*.
- When the API accepts the command (HTTP 202), the selector moves to the new value straight away. The vehicle confirms the new target on a later poll, and the selector then follows the reported value.
- If the vehicle reports its supported operations and `setChargingLimit` is not among them (see *Supported Operations*, unit 41), the command is not sent and the selector snaps back. If the list is empty or unknown, the command is sent and the vehicle decides.
- Selecting *Unknown* is not a command and just snaps back.

### Units 49–51 — Remote vehicle commands (0.4.4.0 / 0.4.4.002)

- **Unit 49 — Air Conditioning Control** (0.4.4.0): `On` sends `POST {vehicle}/air-conditioning/start` with a target temperature of 21°C; `Off` sends `.../stop`.
- **Unit 50 — Active Ventilation Control** (0.4.4.002): `On`/`Off` send `POST {vehicle}/active-ventilation/start` / `.../stop`. Neither endpoint takes a request body or a PIN.
- **Unit 51 — Auxiliary Heating Control** (0.4.4.002): `On` sends `POST {vehicle}/auxiliary-heating/start` with the configured Security PIN (`spin`); `Off` sends `.../stop`, which needs no PIN.

All three are **off by default** and gated by the **Enable Remote Commands** hardware setting (Mode4). With it Off, clicking any of these selectors does nothing - the API is never called and the selector reverts to its last known state, exactly like the read-only selectors.

With it On:

- Starting Auxiliary Heating additionally requires the **Auxiliary Heating PIN (S-PIN)** hardware setting (Mode5) to be filled in; if it's empty, the start is refused with a clear log message and the selector reverts. The PIN is never written to any log line, at any Debug level. Stopping Auxiliary Heating does not need the PIN.
- A successful command optimistically updates the selector immediately; the next poll corrects it if the vehicle doesn't end up where expected. A failed command (non-2xx response) reverts the selector back to the last cached API state instead of leaving it stuck where you clicked it.
- Command responses carry the same `RateLimit-*`/`X-API-Key-Expires-At` headers as the main poll, and are booked against the same rate-limit diagnostics (units 21–22, 42–44).

**Not every vehicle supports every operation.** Check **Unit 41 — Supported Operations** (and Unit 40 — API Data Errors, which flags e.g. `AIR_CONDITIONING_UNSUPPORTED` per-vehicle) before assuming a failed command is a plugin bug - a `422 operation-not-supported` response means the vehicle itself lacks that capability, not that something is broken here. A `429` response (including the vehicle-specific `vehicle-not-accepting-requests` problem type) means retry later; the plugin already retries automatically up to 3 times, honoring the API's own `Retry-After` header.

### Known command support by vehicle (0.4.4.1)

Which of the three commands actually work is decided entirely by Škoda's backend per VIN - most likely tied to which physical options the vehicle was ordered with (a remote-start-capable AC compressor and an electric/fuel-fired auxiliary heater are typically separate factory options on VW Group vehicles, not bundled together) and/or the car's MySkoda Connect service entitlements. It is **not** determined by model, generation, or powertrain alone - the two real reports below show the *opposite* pattern on two different cars:

| Vehicle | Air Conditioning | Active Ventilation | Auxiliary Heating |
|---|---|---|---|
| Kodiaq II PHEV | ✅ Works | ❌ `422 operation-not-supported` | ❌ `422 operation-not-supported` |
| Octavia 4th gen | ❌ `422 operation-not-supported` | ❌ `422 operation-not-supported` | ✅ Works |

(Kodiaq PHEV reported in [issue #9](https://github.com/janreimen/Domoticz-MySkodaAPI/issues/9#issuecomment-6011087562) by [@SanderNijdam](https://github.com/SanderNijdam); Octavia 4th gen is this project's own tested vehicle.)

A `422` here is never a plugin bug - it's the vehicle itself declining the command. Before assuming otherwise, check **Unit 40 — API Data Errors** for that vehicle: a command whose telemetry field is already flagged `..._UNSUPPORTED` there will always `422`, while one flagged only `..._UNAVAILABLE` (or not flagged at all) may still work. If you can confirm support (or lack of it) for a vehicle not listed above, please open an issue or PR so this table can grow.

## API behavior

The plugin retrieves vehicle data using:

```text
GET https://public.api.connect.skoda-auto.cz/api/v1/vehicles/{vin}
```

Authentication is sent as:

```text
X-API-Key: <your-api-key>
```

The integration also consumes API response headers such as API-key expiry and rate-limit information when available.

Transient server errors (500, 502, 503, 504) are retried with bounded backoff, honouring `Retry-After` up to 60 seconds; a longer `Retry-After` is not waited out inside the poll. HTTP 429 is never retried inline: the plugin backs off and tries again on its own schedule, honouring `Retry-After`, so Domoticz is not blocked and API quota is not wasted.

A successful HTTP 200 response may still contain partial-data errors. Such errors do not automatically invalidate usable vehicle data.

## Runtime state and repository hygiene

The plugin creates local runtime state files for caching and distance tracking. These are **runtime files, not release files**, and must not be committed to Git.

The repository `.gitignore` excludes:

```text
myskoda_last_state.json
myskoda_distance_state.json
*_state.json
*.state.json
__pycache__/
*.py[cod]
.pytest_cache/
*.swp
*.swo
```

Never commit:

- API keys or credentials.
- Private vehicle information.
- Runtime JSON state files.
- Local backups or `archive/` material.
- Logs containing sensitive data.

If sensitive files were already committed, deleting them in a new commit does **not** remove them from Git history. Rewrite the repository history and rotate/revoke any exposed credentials.

## Development and tests

The project contains a lightweight test suite in `tests.py`.

Run it in an environment where the Domoticz Python plugin API is available:

```bash
python3 tests.py
```

For a basic source-tree syntax check without Domoticz, use:

```bash
python3 -m py_compile *.py
```

`verify_charging_fields.py` is a standalone helper (no Domoticz dependency) that fetches one real API response and checks the raw `charging` object against the field-name candidates used for units 45–47, plus the v1.1.0 `plugConnectionState`/`plugLockState` fields used by units 33/48:

```bash
python3 verify_charging_fields.py <API_KEY> <VIN>
```

## Release checklist

Before publishing a release:

```bash
git status --short --ignored
git add .
git status
git commit -m "Release 0.4.5.0"
git tag -a 0.4.5.0 -m "Release 0.4.5.0"
```

Then push the actual repository branch and tag:

```bash
git push origin <branch>
git push origin 0.4.5.0
```

Do not assume the branch is `master` or `main`; check with:

```bash
git branch --show-current
```

The published source tree must not contain `archive/` or runtime state JSON files.

## PyPluginStore

This plugin is intended to be installable via [PyPluginStore](https://github.com/adrighem/PyPluginStore), the Domoticz plugin manager. Its release-channel requires plain numeric tags (`MAJOR.MINOR.PATCH[.BUILD]`, no `-alpha`/`-beta` suffix - see the tag-format policy note in `CHANGELOG.md`), which is why release tags from `0.4.3.2` onward look different from the `0.4.3.1-00N-alpha` line before it.

Source-level requirements PyPluginStore's CI and AST security scanner check for are already satisfied: `plugin.py` at the repository root with a stable `key="MySkodaAPI"`; no third-party dependencies; and no use anywhere in the codebase of the patterns its scanner flags (`os.system`, `subprocess(shell=True)`, `eval`, `exec`, `pickle`, `shutil.rmtree`, `os.remove`).

Listing this plugin requires a separate pull request adding an entry to `registry.json` in the PyPluginStore repository itself (not this one). A ready-to-submit entry, matching the schema PyPluginStore's `docs/registry_local.md` documents:

```json
{
    "package_id": "Domoticz-MySkodaAPI",
    "domoticz_key": "MySkodaAPI",
    "description": "Škoda vehicle telemetry (battery, range, charging, doors, climate) into native Domoticz devices via the MySkoda Public API.",
    "repository": {
        "url": "https://github.com/janreimen/Domoticz-MySkodaAPI",
        "branch": "master"
    },
    "platforms": ["linux", "windows"],
    "delivery": {
        "preferred": "release_if_indexed",
        "git_supported": true,
        "release": {
            "provider": "github",
            "channel": "stable",
            "tag_pattern": "^v?[0-9]+(?:\\.[0-9]+){1,3}$",
            "artifact": "source_zip",
            "source_path": ".",
            "mutable_paths": []
        }
    }
}
```

Two fields worth double-checking before submitting: `branch` (set here to `master` - confirm that's the branch this plugin actually releases from), and `platforms` (set to both - the plugin has no Linux-specific dependencies, but this hasn't been explicitly verified on Windows; use `["linux"]` or an empty array instead if that matters to you).

## Security

See [`SECURITY.md`](SECURITY.md) for vulnerability reporting and secret-handling guidance.

## License

MIT License. See [`LICENSE`](LICENSE).

## Official API documentation

Škoda MySkoda Public API documentation:

https://public.api.connect.skoda-auto.cz/docs

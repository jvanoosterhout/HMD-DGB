# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [1.0.1] - pending

### Changed
- Require Python 3.11 or later and upgrade `ha-mqtt-discoverable` to 0.27.0.
- Document device `node_id`, the replacement `default_entity_id`, and the updated Home Assistant command-retain semantics.
- Republish remembered entity states without MQTT retain, matching ha-mqtt-discoverable's default state-publication behavior.

### Added
- Added AGENTS.md file for Github Copilot instructions.

### Fixed
- Improved the README by reading it entirely and making it match again with HMD-DGB code.
- Fixed mixed license usage.

## [1.0.0] - 2026-10-25

### Changed

- **Breaking:** every pin in `PinInfo` now requires a `unique_id` (`[a-z0-9_-]+`). Pins are registered, addressed in bindings and `state_initialization`, emitted in events, and persisted under `config/{name}/retained-actions/{unique_id}/` by this id instead of their GPIO number. Retained actions stored under the old GPIO-number topics are no longer used and can be removed from the broker.
- Configuration payloads with a `unique_id` that occurs more than once across `Devices` and `Pins` are rejected during structural validation.
- A pin whose `unique_id` already belongs to a created device or pin, or whose GPIO is already in use, is skipped with a warning (the same behavior as for devices).
- `PinKeeper` now finds pins through the `DGBContext` object registry; the separate `PinList` was removed. Sub-pins of an n-way output get the id `{unique_id}_{index}` and are no longer registered as separate objects.
- Pin loggers are now named `pin_{unique_id}`.

### Removed

- **Breaking:** removed the `value` field from `PinOut` and the `active_pin` field from `PinNWayOut`.
- Removed the legacy `ProcessPinUpdate` and `HasSameConfig` pin methods and the pin update path in `PinKeeper`.

### Fixed

- Fixed `PinOut.blink` without a blink time referencing the method instead of the configured `blink` time.
- Fixed creating an n-way output pin failing on an invalid `isinstance` check and on registering a non-existent `blink` operation.
- `PinNWayOut` now validates that `pin` is listed in `pin_list` and that `pin_list` contains no duplicate GPIO pins.
- Fixed the README startup-action example using `total_count` instead of `count_total`.

## [1.0.0b6] - 2026-10-22

### Fixed

- Fixed latest-release lookup for newer `ghapi` versions that return coroutine results, and cached the lookup so update cycles do not call GitHub every time.
- Fixed `direct_state_transition` being baked into `set_state`, which caused binder-driven state changes to also honor the `dst` flag and never take effect when it was `False`. `False` was only meant to suppress direct changes triggered by incoming MQTT messages, not by binder actions.
- Fixed valve `set_state` actions to accept named `state` commands and numeric `position` values, and to retain numeric MQTT positions as `position` for startup restoration.
- Fixed number `set_state` crashing on incoming MQTT commands, which arrive as strings while `set_value` requires a numeric value. The state is now coerced to `float`, and an unconvertible value is logged and rejected instead of raising a `TypeError` that terminated the MQTT network thread.
- Fixed Uptime Sensor not being set correctly the availability_topic and not being registered in DGB context as of which it was set unavailable when needed or not deleted at a hard restart.
- Fixed devices no longer responding to commands after an MQTT broker reconnect. With `clean_session=True` the broker drops all subscriptions on disconnect, and they were never renewed. All active subscriptions, including the Home Assistant entity command topics, are now tracked and restored on every (re)connect.
- Fixed the discovery config and last known state of Home Assistant entities not being republished after an MQTT broker reconnect. The service now notifies registered connected-listeners after each successful (re)connect, and `DeviceKeeper` republishes the config and `last_state` of every entity.

### Changed

- Redesigned runtime events with explicit `kind`, `name`, `value`, and `origin` fields; device commands, pin states, and timer events now use the unified event vocabulary.
- Renamed the startup lifecycle phases and renamed `StartupStateInitializer` to `StartupStateCoordinator`.
- Renamed the internal object registry from calls/functions to operations and clarified Binder terminology with run items, run handlers, and action items.
- Redesigned call arguments as `{ "name": ..., "value": ... }` entries, with object-form `$ref` references and named-state `set_state(**states)` operations.
- Renamed startup configuration keys from `preset_value` to `preset_action` and from `retain_state` to `persist_action`.
- Renamed the retained MQTT namespace from `config/{name}/retained-states/` to `config/{name}/retained-actions/`.
- Added structural validation for device, pin, binding, preset-action, and persist-action configuration before the create phase.
- Updated tests, examples, and documentation to use the new event, action, operation, startup, and retained-action terminology.

### Breaking

- Existing retained MQTT messages under `config/{name}/retained-states/` are not migrated automatically; publish them manually under `config/{name}/retained-actions/`.
- Existing configuration keys `preset_value` and `retain_state` must be renamed to `preset_action` and `persist_action`.
- Existing event consumers must use `value` instead of `payload`; `$m.payload` references must use `{"$ref": "m.value"}`.

## [1.0.0b5] - 2026-09-22

### Added

- Added a service-uptime sensor to the DGB service device.
- Added CI coverage for Python 3.13 and 3.14.
- Added a CI smoke test for the Durable Rules native extension.

### Changed

- Report node uptime in seconds using the Home Assistant duration device class.
- Install Durable Rules from a fixed upstream git commit that includes the Python 3.13 C-API compatibility fix while retaining package metadata version `2.0.28`.
- Document native build prerequisites for dependencies that need local compilation.

### Fixed

- Fixed CI installation on newer Python versions by installing native `lgpio` build dependencies before running `pip install`.

## [1.0.0b4] - 2026-08-30

### Fixed

- Fixed the published-release verification workflow by separating the repository checkout action from release-asset download commands.
- Fixed release-asset verification to import the installed wheel and source distribution instead of the checked-out source tree.

## [1.0.0b3] - 2026-08-30

### Fixed

- Fixed published-release asset verification by checking out the repository before downloading release artifacts.

## [1.0.0b2] - 2026-08-30

### Fixed

- Fixed package version generation so tagged builds report the clean release version instead of a development suffix.

## [1.0.0b1] - 2026-08-30

### Added

- Added prerelease and release helper scripts.
- Added GitHub Actions verification that installs the uploaded wheel and source distribution for published releases and prereleases.

### Changed

- Simplified legacy and dead code across pin, device, binding, and startup-state handling.
- Updated the Binder example and related documentation.

### Fixed

- Fixed retained-state handling for `PinOut`.
- Fixed hard restart behavior for system devices.
- Fixed startup-policy handling issues and related typos.

### Removed

- Removed obsolete `Tools` and `PinCount` modules and their tests.

## [1.0.0a3] - 2026-08-28

### Added

- Added `text`, `number`, and `select` Home Assistant entity support.
- Added configurable system sensor update rates.
- Added separate soft and hard restart controls for system devices.
- Added startup-state configuration with preset values and retained-state overrides.
- Added the `StartupPolicy` and `StartupStateInitializer` configuration interfaces.
- Added a dedicated MQTT startup-policy example and an installation helper.
- Added GitHub issue templates for bug reports and feature requests.

### Changed

- Reworked device, pin, and binding configuration around a unified context object registry.
- Standardized state-setting actions and startup-state arguments as `args: [{"state_name": ..., "state": ...}]`.
- Reworked retained-state publishing and startup application so retained state can override configured presets.
- Made configuration application lifecycle-aware, including ordered processing and gated binding dispatch while configuration is applied.
- Updated MQTT availability reporting to align with Home Assistant device discovery timing.
- Clarified documentation, installation, architecture, BCM GPIO terminology, and Binder action arguments.

### Fixed

- Prevented duplicate device, pin, and Durable Rules binding registrations.
- Fixed unique IDs for system and node devices with different configured names.
- Fixed `availability_topic` configuration for system and user-defined devices.
- Handled invalid JSON configuration with an exception and logging instead of an unhandled failure.
- Fixed action resolution after the `get_object` API change.
- Fixed `PinOut` behavior and refreshed MQTT examples.
- Corrected obsolete dependency references in the package and examples.

### Removed

- Removed the legacy `PinAPI` module and its examples.
- Replaced the `ActionArguments` module with `SetStateResolver`; consumers should use the new name.

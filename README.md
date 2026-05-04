<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=tiehfood&repository=ha-gavazzi-em540&category=integration">
    <img alt="Open in HACS" src="https://my.home-assistant.io/badges/hacs_repository.svg"/>
  </a>
</p>
<p align="center">
  <a href="https://github.com/tiehfood/ha-gavazzi-em540/releases/latest">
    <img alt="Latest release" src="https://img.shields.io/github/v/release/tiehfood/ha-gavazzi-em540?label=release"/>
  </a>
  <a href="https://www.home-assistant.io">
    <img alt="HA 2024.1+" src="https://img.shields.io/badge/HA-2024.1%2B-blue.svg"/>
  </a>
  <a href="https://github.com/tiehfood/ha-gavazzi-em540/actions/workflows/validate.yml">
    <img alt="Validate" src="https://github.com/tiehfood/ha-gavazzi-em540/actions/workflows/validate.yml/badge.svg"/>
  </a>
  <a href="LICENSE">
    <img alt="License" src="https://img.shields.io/github/license/tiehfood/ha-gavazzi-em540.svg"/>
  </a>
  <a href="https://www.buymeacoffee.com/tiehfood">
    <img alt="Buy Me A Coffee" src="https://raw.githubusercontent.com/pachadotdev/buymeacoffee-badges/main/bmc-orange.svg"/>
  </a>
</p>

# Carlo Gavazzi EM540

Home Assistant integration for the **Carlo Gavazzi EM540** three-phase energy meter over Modbus TCP. One device, all sensors attached natively — replaces hand-rolled `modbus:` YAML with a config-flow integration that owns its entities and survives restarts cleanly.

- Single batched poll per cycle, with automatic single-word reads for the registers the meter requires that way (firmware, active tariff, measuring system)
- Word-swap-aware decoding — the EM540 transmits multi-word values low-word first
- UI config flow with a connection probe against the firmware register
- **Reduced / full sensor set toggle** — pick ~25 essentials or the complete ~55-sensor set, switch any time from the integration's *Configure* dialog
- Live `sw_version` on the device card, derived from the meter's firmware register on every poll
- Compatible with both modern (`device_id=`) and legacy (`slave=`) pymodbus, autodetected at runtime

## Sensor sets

### Reduced (~25)

Currents L1-3 · active power L1-3 + system · active power demand sys + max · frequency (low + high res) · energy imported total / partial / L1-3 / tariff 1 / tariff 2 · run-hour meter / kWh (-) / life counter · active tariff (raw + named) · firmware (raw + decoded `X.Y.Z`)

### Full (~55)

Reduced set plus phase-to-neutral and phase-to-phase voltages, system voltages, apparent and reactive power per phase + sys, power factor L1-3 + sys, phase sequence, reactive energy totals, exported energy total, all six high-resolution INT64 Wh totals, and the measuring-system mode (3Pn / 3P / 2P).

The complete register map and scaling lives in [`custom_components/em540/const.py`](custom_components/em540/const.py) and follows the EM540 Modbus protocol manual (Tables 4.1, 4.3, 4.6).

## Installation

### HACS

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tiehfood&repository=ha-gavazzi-em540&category=integration)

Or manually: HACS → ⋮ → Custom repositories → add `https://github.com/tiehfood/ha-gavazzi-em540` as **Integration** → install → restart Home Assistant.

### Manual

Copy `custom_components/em540/` into your HA config (final path: `<config>/custom_components/em540/`) and restart.

### Adding the meter

**Settings → Devices & services → Add Integration → Carlo Gavazzi EM540.** Fill in host, port, slave/unit ID, polling interval, and whether you want the reduced sensor set.

## Configuration

| Field                | Default               | Notes                                            |
|----------------------|-----------------------|--------------------------------------------------|
| Name                 | `Carlo Gavazzi EM540` | Device card title                                |
| Host                 | —                     | IP / hostname of the meter or Modbus-TCP gateway |
| Port                 | `502`                 | Modbus TCP port                                  |
| Slave / unit ID      | `1`                   | Modbus unit ID                                   |
| Polling interval (s) | `10`                  |                                                  |
| Reduced sensor set   | `off`                 | See *Sensor sets* above                          |

Polling interval and the reduced-set toggle can be changed later from the integration's **Configure** dialog without re-adding the meter.

## Modbus source

Anything that fronts the EM540 over Modbus TCP works:

- The meter's built-in Modbus TCP, on units that ship with it
- Any RS-485 ↔ Modbus-TCP gateway connected to the meter's RS-485 bus
  (USR-TCP, Waveshare, ESPHome `modbus_proxy`, etc.)

The integration polls register `0x0302` (firmware version) once during the config flow as a connectivity probe — if that round-trip fails, configuration is rejected before any device is created.

## Compatibility

- Home Assistant 2024.1+
- pymodbus 3.6+ — uses the `device_id=` kwarg with automatic fallback to the legacy `slave=` API for older releases

## Troubleshooting

**"Cannot connect to the meter."** — Check host, port, and that Modbus TCP is enabled on the meter or gateway. Some gateways require the slave/unit ID to be configured on their side as well.

**"Connected, but no response when reading the firmware register."** — TCP works but the slave/unit ID is wrong. The default is `1`; gateways sometimes remap it.

**Some sensors stay `unknown`.** — A handful of registers (firmware, active tariff, measuring system) must be read one word at a time per the protocol manual; the integration already does this. If those specifically stay unknown, enable debug logs and open an issue:

```yaml
logger:
  logs:
    custom_components.em540: debug
```

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

This project is independent and not affiliated with, endorsed by, or supported by CARLO GAVAZZI Holding AG or any Carlo Gavazzi Group company. *Carlo Gavazzi*, *EM540*, and *Dupline* are trademarks of their respective owners and are used here for identification only.

The brand icon at `custom_components/em540/brand/` is the property of the Carlo Gavazzi Group and is bundled here so Home Assistant can render the manufacturer logo on the device card. If a Carlo Gavazzi representative would like it removed or replaced, open an issue.

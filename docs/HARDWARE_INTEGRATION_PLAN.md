# Future Hardware Integration Plan (ESP32 & SensorAdapterProtocol)

> **Safety Notice:** Phase 6 implements a **software-mocked** adapter (`MockESP32Adapter`) only. Do **not** connect an ESP32 directly to 230 V AC mains circuits without certified isolation (ZMPT101B/ACS712 or PZEM-004T modules, opto-isolated relays, fuses, and qualified electrical supervision).

## 1. Software Adapter Architecture

`MockESP32Adapter` in `src/smart_hotel_energy/iot/esp32_mock.py` implements `SensorAdapterProtocol` (`interfaces.py`). A future physical adapter (e.g., `ESP32SerialAdapter` or `ESP32MQTTAdapter`) implements the exact same `read_latest()` contract and outputs `ElectricalReading` objects with `is_simulated=False` and `source="esp32_mqtt"` (or `"esp32_serial"`).

## 2. Documented Telemetry JSON Schema

```json
{
  "device_id": "esp32_room_node_01",
  "room_id": "room_101",
  "appliance_id": "room_101_ac_1",
  "timestamp": "2026-01-01T12:00:00",
  "supply_type": "AC",
  "voltage_v": 230.0,
  "current_a": 6.5,
  "power_factor": 0.85,
  "real_power_w": 1270.75,
  "energy_kwh": 0.0,
  "occupancy": true,
  "source": "mock_esp32_json_generator",
  "is_simulated": true
}
```

## 3. Validation Guarantees

`MockESP32Adapter.ingest_payloads()` enforces:
- Required field presence and finite non-negative numeric checks (`NaN`/`inf` rejected)
- Known `device_id`, `room_id`, and `appliance_id` verification
- Duplicate timestamp rejection (`duplicate_count`)
- Out-of-order timestamp rejection
- Stale reading rejection (`max_stale_seconds`)
- Explicit `ConnectionError` on simulated link loss and clean recovery when reconnected.

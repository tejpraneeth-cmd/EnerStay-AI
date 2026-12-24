# Future Hardware Integration Architecture (Conceptual — Not Yet Connected)

> **Important Notice:** Physical hardware connectivity is **not implemented** in this software prototype. All telemetry in the current application is software-simulated. Never connect an ESP32, RC522, or INA219 directly to 230 V AC mains.

---

## 1. Proposed Room Controller Architecture (ESP32)

```
+-------------------------------------------------------------------+
|  Hotel Room Low-Voltage Prototype Controller (ESP32-S3 / ESP32)   |
|  - RC522 RFID Module (SPI, 3.3 V) — Keycard holder detection      |
|  - mmWave Presence Sensor (UART/GPIO, 3.3–5 V) — Micro-motion     |
|  - Magnetic Door Contact (GPIO Pull-up, 3.3 V) — Door open/close  |
|  - INA219 DC Sensor (I2C, 3.3–5 V) — Low-voltage DC bench demo    |
|  - 12 V DC LED & Fan Bench Loads (via MOSFET/Relay driver)        |
+---------------------------------+---------------------------------+
                                  | HTTPS + mTLS / Bearer Device Token
+---------------------------------v---------------------------------+
|  EnerStay AI Backend (FastAPI Telemetry & Command Gateway)        |
|  - Device Registration & Room Assignment Registry                 |
|  - Sequence & Stale-Timestamp Guard (monotonically increasing)    |
|  - Local Simulation / Hybrid / Hardware Source Separation         |
|  - Command Queue with Reported-State & Ack Reconciliation         |
+-------------------------------------------------------------------+
```

## 2. Sensor & Measurement Notes

- **RC522 RFID Prototype Limitations:** 13.56 MHz MIFARE RC522 modules detect card presence only (not human occupancy) and are suitable only for educational bench demos; commercial hotels use certified PMS/door-lock integrations.
- **mmWave Presence Sensing:** Detects stationary/sleeping guests better than PIR alone, but single-sensor dropouts or stale packets must map to `UNCERTAIN` rather than triggering disruptive HVAC/lighting shutdown.
- **Magnetic Door Sensing:** Provides entry/exit transition context; an open door with `CLEAR` presence resolves to `UNCERTAIN`.
- **INA219 DC Energy Measurement:** Measures bus voltage (`0–26 V DC`), shunt current, and DC power for low-voltage 12 V DC fan/LED bench demonstrations only. **Never** wire INA219 or ESP32 directly to 230 V AC mains; commercial AC monitoring requires certified isolated CT/VT energy meters (e.g., Modbus/RS-485 meters) installed by licensed electricians.

## 3. Proposed Future Authenticated Telemetry & Command Contracts

*Conceptual interfaces for future hardware integration:*

- `POST /api/v1/hardware/register` — Registers `device_id`, `room_id`, `firmware_version`, and public key / provisioned device token.
- `POST /api/v1/hardware/telemetry` (`Authorization: Bearer <device_token>`) — Accepts `{ device_id, room_id, seq_no, measured_at_utc, data_source: "HARDWARE", rfid_card_status, door_status, presence_status, dc_voltage_v, dc_current_a, dc_power_w }`. Rejects out-of-order `seq_no` or stale timestamps (`>60 s` old -> marks sensor `STALE`).
- `POST /api/v1/hardware/commands/{device_id}/ack` — Reports `{ command_id, commanded_state, actual_reported_state, ack_timestamp_utc }`.

## 4. Fail-Safe, Electrical Safety & Acceptance Testing

- **Local Fail-Safe:** During Wi-Fi/backend outage, the ESP32 must maintain safe local defaults (never drop essential lighting or occupied cooling solely on network loss) and buffer unsent readings.
- **Independent Certified Protection:** Software automation must never replace certified MCBs, RCCBs/RCBOs, surge protection devices (SPDs), or hardware thermal/overcurrent cutouts.
- **Hardware Acceptance Tests (Future):** Bench verification of 3.3 V isolation, stale-packet `UNCERTAIN` fallback, network-loss fail-safe, command-ack round-trip, and certified electrician sign-off before any field pilot.

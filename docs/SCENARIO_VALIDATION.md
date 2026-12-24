# EnerStay AI — Comprehensive Scenario Validation Report

All scenarios below are verified by automated tests in `tests/` (including `tests/test_phase8_operational_scenarios.py`).

## 1. Guest, Stay & Multi-Sensor Occupancy Scenarios

| Scenario | Verified Behaviour | Test Reference |
|---|---|---|
| Check-in without entering | `stay_status=CHECKED_IN` keeps `physical_status=VACANT` until presence arrives | `test_checkin_without_entering_and_normal_arrival_return` |
| Normal arrival & return before delay | Arrival marks `OCCUPIED`; return before `vacancy_delay_seconds` avoids shutoff | `test_checkin_without_entering_and_normal_arrival_return` |
| Card removed while occupant remains | Presence `DETECTED` keeps `OCCUPIED`; AC/lights stay `NORMAL` | `test_card_removed_while_occupant_remains_and_spare_card_in_empty_room` |
| Spare card left in empty room | Door `CLOSED` + presence `CLEAR` confirms `VACANT`; vacancy delay triggers `AUTO_OFF_UNOCCUPIED` | `test_card_removed_while_occupant_remains_and_spare_card_in_empty_room` |
| Check-out while presence detected | Conflicting signals yield `UNCERTAIN` (`OCCUPANCY_UNCERTAIN_HOLD`); no disruptive shutoff | `test_checkout_with_presence_detected_housekeeping_maintenance_and_stale_sensor` |
| Housekeeping & Maintenance modes | Housekeeping allows staff presence then saves on exit; maintenance saves when vacant | `test_checkout_with_presence_detected_housekeeping_maintenance_and_stale_sensor` |
| Stale / unavailable sensor evidence | `STALE` / `UNAVAILABLE` yields `UNCERTAIN`; `is_vacant_beyond_delay` stays `False` | `test_checkout_with_presence_detected_housekeeping_maintenance_and_stale_sensor` |

## 2. Electrical Protection & Control Scenarios

- **AC & DC Calculations:** Single-phase AC (`P = V * I * PF`) and DC (`P = V * I`, PF = `None`) verified in `test_electrical.py` and `test_simulator.py`.
- **Overvoltage, Undervoltage, Overcurrent & Combined Faults:** Verified protective shutoff (`Priority 1`) overrides both `is_essential=True` and `manual_override=True` in `test_electrical_faults_simultaneous_essential_override_and_ac_restart`.
- **Recovery & AC Restart Interlock:** `recovery_delay_seconds=120` and `min_ac_restart_seconds=180` block premature restart in `test_electrical_faults_simultaneous_essential_override_and_ac_restart`.

## 3. Data Integrity, API, AI & Financial Scenarios

- **NaN / Inf / Bool Rejection:** Verified `ValueError` in `test_data_integrity_ml_fallback_and_savings_edge_cases`.
- **Zero Baseline & Negative Savings:** Handled cleanly without division-by-zero in `test_data_integrity_ml_fallback_and_savings_edge_cases`.
- **100-Room Scalability & Reset:** 102-zone hotel (`100` guest rooms + Conference + Reception) steps and resets cleanly.
- **API Operational Endpoint & Validation:** `POST /api/rooms/room_101/operational` updates fused state (`200`), invalid enum returns `422`.

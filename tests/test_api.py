"""API tests for the EnerStay AI FastAPI communication layer."""

from fastapi.testclient import TestClient

from smart_hotel_energy.api.main import app, service


def test_api_health_and_initial_telemetry_consistency() -> None:
    with TestClient(app) as client:
        service.control("reset")

        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"
        assert h.json()["is_simulated"] is True

        # Built production frontend served at root when frontend/dist exists
        root_res = client.get("/")
        assert root_res.status_code == 200
        assert "EnerStay AI" in root_res.text

        s0 = client.get("/api/state").json()
        assert s0["runtime"]["step_count"] == 0
        first_ac = s0["rooms"][0]["appliances"][0]
        assert first_ac["has_measurement"] is False
        assert first_ac["voltage_v"] is None
        assert first_ac["current_a"] is None
        assert first_ac["real_power_w"] is None
        assert first_ac["rated_power_w"] > 0

        # Step once -> live measurements populated consistently
        s1 = client.post("/api/simulation/control", json={"action": "step"}).json()
        assert s1["runtime"]["step_count"] == 1
        ac_after = s1["rooms"][0]["appliances"][0]
        assert ac_after["has_measurement"] is True
        assert ac_after["voltage_v"] is not None
        assert ac_after["real_power_w"] > 0

        # Repeated polling must NOT advance simulation time or duplicate energy
        p1 = client.get("/api/state").json()
        p2 = client.get("/api/state").json()
        assert p1["runtime"]["step_count"] == 1
        assert p2["runtime"]["step_count"] == 1
        assert p1["overview"]["total_energy_kwh"] == p2["overview"]["total_energy_kwh"]

        # Start, pause, resume, reset
        assert client.post("/api/simulation/control", json={"action": "start"}).json()["runtime"]["status"] == "RUNNING"
        assert client.post("/api/simulation/control", json={"action": "pause"}).json()["runtime"]["status"] == "PAUSED"
        assert client.post("/api/simulation/control", json={"action": "resume"}).json()["runtime"]["status"] == "RUNNING"
        assert client.post("/api/simulation/control", json={"action": "reset"}).json()["runtime"]["step_count"] == 0


def test_api_room_occupancy_fault_protection_savings_and_reports() -> None:
    with TestClient(app) as client:
        service.control("reset")

        # Unknown room returns 404
        assert client.post("/api/rooms/unknown_999/occupancy", json={"occupied": False}).status_code == 404

        # Invalid config returns 422
        bad_cfg = client.post(
            "/api/simulation/config",
            json={
                "use_default_hotel": False,
                "num_guest_rooms": 500,
                "sampling_interval_seconds": 60,
                "simulation_speed": 1.0,
                "tariff_inr_per_kwh": -5.0,
                "enable_automation": True,
            },
        )
        assert bad_cfg.status_code == 422

        # Inject overvoltage on room_101_ac_1 -> deterministic shutoff
        inj = client.post(
            "/api/scenarios/inject",
            json={
                "room_id": "room_101",
                "appliance_id": "room_101_ac_1",
                "scenario": "OVERVOLTAGE",
                "duration_steps": 2,
            },
        )
        assert inj.status_code == 200
        assert inj.json()["overview"]["active_faults"] >= 1

        # Manual turn-on immediately after fault must be blocked by interlock/delay
        ctrl = client.post(
            "/api/rooms/room_101/appliances/room_101_ac_1/control",
            json={"turn_on": True},
        ).json()
        assert ctrl["accepted"] is False

        # Savings comparison & monthly projection
        sav = client.post("/api/savings/compare", json={"duration_minutes": 20}).json()
        assert sav["savings"]["comparison"]["baseline_energy_kwh"] >= sav["savings"]["comparison"]["managed_energy_kwh"]

        proj = client.post(
            "/api/savings/project",
            json={
                "num_rooms": 100,
                "avoided_power_w_per_room": 700.0,
                "hours_per_day": 4.0,
                "days_per_month": 30,
                "tariff_inr_per_kwh": 9.0,
            },
        )
        assert proj.status_code == 200
        assert proj.json()["daily_energy_avoided_kwh"] == 280.0
        assert proj.json()["monthly_energy_avoided_kwh"] == 8400.0
        assert proj.json()["monthly_cost_avoided_inr"] == 75600.0

        # Report exports
        for rtype in ("readings", "energy", "faults", "events", "savings"):
            rep = client.get(f"/api/reports/{rtype}")
            assert rep.status_code == 200
            assert "text/csv" in rep.headers["content-type"]
        assert client.get("/api/reports/invalid_type").status_code == 404


def test_api_compatible_ml_warmup_flow() -> None:
    with TestClient(app) as client:
        # Configure 20 guest rooms @ 900s (matches trained 22-room model)
        cfg_res = client.post(
            "/api/simulation/config",
            json={
                "use_default_hotel": False,
                "num_guest_rooms": 20,
                "sampling_interval_seconds": 900,
                "simulation_speed": 1.0,
                "tariff_inr_per_kwh": 9.0,
                "enable_automation": True,
            },
        )
        assert cfg_res.status_code == 200
        assert cfg_res.json()["overview"]["forecast_compatible"] is True

        warm = client.post("/api/simulation/warmup", json={"steps": 20})
        assert warm.status_code == 200
        assert warm.json()["runtime"]["step_count"] == 20
        assert warm.json()["overview"]["next_1h_forecast_kwh"] is not None
        assert warm.json()["overview"]["next_1h_forecast_kwh"] >= 0.0

        # Reset back to default
        service.update_config(True, 3, 60, 1.0, 9.0, True)

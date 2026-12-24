"""Tests for public-demo per-visitor session isolation, resource caps, and shared ML caching."""

from fastapi.testclient import TestClient
import pytest

import smart_hotel_energy.api.main as api_main
from smart_hotel_energy.api.session_manager import PublicDemoConfig, SessionManager
from smart_hotel_energy.ml.persistence import load_model_bundle


@pytest.fixture()
def public_demo_env(monkeypatch: pytest.MonkeyPatch):
    cfg = PublicDemoConfig(
        enabled=True,
        max_sessions=2,
        session_ttl_seconds=120,
        max_guest_rooms=20,
        max_history_records=1000,
        max_compare_minutes=240,
        max_warmup_steps=30,
        rate_limit_per_10s=50,
        heavy_limit_per_10s=2,
    )
    mgr = SessionManager(cfg)
    monkeypatch.setattr(api_main, "session_manager", mgr)
    monkeypatch.setattr(api_main, "service", mgr.default_service)
    return mgr


def test_two_visitors_have_isolated_simulation_state(public_demo_env: SessionManager) -> None:
    with TestClient(api_main.app) as client_a, TestClient(api_main.app) as client_b:
        # Both visitors initialize sessions
        r_a0 = client_a.get("/api/state", headers={"X-Forwarded-Proto": "https"})
        r_b0 = client_b.get("/api/state")
        assert r_a0.status_code == 200
        assert r_b0.status_code == 200
        set_cookie_a = r_a0.headers.get("set-cookie", "")
        assert "enerstay_session=" in set_cookie_a
        assert "HttpOnly" in set_cookie_a
        assert "Secure" in set_cookie_a

        # Visitor A mutates state: starts simulation, steps, checks out room_101, injects fault
        client_a.post("/api/simulation/control", json={"action": "start"})
        client_a.post("/api/rooms/room_101/occupancy", json={"occupied": False})
        client_a.post(
            "/api/scenarios/inject",
            json={"room_id": "room_101", "appliance_id": None, "scenario": "OVERVOLTAGE", "duration_steps": 2},
        )
        snap_a = client_a.post("/api/simulation/control", json={"action": "step"}).json()
        assert snap_a["runtime"]["step_count"] >= 2
        r101_a = next(r for r in snap_a["rooms"] if r["room_id"] == "room_101")
        assert r101_a["is_occupied"] is False
        assert r101_a["electrical_fault_count"] > 0

        # Visitor B must remain completely unaffected
        snap_b = client_b.get("/api/state").json()
        assert snap_b["runtime"]["status"] == "IDLE"
        assert snap_b["runtime"]["step_count"] == 0
        r101_b = next(r for r in snap_b["rooms"] if r["room_id"] == "room_101")
        assert r101_b["is_occupied"] is True
        assert r101_b["electrical_fault_count"] == 0


def test_session_lru_eviction_and_ttl_expiration(
    public_demo_env: SessionManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_now = [1000.0]
    monkeypatch.setattr("smart_hotel_energy.api.session_manager.time.monotonic", lambda: fake_now[0])

    with TestClient(api_main.app) as c1, TestClient(api_main.app) as c2, TestClient(api_main.app) as c3:
        c1.get("/api/state")
        c2.get("/api/state")
        assert public_demo_env.active_session_count == 2

        # Third visitor evicts oldest (LRU) session, keeping count bounded at max_sessions=2
        c3.get("/api/state")
        assert public_demo_env.active_session_count == 2

        # Advance time beyond TTL (120s) -> expired sessions pruned on next tick
        fake_now[0] += 130.0
        public_demo_env.tick_all_running()
        assert public_demo_env.active_session_count == 0


def test_public_demo_resource_caps_and_rate_limits(public_demo_env: SessionManager) -> None:
    with TestClient(api_main.app) as client:
        client.get("/api/state")

        # Hotel size > 20 guest rooms blocked in public demo mode
        bad_cfg = client.post(
            "/api/simulation/config",
            json={
                "use_default_hotel": False,
                "num_guest_rooms": 50,
                "sampling_interval_seconds": 900,
                "simulation_speed": 1.0,
                "tariff_inr_per_kwh": 9.0,
                "enable_automation": True,
            },
        )
        assert bad_cfg.status_code == 400

        # Warmup > 30 steps blocked
        bad_warm = client.post("/api/simulation/warmup", json={"steps": 40})
        assert bad_warm.status_code == 400

        # Savings compare > 240 min blocked
        bad_cmp = client.post("/api/savings/compare", json={"duration_minutes": 480})
        assert bad_cmp.status_code == 400

        # Heavy endpoint rate limit (heavy_limit_per_10s = 2) verified on a fresh session
    with TestClient(api_main.app) as client2:
        client2.get("/api/state")
        assert client2.post("/api/savings/compare", json={"duration_minutes": 30}).status_code == 200
        assert client2.post("/api/savings/compare", json={"duration_minutes": 30}).status_code == 200
        assert client2.post("/api/savings/compare", json={"duration_minutes": 30}).status_code == 429


def test_shared_immutable_ml_bundle_cache() -> None:
    b1 = load_model_bundle("artifacts/hotel_ml_bundle.joblib")
    b2 = load_model_bundle("artifacts/hotel_ml_bundle.joblib")
    assert b1 is not None
    assert b1 is b2

"""FastAPI application for EnerStay AI — Hotel Energy Intelligence."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .runtime_service import RuntimeService
from .schemas import (
    ApplianceControlRequest,
    FaultInjectionRequest,
    OccupancyRequest,
    OverrideRequest,
    PredefinedScenarioRequest,
    RoomOperationalRequest,
    SavingsCompareRequest,
    SavingsProjectionRequest,
    SimulationConfigRequest,
    SimulationControlRequest,
    WarmupRequest,
)
from .session_manager import SessionManager

session_manager = SessionManager()
service = session_manager.default_service


def _get_service(request: Request, response: Response) -> RuntimeService:
    return session_manager.get_service(request, response, heavy=False)


def _get_service_heavy(request: Request, response: Response) -> RuntimeService:
    return session_manager.get_service(request, response, heavy=True)


async def _simulation_loop() -> None:
    """Controlled server-side simulation ticker preventing duplicate frontend ticks."""
    while True:
        await asyncio.sleep(2.0)
        session_manager.tick_all_running()


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_simulation_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(
    title="EnerStay AI — Hotel Energy Intelligence API",
    version="0.7.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error in simulation service."},
    )


@app.get("/api/health")
def health() -> dict:
    snap = service.get_snapshot()
    return {
        "status": "ok",
        "sim_status": snap["runtime"]["status"],
        "sim_clock": snap["runtime"]["sim_clock"],
        "is_simulated": True,
        "public_demo": session_manager.config.enabled,
        "active_sessions": session_manager.active_session_count,
    }


@app.get("/api/state")
def get_state(svc: RuntimeService = Depends(_get_service)) -> dict:
    return svc.get_snapshot()


@app.post("/api/simulation/control")
def control_simulation(
    req: SimulationControlRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    return svc.control(req.action)


@app.post("/api/simulation/warmup")
def warmup_simulation(
    req: WarmupRequest,
    svc: RuntimeService = Depends(_get_service_heavy),
) -> dict:
    steps = req.steps
    if session_manager.config.enabled and steps > session_manager.config.max_warmup_steps:
        raise HTTPException(
            status_code=400,
            detail=f"Public demo limits warm-up to {session_manager.config.max_warmup_steps} steps.",
        )
    return svc.preload_warmup(steps)


@app.post("/api/simulation/config")
def configure_simulation(
    req: SimulationConfigRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    if session_manager.config.enabled and not req.use_default_hotel:
        if req.num_guest_rooms > session_manager.config.max_guest_rooms:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Public demo limits hotel size to {session_manager.config.max_guest_rooms} "
                    "guest rooms to preserve server stability."
                ),
            )
    try:
        return svc.update_config(
            use_default_hotel=req.use_default_hotel,
            num_guest_rooms=req.num_guest_rooms,
            sampling_interval_seconds=req.sampling_interval_seconds,
            simulation_speed=req.simulation_speed,
            tariff_inr_per_kwh=req.tariff_inr_per_kwh,
            enable_automation=req.enable_automation,
            vacancy_delay_seconds=req.vacancy_delay_seconds,
            recovery_delay_seconds=req.recovery_delay_seconds,
            min_ac_restart_seconds=req.min_ac_restart_seconds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/rooms/{room_id}/occupancy")
def set_room_occupancy(
    room_id: str,
    req: OccupancyRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    try:
        return svc.set_occupancy(room_id, req.occupied)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/rooms/{room_id}/operational")
def set_room_operational(
    room_id: str,
    req: RoomOperationalRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    try:
        return svc.set_room_operational(
            room_id=room_id,
            stay_status=req.stay_status,
            rfid_card_status=req.rfid_card_status,
            door_status=req.door_status,
            presence_status=req.presence_status,
            operational_mode=req.operational_mode,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/rooms/{room_id}/override")
def set_room_override(
    room_id: str,
    req: OverrideRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    try:
        return svc.set_override(room_id, req.manual_override)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/rooms/{room_id}/appliances/{appliance_id}/control")
def control_appliance(
    room_id: str,
    appliance_id: str,
    req: ApplianceControlRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    try:
        return svc.control_appliance(room_id, appliance_id, req.turn_on)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/scenarios/inject")
def inject_fault(
    req: FaultInjectionRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    try:
        return svc.inject_fault(
            req.room_id, req.appliance_id, req.scenario, req.duration_steps
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/scenarios/predefined")
def run_predefined(
    req: PredefinedScenarioRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    return svc.apply_predefined(req.scenario)


@app.post("/api/scenarios/recover")
def recover_faults(svc: RuntimeService = Depends(_get_service)) -> dict:
    return svc.recover_faults()


@app.post("/api/savings/compare")
def compare_savings(
    req: SavingsCompareRequest,
    svc: RuntimeService = Depends(_get_service_heavy),
) -> dict:
    if (
        session_manager.config.enabled
        and req.duration_minutes > session_manager.config.max_compare_minutes
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Public demo limits savings comparison duration to "
                f"{session_manager.config.max_compare_minutes} minutes."
            ),
        )
    return svc.run_savings_comparison(req.duration_minutes)


@app.post("/api/savings/project")
def project_savings(
    req: SavingsProjectionRequest,
    svc: RuntimeService = Depends(_get_service),
) -> dict:
    try:
        return svc.project_monthly_savings(
            num_rooms=req.num_rooms,
            avoided_power_w_per_room=req.avoided_power_w_per_room,
            hours_per_day=req.hours_per_day,
            days_per_month=req.days_per_month,
            tariff_inr_per_kwh=req.tariff_inr_per_kwh,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/reports/{report_type}")
def download_report(
    report_type: str,
    svc: RuntimeService = Depends(_get_service),
) -> Response:
    try:
        csv_text, filename = svc.export_report_csv(report_type)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


_FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if _FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")

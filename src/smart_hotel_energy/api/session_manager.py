"""Thread-safe, bounded per-visitor session manager for public cloud demo mode."""

from collections import OrderedDict, deque
from dataclasses import dataclass
import gc
import os
import secrets
import threading
import time

from fastapi import HTTPException, Request, Response

from smart_hotel_energy.runtime import RuntimeConfig, RuntimeStatus

from .runtime_service import RuntimeService

SESSION_COOKIE_NAME = "enerstay_session"


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class PublicDemoConfig:
    """Configuration controlling public-demo session isolation and resource caps."""

    enabled: bool = False
    max_sessions: int = 8
    session_ttl_seconds: int = 900
    max_guest_rooms: int = 20
    max_history_records: int = 1000
    max_compare_minutes: int = 240
    max_warmup_steps: int = 30
    rate_limit_per_10s: int = 80
    heavy_limit_per_10s: int = 3

    @classmethod
    def from_env(cls) -> "PublicDemoConfig":
        return cls(
            enabled=_env_bool("ENERSTAY_PUBLIC_DEMO", False),
            max_sessions=max(1, int(os.environ.get("ENERSTAY_MAX_SESSIONS", "8"))),
            session_ttl_seconds=max(60, int(os.environ.get("ENERSTAY_SESSION_TTL_SECONDS", "900"))),
            max_guest_rooms=max(1, int(os.environ.get("ENERSTAY_MAX_GUEST_ROOMS", "20"))),
            max_history_records=max(100, int(os.environ.get("ENERSTAY_MAX_HISTORY_RECORDS", "1000"))),
            max_compare_minutes=max(10, int(os.environ.get("ENERSTAY_MAX_COMPARE_MINUTES", "240"))),
            max_warmup_steps=max(1, int(os.environ.get("ENERSTAY_MAX_WARMUP_STEPS", "30"))),
            rate_limit_per_10s=max(10, int(os.environ.get("ENERSTAY_RATE_LIMIT_PER_10S", "80"))),
            heavy_limit_per_10s=max(1, int(os.environ.get("ENERSTAY_HEAVY_LIMIT_PER_10S", "3"))),
        )


@dataclass
class _SessionEntry:
    service: RuntimeService
    last_accessed: float
    request_times: deque[float]
    heavy_times: deque[float]


class SessionManager:
    """Manages isolated RuntimeService instances in public-demo mode, or one shared instance locally."""

    def __init__(self, config: PublicDemoConfig | None = None) -> None:
        self.config = config or PublicDemoConfig.from_env()
        self._lock = threading.RLock()
        self.default_service = RuntimeService()
        self._sessions: OrderedDict[str, _SessionEntry] = OrderedDict()

    def _prune_expired_locked(self, now: float) -> int:
        expired_keys = [
            sid
            for sid, entry in self._sessions.items()
            if (now - entry.last_accessed) >= self.config.session_ttl_seconds
        ]
        for sid in expired_keys:
            self._sessions.pop(sid, None)
        if expired_keys:
            gc.collect()
        return len(expired_keys)

    def _check_rate_limit(self, entry: _SessionEntry, now: float, heavy: bool) -> None:
        cutoff = now - 10.0
        while entry.request_times and entry.request_times[0] < cutoff:
            entry.request_times.popleft()
        if len(entry.request_times) >= self.config.rate_limit_per_10s:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded for public demo session. Please wait a few seconds.",
            )
        entry.request_times.append(now)

        if heavy:
            while entry.heavy_times and entry.heavy_times[0] < cutoff:
                entry.heavy_times.popleft()
            if len(entry.heavy_times) >= self.config.heavy_limit_per_10s:
                raise HTTPException(
                    status_code=429,
                    detail="Heavy computation rate limit exceeded for public demo session.",
                )
            entry.heavy_times.append(now)

    def get_service(
        self,
        request: Request,
        response: Response,
        heavy: bool = False,
    ) -> RuntimeService:
        """Return the visitor's isolated RuntimeService (or shared local service when public demo is off)."""
        if not self.config.enabled:
            return self.default_service

        now = time.monotonic()
        with self._lock:
            self._prune_expired_locked(now)
            sid = request.cookies.get(SESSION_COOKIE_NAME)
            entry = self._sessions.get(sid) if sid else None

            if entry is None:
                while len(self._sessions) >= self.config.max_sessions:
                    self._sessions.popitem(last=False)
                    gc.collect()
                sid = secrets.token_urlsafe(24)
                rt_cfg = RuntimeConfig(max_history_records=self.config.max_history_records)
                entry = _SessionEntry(
                    service=RuntimeService(rt_cfg),
                    last_accessed=now,
                    request_times=deque(),
                    heavy_times=deque(),
                )
                self._sessions[sid] = entry
                is_https = (
                    request.url.scheme == "https"
                    or request.headers.get("x-forwarded-proto", "").lower() == "https"
                )
                response.set_cookie(
                    key=SESSION_COOKIE_NAME,
                    value=sid,
                    httponly=True,
                    samesite="lax",
                    secure=is_https,
                    max_age=self.config.session_ttl_seconds,
                    path="/",
                )
            else:
                self._sessions.move_to_end(sid)
                entry.last_accessed = now

            self._check_rate_limit(entry, now, heavy=heavy)
            return entry.service

    def tick_all_running(self) -> None:
        if not self.config.enabled:
            self.default_service.tick_if_running()
            return
        now = time.monotonic()
        with self._lock:
            self._prune_expired_locked(now)
            entries = list(self._sessions.values())
        for entry in entries:
            if entry.service.runtime.status == RuntimeStatus.RUNNING:
                entry.service.tick_if_running()

    @property
    def active_session_count(self) -> int:
        with self._lock:
            return len(self._sessions) if self.config.enabled else 1

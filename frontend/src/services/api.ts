import type { HotelStateSnapshot, MonthlyProjection } from "../types/simulation";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getState: () => request<HotelStateSnapshot>("/state"),
  controlSimulation: (action: "start" | "pause" | "resume" | "stop" | "reset" | "step") =>
    request<HotelStateSnapshot>("/simulation/control", {
      method: "POST",
      body: JSON.stringify({ action }),
    }),
  warmupSimulation: (steps = 20) =>
    request<HotelStateSnapshot>("/simulation/warmup", {
      method: "POST",
      body: JSON.stringify({ steps }),
    }),
  configureSimulation: (payload: {
    use_default_hotel: boolean;
    num_guest_rooms: number;
    sampling_interval_seconds: number;
    simulation_speed: number;
    tariff_inr_per_kwh: number;
    enable_automation: boolean;
    vacancy_delay_seconds?: number;
    recovery_delay_seconds?: number;
    min_ac_restart_seconds?: number;
  }) =>
    request<HotelStateSnapshot>("/simulation/config", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  setOccupancy: (roomId: string, occupied: boolean) =>
    request<HotelStateSnapshot>(`/rooms/${encodeURIComponent(roomId)}/occupancy`, {
      method: "POST",
      body: JSON.stringify({ occupied }),
    }),
  setRoomOperational: (
    roomId: string,
    payload: {
      stay_status?: "CHECKED_IN" | "CHECKED_OUT";
      rfid_card_status?: "INSERTED" | "REMOVED";
      door_status?: "CLOSED" | "OPEN";
      presence_status?: "DETECTED" | "CLEAR" | "STALE" | "UNAVAILABLE";
      operational_mode?: "NORMAL" | "HOUSEKEEPING" | "MAINTENANCE";
    }
  ) =>
    request<HotelStateSnapshot>(`/rooms/${encodeURIComponent(roomId)}/operational`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  setOverride: (roomId: string, manual_override: boolean) =>
    request<HotelStateSnapshot>(`/rooms/${encodeURIComponent(roomId)}/override`, {
      method: "POST",
      body: JSON.stringify({ manual_override }),
    }),
  controlAppliance: (roomId: string, applianceId: string, turn_on: boolean) =>
    request<{ accepted: boolean; reason: string; state: HotelStateSnapshot }>(
      `/rooms/${encodeURIComponent(roomId)}/appliances/${encodeURIComponent(applianceId)}/control`,
      {
        method: "POST",
        body: JSON.stringify({ turn_on }),
      }
    ),
  injectFault: (payload: {
    room_id: string;
    appliance_id: string | null;
    scenario: string;
    duration_steps: number;
  }) =>
    request<HotelStateSnapshot>("/scenarios/inject", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runPredefined: (scenario: string) =>
    request<{ message: string; state: HotelStateSnapshot }>("/scenarios/predefined", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    }),
  recoverFaults: () =>
    request<HotelStateSnapshot>("/scenarios/recover", {
      method: "POST",
    }),
  compareSavings: (duration_minutes = 60) =>
    request<HotelStateSnapshot>("/savings/compare", {
      method: "POST",
      body: JSON.stringify({ duration_minutes }),
    }),
  projectSavings: (payload: {
    num_rooms: number;
    avoided_power_w_per_room: number;
    hours_per_day: number;
    days_per_month: number;
    tariff_inr_per_kwh: number;
  }) =>
    request<MonthlyProjection>("/savings/project", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getReportUrl: (reportType: "readings" | "energy" | "faults" | "events" | "savings") =>
    `${BASE}/reports/${reportType}`,
};

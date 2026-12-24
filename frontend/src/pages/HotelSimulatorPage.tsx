import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Power,
  Search,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  UserX,
  Zap,
} from "lucide-react";
import { IsometricRoomSvg } from "../components/IsometricRoomSvg";
import { api } from "../services/api";
import type { HotelStateSnapshot, RoomData } from "../types/simulation";

interface HotelSimulatorPageProps {
  state: HotelStateSnapshot;
  initialRoomId?: string;
  onStateChange: (snap: HotelStateSnapshot) => void;
  onNotify: (type: "info" | "error", text: string) => void;
}

type StatusFilter = "ALL" | "OCCUPIED" | "VACANT" | "FAULT" | "ANOMALY" | "WASTAGE";

export function HotelSimulatorPage({
  state,
  initialRoomId,
  onStateChange,
  onNotify,
}: HotelSimulatorPageProps) {
  const [selectedRoomId, setSelectedRoomId] = useState<string>(
    initialRoomId || state.rooms[0]?.room_id || "room_101"
  );
  const [selectedApplianceId, setSelectedApplianceId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [filter, setFilter] = useState<StatusFilter>("ALL");
  const [floorIndex, setFloorIndex] = useState(0);

  const [faultTarget, setFaultTarget] = useState<string>("ALL");
  const [faultScenario, setFaultScenario] = useState<string>("OVERVOLTAGE");
  const [faultDuration, setFaultDuration] = useState<number>(3);
  const [predefScenario, setPredefScenario] = useState<string>(
    state.predefined_scenarios[2] ?? "3. AC overvoltage"
  );

  const filteredRooms = useMemo(() => {
    return state.rooms.filter((r) => {
      if (
        searchQuery &&
        !r.room_name.toLowerCase().includes(searchQuery.toLowerCase()) &&
        !r.room_id.toLowerCase().includes(searchQuery.toLowerCase())
      ) {
        return false;
      }
      if (filter === "OCCUPIED") return r.is_occupied;
      if (filter === "VACANT") return !r.is_occupied;
      if (filter === "FAULT") return r.electrical_fault_count > 0;
      if (filter === "ANOMALY") return r.ml_anomaly_count > 0;
      if (filter === "WASTAGE") return r.wastage_flag;
      return true;
    });
  }, [state.rooms, searchQuery, filter]);

  const pageSize = 20;
  const totalFloors = Math.max(1, Math.ceil(filteredRooms.length / pageSize));
  const safeFloor = Math.min(floorIndex, totalFloors - 1);
  const visibleRooms = filteredRooms.slice(
    safeFloor * pageSize,
    safeFloor * pageSize + pageSize
  );

  const selectedRoom: RoomData =
    state.rooms.find((r) => r.room_id === selectedRoomId) ?? state.rooms[0];

  const roomEvents = state.events
    .filter((e) => e.room_id === selectedRoom.room_id)
    .slice(0, 4);

  async function handleOccupancy(occupied: boolean) {
    try {
      const snap = await api.setOccupancy(selectedRoom.room_id, occupied);
      onStateChange(snap);
      onNotify(
        "info",
        `${selectedRoom.room_name} marked ${occupied ? "Occupied (Check-in)" : "Vacant (Check-out)"}.`
      );
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to update occupancy");
    }
  }

  async function handleOverride(override: boolean) {
    try {
      const snap = await api.setOverride(selectedRoom.room_id, override);
      onStateChange(snap);
      onNotify("info", `Manual override ${override ? "enabled" : "disabled"} for ${selectedRoom.room_name}.`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to update override");
    }
  }

  async function handleOperational(payload: {
    stay_status?: "CHECKED_IN" | "CHECKED_OUT";
    rfid_card_status?: "INSERTED" | "REMOVED";
    door_status?: "CLOSED" | "OPEN";
    presence_status?: "DETECTED" | "CLEAR" | "STALE" | "UNAVAILABLE";
    operational_mode?: "NORMAL" | "HOUSEKEEPING" | "MAINTENANCE";
  }) {
    try {
      const snap = await api.setRoomOperational(selectedRoom.room_id, payload);
      onStateChange(snap);
      onNotify("info", `Updated virtual operational signals for ${selectedRoom.room_name}.`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to update operational signals");
    }
  }

  async function handleApplianceSwitch(applianceId: string, turnOn: boolean) {
    try {
      const res = await api.controlAppliance(selectedRoom.room_id, applianceId, turnOn);
      onStateChange(res.state);
      onNotify(res.accepted ? "info" : "error", res.reason);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Appliance control failed");
    }
  }

  async function handleInjectFault() {
    try {
      const snap = await api.injectFault({
        room_id: selectedRoom.room_id,
        appliance_id: faultTarget === "ALL" ? null : faultTarget,
        scenario: faultScenario,
        duration_steps: faultDuration,
      });
      onStateChange(snap);
      onNotify("info", `Injected ${faultScenario} on ${selectedRoom.room_name} (${faultDuration} steps).`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Fault injection failed");
    }
  }

  async function handleRecover() {
    try {
      const snap = await api.recoverFaults();
      onStateChange(snap);
      onNotify("info", "Cleared active fault injections and stepped simulation.");
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Recovery failed");
    }
  }

  async function handleRunPredefined() {
    try {
      const res = await api.runPredefined(predefScenario);
      onStateChange(res.state);
      onNotify("info", res.message);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Scenario failed");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Interactive Digital Hotel Simulator</h1>
          <p className="text-xs text-[#737373]">
            Virtual hotel organization ({state.rooms.length} rooms) · Floor filtering, guest check-in/out, fault injection & recovery
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[#E5E2D9] bg-white p-2">
          <select
            aria-label="Predefined Demonstration Scenario"
            value={predefScenario}
            onChange={(e) => setPredefScenario(e.target.value)}
            className="rounded-lg bg-[#FAF9F5] px-2.5 py-1.5 text-xs font-medium border border-[#E5E2D9]"
          >
            {state.predefined_scenarios.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleRunPredefined}
            className="rounded-lg bg-[#F2AC19] px-3 py-1.5 text-xs font-semibold text-[#262626] hover:bg-[#e59f10]"
          >
            Run Demo Scenario
          </button>
        </div>
      </div>

      {/* Filters & Floor Selector */}
      <div className="enerstay-card flex flex-wrap items-center justify-between gap-3 p-3.5">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] px-3 py-1.5 text-xs">
            <Search className="h-3.5 w-3.5 text-[#737373]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setFloorIndex(0);
              }}
              placeholder="Search room..."
              className="bg-transparent focus:outline-none w-36"
            />
          </div>

          {(["ALL", "OCCUPIED", "VACANT", "FAULT", "ANOMALY", "WASTAGE"] as StatusFilter[]).map(
            (f) => (
              <button
                key={f}
                type="button"
                onClick={() => {
                  setFilter(f);
                  setFloorIndex(0);
                }}
                className={`rounded-full px-3 py-1 text-[11px] font-semibold transition ${
                  filter === f
                    ? "bg-[#262626] text-white"
                    : "bg-[#EEECE5] text-[#737373] hover:text-[#262626]"
                }`}
              >
                {f}
              </button>
            )
          )}
        </div>

        <div className="flex items-center gap-1.5 text-xs">
          <span className="text-[#737373]">Floor:</span>
          {Array.from({ length: totalFloors }, (_, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => setFloorIndex(idx)}
              className={`rounded-lg px-2.5 py-1 font-semibold ${
                safeFloor === idx ? "bg-[#F2AC19] text-[#262626]" : "bg-[#EEECE5] text-[#737373]"
              }`}
            >
              F{idx + 1}
            </button>
          ))}
        </div>
      </div>

      {/* Balanced 6/6 Split */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-6">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {visibleRooms.map((room) => {
              const isSelected = room.room_id === selectedRoom.room_id;
              const hasFault = room.electrical_fault_count > 0;
              const hasWarning = room.ml_anomaly_count > 0 || room.wastage_flag;

              return (
                <button
                  key={room.room_id}
                  type="button"
                  onClick={() => {
                    setSelectedRoomId(room.room_id);
                    setSelectedApplianceId(null);
                  }}
                  className={`text-left rounded-2xl border p-3 transition ${
                    isSelected
                      ? "border-[#F2AC19] bg-white ring-2 ring-[#F2AC19]/30 shadow-md"
                      : hasFault
                        ? "border-[#DC5050]/40 bg-[#FDECEC]/60 hover:bg-[#FDECEC]"
                        : "border-[#E5E2D9] bg-white/90 hover:border-[#D9B44A]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-xs font-bold truncate">{room.room_name}</span>
                    {hasFault ? (
                      <ShieldAlert className="h-4 w-4 shrink-0 text-[#DC5050]" />
                    ) : hasWarning ? (
                      <AlertTriangle className="h-4 w-4 shrink-0 text-[#E9A319]" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-[#31966D]" />
                    )}
                  </div>

                  <div className="mt-2 flex items-center justify-between text-[11px]">
                    <span
                      className={`rounded-full px-2 py-0.5 font-semibold ${
                        room.physical_status === "UNCERTAIN"
                          ? "bg-[#FDF3DC] text-[#A86E08]"
                          : room.is_occupied
                            ? "bg-[#E8F5ED] text-[#31966D]"
                            : "bg-[#EEECE5] text-[#737373]"
                      }`}
                    >
                      {room.physical_status === "UNCERTAIN"
                        ? "Uncertain"
                        : room.operational_mode === "HOUSEKEEPING"
                          ? "Housekeeping"
                          : room.operational_mode === "MAINTENANCE"
                            ? "Maintenance"
                            : room.is_occupied
                              ? "Occupied"
                              : "Vacant"}
                    </span>
                    <span className="tabular-nums font-bold">{room.current_power_w.toFixed(0)} W</span>
                  </div>

                  <div className="mt-2 flex items-center gap-1">
                    {room.appliances.map((a) => (
                      <span
                        key={a.appliance_id}
                        className={`rounded px-1.5 py-0.5 text-[9px] font-bold ${
                          a.anomaly_status !== "NORMAL" && a.anomaly_status !== "AWAITING_STEP"
                            ? "bg-[#DC5050] text-white"
                            : a.is_enabled
                              ? "bg-[#F2AC19]/25 text-[#262626]"
                              : "bg-[#EEECE5] text-[#737373]"
                        }`}
                      >
                        {a.appliance_type === "LIGHTING" ? "LED" : a.appliance_type}
                      </span>
                    ))}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Room-Specific Recent Automation Events */}
          <div className="enerstay-card p-4">
            <h3 className="text-sm font-semibold">Recent Events — {selectedRoom.room_name}</h3>
            {roomEvents.length === 0 ? (
              <p className="mt-2 text-xs text-[#737373]">No automation or protective events for this room yet.</p>
            ) : (
              <div className="mt-2 space-y-1.5">
                {roomEvents.map((ev, i) => (
                  <div
                    key={`${ev.timestamp}-${i}`}
                    className="flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-2 text-xs border border-[#EEECE5]"
                  >
                    <span className="truncate pr-2">
                      <strong>{ev.appliance_id}:</strong> {ev.reason}
                    </span>
                    <span className="tabular-nums text-[10px] text-[#737373] shrink-0">
                      {ev.timestamp.slice(11, 19)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right: Selected Room Cutaway, Controls & Fault Injection */}
        <div className="space-y-4 lg:col-span-6">
          <div className="enerstay-card p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-bold">{selectedRoom.room_name}</h2>
                <p className="text-[11px] text-[#737373]">
                  {selectedRoom.room_type} · Energy: {selectedRoom.cumulative_energy_kwh.toFixed(4)} kWh · Cost: ₹
                  {selectedRoom.estimated_cost_inr.toFixed(2)}
                </p>
              </div>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => handleOccupancy(true)}
                  className={`flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold ${
                    selectedRoom.is_occupied
                      ? "bg-[#31966D] text-white"
                      : "bg-[#EEECE5] text-[#262626]"
                  }`}
                >
                  <UserCheck className="h-3.5 w-3.5" /> Check-In
                </button>
                <button
                  type="button"
                  onClick={() => handleOccupancy(false)}
                  className={`flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-semibold ${
                    !selectedRoom.is_occupied
                      ? "bg-[#262626] text-white"
                      : "bg-[#EEECE5] text-[#262626]"
                  }`}
                >
                  <UserX className="h-3.5 w-3.5" /> Check-Out
                </button>
              </div>
            </div>

            <div className="my-2">
              <IsometricRoomSvg
                room={selectedRoom}
                selectedApplianceId={selectedApplianceId}
                onSelectAppliance={setSelectedApplianceId}
              />
            </div>

            <div className="mb-3 flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-2 text-xs border border-[#EEECE5]">
              <span className="font-medium">
                Manual Override (skip routine occupancy saving; never bypasses fault protection)
              </span>
              <button
                type="button"
                onClick={() => handleOverride(!selectedRoom.manual_override)}
                className={`rounded-full px-3 py-0.5 text-[11px] font-semibold ${
                  selectedRoom.manual_override
                    ? "bg-[#F2AC19] text-[#262626]"
                    : "bg-[#EEECE5] text-[#737373]"
                }`}
              >
                {selectedRoom.manual_override ? "Override ON" : "Override OFF"}
              </button>
            </div>

            {/* Virtual Stay, RFID Card, Presence, Door & Mode Controls */}
            <div className="mb-3 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <span className="font-semibold text-[#262626]">
                  Virtual Operational & Sensor Signals
                </span>
                <div className="flex flex-wrap items-center gap-1.5 text-[10px] font-semibold">
                  <span className="rounded-full bg-[#EEECE5] px-2 py-0.5 text-[#262626]">
                    Stay: {selectedRoom.stay_status === "CHECKED_IN" ? "Checked In" : "Checked Out"}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 ${
                      selectedRoom.physical_status === "UNCERTAIN"
                        ? "bg-[#FDF3DC] text-[#A86E08]"
                        : selectedRoom.physical_status === "OCCUPIED"
                          ? "bg-[#E8F5ED] text-[#31966D]"
                          : "bg-[#EEECE5] text-[#737373]"
                    }`}
                  >
                    Physical: {selectedRoom.physical_status ?? (selectedRoom.is_occupied ? "OCCUPIED" : "VACANT")}
                  </span>
                </div>
              </div>

              {selectedRoom.occupancy_uncertainty_reason && (
                <p className="mb-2 rounded-lg bg-[#FDF3DC] px-2.5 py-1.5 text-[11px] text-[#8A5A00]">
                  {selectedRoom.occupancy_uncertainty_reason}
                </p>
              )}

              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                <label className="space-y-1">
                  <span className="block text-[10px] text-[#737373]">Reservation / Stay</span>
                  <select
                    aria-label="Reservation stay status"
                    value={selectedRoom.stay_status ?? (selectedRoom.is_occupied ? "CHECKED_IN" : "CHECKED_OUT")}
                    onChange={(e) =>
                      handleOperational({
                        stay_status: e.target.value as "CHECKED_IN" | "CHECKED_OUT",
                      })
                    }
                    className="w-full rounded-lg border border-[#E5E2D9] bg-white px-2 py-1 text-[11px]"
                  >
                    <option value="CHECKED_IN">Checked In</option>
                    <option value="CHECKED_OUT">Checked Out</option>
                  </select>
                </label>

                <label className="space-y-1">
                  <span className="block text-[10px] text-[#737373]">Virtual RFID Card</span>
                  <select
                    aria-label="Virtual RFID card status"
                    value={selectedRoom.rfid_card_status ?? (selectedRoom.is_occupied ? "INSERTED" : "REMOVED")}
                    onChange={(e) =>
                      handleOperational({
                        rfid_card_status: e.target.value as "INSERTED" | "REMOVED",
                      })
                    }
                    className="w-full rounded-lg border border-[#E5E2D9] bg-white px-2 py-1 text-[11px]"
                  >
                    <option value="INSERTED">Card Inserted</option>
                    <option value="REMOVED">Card Removed</option>
                  </select>
                </label>

                <label className="space-y-1">
                  <span className="block text-[10px] text-[#737373]">Presence Sensor</span>
                  <select
                    aria-label="Presence sensor status"
                    value={selectedRoom.presence_status ?? (selectedRoom.is_occupied ? "DETECTED" : "CLEAR")}
                    onChange={(e) =>
                      handleOperational({
                        presence_status: e.target.value as "DETECTED" | "CLEAR" | "STALE" | "UNAVAILABLE",
                      })
                    }
                    className="w-full rounded-lg border border-[#E5E2D9] bg-white px-2 py-1 text-[11px]"
                  >
                    <option value="DETECTED">Detected</option>
                    <option value="CLEAR">Clear</option>
                    <option value="STALE">Stale</option>
                    <option value="UNAVAILABLE">Unavailable</option>
                  </select>
                </label>

                <label className="space-y-1">
                  <span className="block text-[10px] text-[#737373]">Door Sensor</span>
                  <select
                    aria-label="Door sensor status"
                    value={selectedRoom.door_status ?? "CLOSED"}
                    onChange={(e) =>
                      handleOperational({
                        door_status: e.target.value as "CLOSED" | "OPEN",
                      })
                    }
                    className="w-full rounded-lg border border-[#E5E2D9] bg-white px-2 py-1 text-[11px]"
                  >
                    <option value="CLOSED">Closed</option>
                    <option value="OPEN">Open</option>
                  </select>
                </label>

                <label className="col-span-2 sm:col-span-2 space-y-1">
                  <span className="block text-[10px] text-[#737373]">Operational Mode</span>
                  <select
                    aria-label="Room operational mode"
                    value={selectedRoom.operational_mode ?? "NORMAL"}
                    onChange={(e) =>
                      handleOperational({
                        operational_mode: e.target.value as "NORMAL" | "HOUSEKEEPING" | "MAINTENANCE",
                      })
                    }
                    className="w-full rounded-lg border border-[#E5E2D9] bg-white px-2 py-1 text-[11px]"
                  >
                    <option value="NORMAL">Normal</option>
                    <option value="HOUSEKEEPING">Housekeeping</option>
                    <option value="MAINTENANCE">Maintenance</option>
                  </select>
                </label>
              </div>
            </div>

            <div className="space-y-2">
              {selectedRoom.appliances.map((app) => (
                <div
                  key={app.appliance_id}
                  className={`rounded-xl border p-2.5 text-xs ${
                    app.anomaly_status !== "NORMAL" && app.anomaly_status !== "AWAITING_STEP"
                      ? "border-[#DC5050]/40 bg-[#FDECEC]/50"
                      : "border-[#E5E2D9] bg-[#FAF9F5]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-bold">{app.name}</span>
                      <span className="rounded bg-[#EEECE5] px-1.5 py-0.5 text-[10px] font-semibold">
                        {app.supply_type} · {app.nominal_voltage_v}V
                      </span>
                      {app.is_essential && (
                        <span className="flex items-center gap-0.5 rounded bg-[#E8F5ED] px-1.5 py-0.5 text-[10px] font-semibold text-[#31966D]">
                          <ShieldCheck className="h-3 w-3" /> Essential
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleApplianceSwitch(app.appliance_id, !app.is_enabled)}
                      className={`flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                        app.is_enabled
                          ? "bg-[#F2AC19] text-[#262626]"
                          : "bg-[#EEECE5] text-[#737373]"
                      }`}
                    >
                      <Power className="h-3 w-3" /> {app.is_enabled ? "ON" : "OFF"}
                    </button>
                  </div>
                  <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 tabular-nums text-[11px] text-[#737373]">
                    {app.has_measurement ? (
                      <span>
                        V: <strong className="text-[#262626]">{(app.voltage_v ?? 0).toFixed(1)}V</strong> · I:{" "}
                        <strong className="text-[#262626]">{(app.current_a ?? 0).toFixed(2)}A</strong> · P:{" "}
                        <strong className="text-[#262626]">{(app.real_power_w ?? 0).toFixed(1)}W</strong> · PF:{" "}
                        <strong className="text-[#262626]">
                          {app.power_factor !== null ? app.power_factor.toFixed(2) : "N/A (DC)"}
                        </strong>
                      </span>
                    ) : (
                      <span>
                        Awaiting step · Rated: {app.nominal_voltage_v}V · {app.rated_current_a}A · {app.rated_power_w}W
                      </span>
                    )}
                    <span>
                      {app.anomaly_status} · {app.automation_status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="enerstay-card p-4">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-sm font-semibold">
                <Zap className="h-4 w-4 text-[#F2AC19]" /> Electrical Fault Injection
              </h3>
              <button
                type="button"
                onClick={handleRecover}
                className="rounded-lg bg-[#E8F5ED] px-2.5 py-1 text-[11px] font-semibold text-[#31966D] hover:bg-[#d5edde]"
              >
                Clear & Recover
              </button>
            </div>
            <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
              <select
                aria-label="Fault Target"
                value={faultTarget}
                onChange={(e) => setFaultTarget(e.target.value)}
                className="rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2 py-1.5 text-xs"
              >
                <option value="ALL">Shared Room Supply</option>
                {selectedRoom.appliances.map((a) => (
                  <option key={a.appliance_id} value={a.appliance_id}>
                    {a.appliance_type} ({a.supply_type})
                  </option>
                ))}
              </select>
              <select
                aria-label="Fault Scenario"
                value={faultScenario}
                onChange={(e) => setFaultScenario(e.target.value)}
                className="rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2 py-1.5 text-xs"
              >
                <option value="OVERVOLTAGE">Overvoltage</option>
                <option value="UNDERVOLTAGE">Undervoltage</option>
                <option value="OVERCURRENT">Overcurrent</option>
                <option value="EXCESSIVE_POWER">Excessive Power</option>
                <option value="COMBINED_FAULT">Combined Fault</option>
              </select>
              <input
                type="number"
                min={1}
                max={20}
                value={faultDuration}
                onChange={(e) => setFaultDuration(Number(e.target.value))}
                aria-label="Duration Steps"
                className="rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2 py-1.5 text-xs"
              />
            </div>
            <button
              type="button"
              onClick={handleInjectFault}
              className="mt-2.5 w-full rounded-xl bg-[#DC5050] py-2 text-xs font-semibold text-white hover:bg-[#c54242]"
            >
              Inject Fault on {selectedRoom.room_name}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

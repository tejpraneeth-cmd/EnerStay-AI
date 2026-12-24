import { useState } from "react";
import {
  Activity,
  AlertTriangle,
  Brain,
  CheckCircle2,
  Cpu,
  Power,
  ShieldAlert,
  Sparkles,
  Users,
} from "lucide-react";
import {
  DeviceUsageBarChart,
  EnergyFlowChart,
  SavingsGaugeChart,
} from "../components/Charts";
import { IsometricRoomSvg } from "../components/IsometricRoomSvg";
import { api } from "../services/api";
import type { HotelStateSnapshot } from "../types/simulation";

interface CommandCenterPageProps {
  state: HotelStateSnapshot;
  onStateChange: (snap: HotelStateSnapshot) => void;
  onNotify: (type: "info" | "error", text: string) => void;
  onOpenSimulator: (roomId: string) => void;
}

export function CommandCenterPage({
  state,
  onStateChange,
  onNotify,
  onOpenSimulator,
}: CommandCenterPageProps) {
  const [selectedRoomId, setSelectedRoomId] = useState<string>(
    state.rooms[0]?.room_id ?? "room_101"
  );
  const [selectedApplianceId, setSelectedApplianceId] = useState<string | null>(null);
  const [comparing, setComparing] = useState(false);

  const activeRoom =
    state.rooms.find((r) => r.room_id === selectedRoomId) ?? state.rooms[0];
  const activeAppliance =
    activeRoom?.appliances.find((a) => a.appliance_id === selectedApplianceId) ??
    activeRoom?.appliances[0] ??
    null;

  const ov = state.overview;
  const savingsPct = state.savings?.comparison.percentage_reduction ?? 0;
  const savingsInr = state.savings?.comparison.cost_avoided_inr ?? 0;
  const savingsKwh = state.savings?.comparison.energy_avoided_kwh ?? 0;

  async function handleRunComparison() {
    setComparing(true);
    try {
      const snap = await api.compareSavings(60);
      onStateChange(snap);
      onNotify("info", "Baseline-vs-managed comparison updated from simulation engine.");
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setComparing(false);
    }
  }

  async function handleToggleAppliance(roomId: string, applianceId: string, turnOn: boolean) {
    try {
      const res = await api.controlAppliance(roomId, applianceId, turnOn);
      onStateChange(res.state);
      onNotify(res.accepted ? "info" : "error", res.reason);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Control request failed");
    }
  }

  async function handleToggleOccupancy(roomId: string, occupied: boolean) {
    try {
      const snap = await api.setOccupancy(roomId, occupied);
      onStateChange(snap);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Occupancy update failed");
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#262626]">
            Hotel Energy Optimization
          </h1>
          <p className="text-xs text-[#737373]">
            Live virtual electrical monitoring, deterministic fault protection, and occupancy-driven management
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded-full bg-[#E8F5ED] px-3 py-1 font-semibold text-[#31966D]">
            {ov.occupied_rooms} Occupied · {ov.vacant_rooms} Vacant
          </span>
          {ov.active_faults > 0 && (
            <span className="rounded-full bg-[#FDECEC] px-3 py-1 font-semibold text-[#DC5050]">
              {ov.active_faults} Active Electrical Fault(s)
            </span>
          )}
        </div>
      </div>

      {/* Main 3-Column Hero */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Left Column */}
        <div className="space-y-4 lg:col-span-3">
          <div className="enerstay-card p-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Energy Savings</h2>
              <button
                type="button"
                onClick={handleRunComparison}
                disabled={comparing}
                className="rounded-lg bg-[#EEECE5] px-2.5 py-1 text-[11px] font-semibold text-[#262626] hover:bg-[#F2AC19]/30"
              >
                {comparing ? "Running..." : "Compare 60m"}
              </button>
            </div>
            <div className="mt-2 grid grid-cols-2 items-center gap-2">
              <SavingsGaugeChart percentage={savingsPct} />
              <div className="space-y-2.5">
                <div>
                  <p className="text-[11px] text-[#737373]">Est. Cost Avoided</p>
                  <p className="tabular-nums text-lg font-bold text-[#262626]">
                    ₹{savingsInr.toFixed(2)}
                  </p>
                </div>
                <div>
                  <p className="text-[11px] text-[#737373]">Energy Avoided</p>
                  <p className="tabular-nums text-sm font-semibold text-[#31966D]">
                    {savingsKwh.toFixed(3)} kWh
                  </p>
                </div>
              </div>
            </div>
            {!state.savings && (
              <p className="mt-1 text-[11px] text-[#737373]">
                Run <strong>Compare 60m</strong> for fair baseline-vs-managed simulation.
              </p>
            )}
          </div>

          <div className="enerstay-card p-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold">Energy Consumption</h2>
                <p className="text-[11px] text-[#737373]">Instantaneous load (kW)</p>
              </div>
              <span className="tabular-nums text-xs font-semibold text-[#F2AC19]">
                {ov.total_energy_kwh.toFixed(3)} kWh
              </span>
            </div>
            {state.power_series.length > 0 ? (
              <EnergyFlowChart series={state.power_series} />
            ) : (
              <div className="flex h-[195px] items-center justify-center text-center text-xs text-[#737373]">
                Simulation idle (Step 0). Press Start or Step to generate telemetry.
              </div>
            )}
            <div className="mt-2 grid grid-cols-3 gap-2 border-t border-[#EEECE5] pt-2.5 text-center">
              <div>
                <p className="text-[10px] text-[#737373]">Demand</p>
                <p className="tabular-nums text-xs font-bold">{ov.total_power_kw.toFixed(2)} kW</p>
              </div>
              <div>
                <p className="text-[10px] text-[#737373]">Est. Cost</p>
                <p className="tabular-nums text-xs font-bold text-[#31966D]">
                  ₹{ov.estimated_cost_inr.toFixed(2)}
                </p>
              </div>
              <div>
                <p className="text-[10px] text-[#737373]">Active Loads</p>
                <p className="tabular-nums text-xs font-bold">
                  {ov.active_appliances}/{ov.total_appliances}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Center Hero */}
        <div className="enerstay-card flex flex-col justify-between p-4 lg:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">Interactive Digital Room</h2>
              <p className="text-[11px] text-[#737373]">
                Select a zone and click appliances to inspect live AC/DC telemetry
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              {state.rooms.slice(0, 5).map((r) => (
                <button
                  key={r.room_id}
                  type="button"
                  onClick={() => {
                    setSelectedRoomId(r.room_id);
                    setSelectedApplianceId(null);
                  }}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                    activeRoom?.room_id === r.room_id
                      ? "bg-[#262626] text-white"
                      : r.electrical_fault_count > 0
                        ? "bg-[#FDECEC] text-[#DC5050]"
                        : "bg-[#EEECE5] text-[#262626] hover:bg-[#E5E2D9]"
                  }`}
                >
                  {r.room_name.replace("Guest ", "")}
                </button>
              ))}
              {state.rooms.length > 5 && (
                <button
                  type="button"
                  onClick={() => onOpenSimulator(activeRoom?.room_id ?? "")}
                  className="rounded-full bg-[#F2AC19]/20 px-2.5 py-1 text-[11px] font-semibold text-[#262626]"
                >
                  All {state.rooms.length} Rooms →
                </button>
              )}
            </div>
          </div>

          {activeRoom && (
            <div className="my-2">
              <IsometricRoomSvg
                room={activeRoom}
                selectedApplianceId={activeAppliance?.appliance_id ?? null}
                onSelectAppliance={setSelectedApplianceId}
              />
            </div>
          )}

          {activeRoom && activeAppliance && (
            <div className="rounded-2xl border border-[#E5E2D9] bg-[#FAF9F5] p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-[#F2AC19]/20 px-2 py-0.5 text-[11px] font-bold text-[#262626]">
                    {activeAppliance.supply_type}
                  </span>
                  <span className="text-xs font-bold">{activeAppliance.name}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      activeAppliance.anomaly_status === "NORMAL" ||
                      activeAppliance.anomaly_status === "AWAITING_STEP"
                        ? "bg-[#E8F5ED] text-[#31966D]"
                        : "bg-[#FDECEC] text-[#DC5050]"
                    }`}
                  >
                    {activeAppliance.anomaly_status}
                  </span>
                </div>
                {activeAppliance.has_measurement ? (
                  <div className="flex flex-wrap items-center gap-3 tabular-nums text-xs">
                    <span>
                      <strong className="text-[#737373]">V:</strong>{" "}
                      {(activeAppliance.voltage_v ?? 0).toFixed(1)} V
                    </span>
                    <span>
                      <strong className="text-[#737373]">I:</strong>{" "}
                      {(activeAppliance.current_a ?? 0).toFixed(2)} A
                    </span>
                    <span>
                      <strong className="text-[#737373]">P:</strong>{" "}
                      {(activeAppliance.real_power_w ?? 0).toFixed(1)} W
                    </span>
                    <span>
                      <strong className="text-[#737373]">PF:</strong>{" "}
                      {activeAppliance.power_factor !== null
                        ? activeAppliance.power_factor.toFixed(2)
                        : "N/A (DC)"}
                    </span>
                  </div>
                ) : (
                  <div className="text-xs text-[#737373]">
                    <strong>Awaiting first step</strong> · Rated: {activeAppliance.nominal_voltage_v} V ·{" "}
                    {activeAppliance.rated_current_a} A · {activeAppliance.rated_power_w} W
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Compact Intelligent Actions */}
        <div className="enerstay-card flex flex-col justify-between p-4 lg:col-span-3">
          <div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#F2AC19] text-[#262626]">
                  <Sparkles className="h-4 w-4" />
                </div>
                <div>
                  <h2 className="text-sm font-semibold">Intelligent Actions</h2>
                  <p className="text-[11px] text-[#737373]">Protection & occupancy rules</p>
                </div>
              </div>
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                  state.runtime.config.enable_automation
                    ? "bg-[#E8F5ED] text-[#31966D]"
                    : "bg-[#EEECE5] text-[#737373]"
                }`}
              >
                {state.runtime.config.enable_automation ? "Auto Active" : "Auto Off"}
              </span>
            </div>

            <div className="mt-3 space-y-2 max-h-[280px] overflow-y-auto pr-1">
              {state.events.length === 0 ? (
                <div className="rounded-xl bg-[#EEECE5]/60 p-3 text-xs text-[#737373]">
                  No automation or protective actions recorded yet.
                </div>
              ) : (
                state.events.slice(0, 5).map((ev, idx) => (
                  <div
                    key={`${ev.timestamp}-${ev.appliance_id}-${idx}`}
                    className={`rounded-xl border p-2.5 text-xs ${
                      ev.category === "DETERMINISTIC_PROTECTION"
                        ? "border-[#DC5050]/30 bg-[#FDECEC]/60"
                        : "border-[#E5E2D9] bg-[#FAF9F5]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-semibold text-[#262626] truncate">
                        {ev.appliance_id}
                      </span>
                      <span className="tabular-nums text-[10px] text-[#737373]">
                        {ev.timestamp.slice(11, 19)}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-[#737373]">{ev.reason}</p>
                    <div className="mt-1 flex items-center justify-between text-[10px]">
                      <span className="font-semibold text-[#31966D]">
                        {ev.category === "DETERMINISTIC_PROTECTION"
                          ? "Deterministic Protection"
                          : "Rule-Based Occupancy"}
                      </span>
                      <span className="font-semibold">
                        {ev.previous_state ? "ON" : "OFF"} → {ev.new_state ? "ON" : "OFF"}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="mt-3 rounded-xl border border-[#F2AC19]/40 bg-[#FFF8E6] p-3 text-xs">
            <div className="flex items-center gap-1.5 font-semibold text-[#262626]">
              <Brain className="h-3.5 w-3.5 text-[#F2AC19]" />
              <span>AI Forecast & Anomaly Status</span>
            </div>
            <p className="mt-1 text-[11px] text-[#737373]">
              {ov.forecast_compatible && ov.next_1h_forecast_kwh !== null
                ? `Next-1h Forecast: ${ov.next_1h_forecast_kwh.toFixed(2)} kWh (${ov.model_name})`
                : ov.forecast_status}
            </p>
            <p className="mt-0.5 text-[11px] text-[#737373]">
              Statistical Anomalies (Latest): <strong>{ov.ml_anomalies_count}</strong>
            </p>
          </div>
        </div>
      </div>

      {/* Bottom 4-Card Strip */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <div className="enerstay-card p-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Current Power</h3>
            <span className="flex items-center gap-1 text-[11px] font-semibold text-[#31966D]">
              <Activity className="h-3 w-3" /> {state.runtime.step_count > 0 ? "Live" : "Idle"}
            </span>
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2">
            <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
              <p className="text-[10px] text-[#737373]">AC Load</p>
              <p className="tabular-nums text-sm font-bold">{ov.ac_power_kw.toFixed(2)} kW</p>
            </div>
            <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
              <p className="text-[10px] text-[#737373]">DC Load</p>
              <p className="tabular-nums text-sm font-bold">{(ov.dc_power_kw * 1000).toFixed(0)} W</p>
            </div>
            <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
              <p className="text-[10px] text-[#737373]">Total</p>
              <p className="tabular-nums text-sm font-bold text-[#F2AC19]">
                {ov.total_power_kw.toFixed(2)} kW
              </p>
            </div>
          </div>
        </div>

        <div className="enerstay-card p-4">
          <h3 className="text-sm font-semibold">Energy Usage by Appliance</h3>
          <DeviceUsageBarChart breakdown={state.appliance_breakdown} />
        </div>

        <div className="enerstay-card p-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Quick Controls</h3>
            <span className="text-[11px] text-[#737373]">{activeRoom?.room_name}</span>
          </div>
          {activeRoom && (
            <div className="mt-2.5 space-y-2">
              <div className="flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-1.5 text-xs border border-[#EEECE5]">
                <span className="flex items-center gap-1.5 font-medium">
                  <Users className="h-3.5 w-3.5 text-[#737373]" /> Occupancy
                </span>
                <button
                  type="button"
                  onClick={() => handleToggleOccupancy(activeRoom.room_id, !activeRoom.is_occupied)}
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                    activeRoom.is_occupied
                      ? "bg-[#E8F5ED] text-[#31966D]"
                      : "bg-[#EEECE5] text-[#737373]"
                  }`}
                >
                  {activeRoom.is_occupied ? "Occupied" : "Vacant"}
                </button>
              </div>
              {activeRoom.appliances.map((app) => (
                <div
                  key={app.appliance_id}
                  className="flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-1.5 text-xs border border-[#EEECE5]"
                >
                  <span className="font-medium truncate">
                    {app.appliance_type} ·{" "}
                    {app.has_measurement ? `${(app.real_power_w ?? 0).toFixed(0)} W` : `Rated ${app.rated_power_w.toFixed(0)} W`}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      handleToggleAppliance(activeRoom.room_id, app.appliance_id, !app.is_enabled)
                    }
                    className={`flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                      app.is_enabled
                        ? "bg-[#F2AC19] text-[#262626]"
                        : "bg-[#EEECE5] text-[#737373]"
                    }`}
                  >
                    <Power className="h-3 w-3" />
                    {app.is_enabled ? "ON" : "OFF"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="enerstay-card p-4">
          <h3 className="text-sm font-semibold">Electrical System Health</h3>
          <div className="mt-2.5 space-y-2 text-xs">
            <div className="flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-2 border border-[#EEECE5]">
              <span className="flex items-center gap-1.5">
                {ov.active_faults > 0 ? (
                  <ShieldAlert className="h-4 w-4 text-[#DC5050]" />
                ) : (
                  <CheckCircle2 className="h-4 w-4 text-[#31966D]" />
                )}
                Deterministic Protection
              </span>
              <span
                className={`font-semibold ${
                  ov.active_faults > 0 ? "text-[#DC5050]" : "text-[#31966D]"
                }`}
              >
                {ov.active_faults > 0 ? `${ov.active_faults} Fault(s)` : "Normal"}
              </span>
            </div>
            <div className="flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-2 border border-[#EEECE5]">
              <span className="flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4 text-[#E9A319]" />
                Consumption Anomalies
              </span>
              <span className="tabular-nums font-semibold">{ov.ml_anomalies_count}</span>
            </div>
            <div className="flex items-center justify-between rounded-xl bg-[#FAF9F5] px-3 py-2 border border-[#EEECE5]">
              <span className="flex items-center gap-1.5">
                <Cpu className="h-4 w-4 text-[#737373]" />
                Automation Actions
              </span>
              <span className="tabular-nums font-semibold">{ov.automation_actions_count}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

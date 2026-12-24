import { useMemo, useState } from "react";
import type { EChartsCoreOption } from "echarts/core";
import { ShieldAlert, Zap } from "lucide-react";
import { EChartBox } from "../components/EChartBox";
import type { HotelStateSnapshot } from "../types/simulation";

export function ElectricalMonitoringPage({ state }: { state: HotelStateSnapshot }) {
  const [supplyFilter, setSupplyFilter] = useState<"ALL" | "AC" | "DC">("ALL");
  const [selectedRoomId, setSelectedRoomId] = useState<string>(
    state.rooms[0]?.room_id ?? "room_101"
  );
  const room = state.rooms.find((r) => r.room_id === selectedRoomId) ?? state.rooms[0];

  const filteredApps = useMemo(() => {
    if (!room) return [];
    return room.appliances.filter(
      (a) => supplyFilter === "ALL" || a.supply_type === supplyFilter
    );
  }, [room, supplyFilter]);

  const [selectedAppId, setSelectedAppId] = useState<string>(
    filteredApps[0]?.appliance_id ?? ""
  );
  const app =
    filteredApps.find((a) => a.appliance_id === selectedAppId) ?? filteredApps[0];

  const appHistory = useMemo(() => {
    if (!app) return [];
    return state.telemetry_history.filter((t) => t.appliance_id === app.appliance_id);
  }, [state.telemetry_history, app]);

  const voltageGaugeOption: EChartsCoreOption = useMemo(() => {
    if (!app) return {};
    const maxV = Number((app.overvoltage_v * 1.15).toFixed(1));
    const val = app.has_measurement ? (app.voltage_v ?? 0) : 0;
    const uvFrac = Math.min(1, app.undervoltage_v / maxV);
    const ovFrac = Math.min(1, app.overvoltage_v / maxV);
    return {
      series: [
        {
          type: "gauge",
          min: 0,
          max: maxV,
          radius: "88%",
          center: ["50%", "52%"],
          splitNumber: 4,
          axisLine: {
            lineStyle: {
              width: 11,
              color: [
                [uvFrac, "#DC5050"],
                [ovFrac, "#31966D"],
                [1, "#DC5050"],
              ],
            },
          },
          pointer: { itemStyle: { color: "#262626" }, width: 4, length: "58%" },
          axisTick: { show: false },
          splitLine: { length: 10, lineStyle: { color: "#FFFFFF" } },
          axisLabel: { color: "#737373", fontSize: 10, distance: 14 },
          detail: {
            valueAnimation: true,
            formatter: app.has_measurement ? "{value} V" : "Idle",
            fontSize: 15,
            fontWeight: 700,
            color: "#262626",
            offsetCenter: [0, "74%"],
          },
          data: [{ value: Number(val.toFixed(1)) }],
        },
      ],
    };
  }, [app]);

  const trendOption: EChartsCoreOption = useMemo(() => {
    if (!app || appHistory.length === 0) return {};
    return {
      grid: { left: 48, right: 20, top: 24, bottom: 26 },
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: appHistory.map((p) => p.timestamp.slice(11, 19)),
        axisLabel: { color: "#737373", fontSize: 10 },
      },
      yAxis: {
        type: "value",
        name: "Voltage (V)",
        splitLine: { lineStyle: { color: "#EEECE5", type: "dashed" } },
      },
      series: [
        {
          name: "Measured Voltage (V)",
          type: "line",
          smooth: true,
          data: appHistory.map((p) => p.voltage_v),
          lineStyle: { color: "#F2AC19", width: 2.5 },
          itemStyle: { color: "#F2AC19" },
          markArea: {
            silent: true,
            itemStyle: { color: "rgba(49, 150, 109, 0.10)" },
            data: [[{ yAxis: app.undervoltage_v }, { yAxis: app.overvoltage_v }]],
          },
          markLine: {
            silent: true,
            data: [
              { yAxis: app.overvoltage_v, lineStyle: { color: "#DC5050", type: "dashed" } },
              { yAxis: app.undervoltage_v, lineStyle: { color: "#E9A319", type: "dashed" } },
            ],
          },
        },
      ],
    };
  }, [app, appHistory]);

  const safetyAlerts = state.alerts.filter((a) => a.alert_type !== "EXCESSIVE_POWER");
  const powerAlerts = state.alerts.filter((a) => a.alert_type === "EXCESSIVE_POWER");

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Electrical Monitoring</h1>
          <p className="text-xs text-[#737373]">
            Per-appliance AC RMS & DC telemetry, threshold bands, and pre/post-protection records (simulated settings, not certified protection)
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {(["ALL", "AC", "DC"] as const).map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setSupplyFilter(s)}
              className={`rounded-full px-3 py-1 text-xs font-semibold ${
                supplyFilter === s ? "bg-[#262626] text-white" : "bg-white border border-[#E5E2D9] text-[#737373]"
              }`}
            >
              {s} Supply
            </button>
          ))}
          <select
            aria-label="Room Selector"
            value={room?.room_id ?? ""}
            onChange={(e) => setSelectedRoomId(e.target.value)}
            className="rounded-xl border border-[#E5E2D9] bg-white px-3 py-1.5 text-xs font-medium"
          >
            {state.rooms.map((r) => (
              <option key={r.room_id} value={r.room_id}>
                {r.room_name}
              </option>
            ))}
          </select>
          <select
            aria-label="Appliance Selector"
            value={app?.appliance_id ?? ""}
            onChange={(e) => setSelectedAppId(e.target.value)}
            className="rounded-xl border border-[#E5E2D9] bg-white px-3 py-1.5 text-xs font-medium"
          >
            {filteredApps.map((a) => (
              <option key={a.appliance_id} value={a.appliance_id}>
                {a.name} ({a.supply_type})
              </option>
            ))}
          </select>
        </div>
      </div>

      {app && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="enerstay-card p-4 lg:col-span-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">{app.name}</h2>
              <span className="rounded-full bg-[#F2AC19]/20 px-2.5 py-0.5 text-[11px] font-bold">
                {app.supply_type} · Nominal {app.nominal_voltage_v} V
              </span>
            </div>
            <EChartBox option={voltageGaugeOption} height={200} />
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
                <p className="text-[10px] text-[#737373]">Measured Current</p>
                <p className="tabular-nums font-bold">
                  {app.has_measurement ? `${(app.current_a ?? 0).toFixed(2)} A` : "Awaiting Step"}
                </p>
                <p className="text-[10px] text-[#737373]">Limit: {app.overcurrent_a} A</p>
              </div>
              <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
                <p className="text-[10px] text-[#737373]">Real Power & PF</p>
                <p className="tabular-nums font-bold">
                  {app.has_measurement ? `${(app.real_power_w ?? 0).toFixed(1)} W` : `Rated ${app.rated_power_w} W`}
                </p>
                <p className="text-[10px] text-[#737373]">
                  PF: {app.supply_type === "DC" ? "N/A (DC)" : (app.power_factor ?? app.rated_power_factor)?.toFixed(2)}
                </p>
              </div>
            </div>
            <div className="mt-2 rounded-xl bg-[#FAF9F5] p-2.5 text-xs border border-[#EEECE5]">
              <span className="text-[#737373]">Normal Voltage Band:</span>{" "}
              <strong className="tabular-nums text-[#31966D]">
                {app.undervoltage_v} V – {app.overvoltage_v} V
              </strong>{" "}
              · Status: <strong>{app.anomaly_status}</strong>
            </div>
          </div>

          <div className="enerstay-card p-4 lg:col-span-8">
            <h2 className="text-sm font-semibold">
              Voltage Trend & Threshold Band ({app.undervoltage_v} V – {app.overvoltage_v} V)
            </h2>
            {appHistory.length > 0 ? (
              <EChartBox option={trendOption} height={270} />
            ) : (
              <div className="flex h-[270px] items-center justify-center text-xs text-[#737373]">
                No historical samples yet. Step or start the simulation to view voltage trends.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Pre/Post Protection & Separated Alert Tables */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="enerstay-card p-4">
          <h3 className="flex items-center gap-1.5 text-sm font-semibold">
            <ShieldAlert className="h-4 w-4 text-[#DC5050]" /> Electrical Safety Faults ({safetyAlerts.length})
          </h3>
          {safetyAlerts.length === 0 ? (
            <p className="mt-2 text-xs text-[#737373]">No electrical safety faults recorded.</p>
          ) : (
            <div className="mt-2 max-h-56 overflow-y-auto space-y-1.5 text-xs">
              {safetyAlerts.slice(0, 12).map((a, i) => (
                <div key={i} className="rounded-xl bg-[#FDECEC]/60 border border-[#DC5050]/30 p-2">
                  <div className="flex justify-between font-semibold">
                    <span>{a.room_id} / {a.appliance_id} ({a.alert_type})</span>
                    <span className="tabular-nums text-[10px]">{a.timestamp.slice(11, 19)}</span>
                  </div>
                  <p className="text-[11px] text-[#737373]">{a.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="enerstay-card p-4">
          <h3 className="flex items-center gap-1.5 text-sm font-semibold">
            <Zap className="h-4 w-4 text-[#F2AC19]" /> Excessive Consumption Alerts ({powerAlerts.length})
          </h3>
          {powerAlerts.length === 0 ? (
            <p className="mt-2 text-xs text-[#737373]">No excessive power consumption alerts recorded.</p>
          ) : (
            <div className="mt-2 max-h-56 overflow-y-auto space-y-1.5 text-xs">
              {powerAlerts.slice(0, 12).map((a, i) => (
                <div key={i} className="rounded-xl bg-[#FFF8E6] border border-[#F2AC19]/40 p-2">
                  <div className="flex justify-between font-semibold">
                    <span>{a.room_id} / {a.appliance_id}</span>
                    <span className="tabular-nums text-[10px]">{a.timestamp.slice(11, 19)}</span>
                  </div>
                  <p className="text-[11px] text-[#737373]">{a.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

import { Download } from "lucide-react";
import type { EChartsCoreOption } from "echarts/core";
import { DeviceUsageBarChart, EnergyFlowChart } from "../components/Charts";
import { EChartBox } from "../components/EChartBox";
import { api } from "../services/api";
import type { HotelStateSnapshot } from "../types/simulation";

export function EnergyAnalyticsPage({ state }: { state: HotelStateSnapshot }) {
  const ov = state.overview;
  const an = state.analytics;

  const roomBarOption: EChartsCoreOption = {
    grid: { left: 48, right: 16, top: 20, bottom: 48 },
    tooltip: { trigger: "axis" },
    xAxis: {
      type: "category",
      data: state.rooms.slice(0, 20).map((r) => r.room_name.replace("Guest ", "")),
      axisLabel: { color: "#737373", fontSize: 10, rotate: 20 },
    },
    yAxis: {
      type: "value",
      name: "kWh",
      splitLine: { lineStyle: { color: "#EEECE5", type: "dashed" } },
    },
    series: [
      {
        name: "Cumulative Energy (kWh)",
        type: "bar",
        data: state.rooms.slice(0, 20).map((r) => r.cumulative_energy_kwh),
        itemStyle: { color: "#F2AC19", borderRadius: [6, 6, 0, 0] },
      },
    ],
  };

  const splitOption: EChartsCoreOption = {
    tooltip: { trigger: "item" },
    series: [
      {
        type: "pie",
        radius: ["48%", "76%"],
        data: [
          { name: "Occupied Rooms (kWh)", value: an.occupied_kwh, itemStyle: { color: "#31966D" } },
          { name: "Vacant Rooms (kWh)", value: an.vacant_kwh, itemStyle: { color: "#F2AC19" } },
        ],
        label: { fontSize: 11, color: "#262626" },
      },
    ],
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Energy Analytics</h1>
          <p className="text-xs text-[#737373]">
            Hotel energy (kWh) and demand (kW) analytics derived from actual elapsed simulation time
          </p>
        </div>
        <a
          href={api.getReportUrl("readings")}
          download="simulated_electrical_readings.csv"
          className="flex items-center gap-1.5 rounded-xl bg-[#262626] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#3a3a3a]"
        >
          <Download className="h-3.5 w-3.5" /> Export Simulation CSV
        </a>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Total Energy</p>
          <p className="tabular-nums text-xl font-bold">{ov.total_energy_kwh.toFixed(4)} kWh</p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Peak Demand</p>
          <p className="tabular-nums text-xl font-bold text-[#F2AC19]">{ov.peak_demand_kw.toFixed(2)} kW</p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Average Demand</p>
          <p className="tabular-nums text-xl font-bold">{ov.average_demand_kw.toFixed(2)} kW</p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">AC vs DC Energy</p>
          <p className="tabular-nums text-sm font-bold">
            {an.ac_kwh.toFixed(3)} / {an.dc_kwh.toFixed(3)} kWh
          </p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Est. Total Cost</p>
          <p className="tabular-nums text-xl font-bold text-[#31966D]">₹{ov.estimated_cost_inr.toFixed(2)}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="enerstay-card p-4">
          <h2 className="text-sm font-semibold">Hotel Demand Over Time (kW)</h2>
          <EnergyFlowChart series={state.power_series} />
        </div>
        <div className="enerstay-card p-4">
          <h2 className="text-sm font-semibold">Room-Wise Cumulative Energy (kWh)</h2>
          <EChartBox option={roomBarOption} height={210} />
        </div>
        <div className="enerstay-card p-4">
          <h2 className="text-sm font-semibold">Appliance Category Breakdown (kWh)</h2>
          <DeviceUsageBarChart breakdown={state.appliance_breakdown} />
        </div>
        <div className="enerstay-card p-4">
          <h2 className="text-sm font-semibold">Occupied vs Vacant Room Energy (kWh)</h2>
          <EChartBox option={splitOption} height={180} />
        </div>
      </div>
    </div>
  );
}

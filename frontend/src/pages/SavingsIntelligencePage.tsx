import { useState } from "react";
import type { EChartsCoreOption } from "echarts/core";
import { EChartBox } from "../components/EChartBox";
import { api } from "../services/api";
import type { HotelStateSnapshot, MonthlyProjection } from "../types/simulation";

export function SavingsIntelligencePage({
  state,
  onStateChange,
  onNotify,
}: {
  state: HotelStateSnapshot;
  onStateChange: (snap: HotelStateSnapshot) => void;
  onNotify: (type: "info" | "error", text: string) => void;
}) {
  const [durationMin, setDurationMin] = useState(60);
  const [running, setRunning] = useState(false);

  const [numRooms, setNumRooms] = useState(100);
  const [avoidedW, setAvoidedW] = useState(700);
  const [hoursDay, setHoursDay] = useState(4);
  const [daysMonth, setDaysMonth] = useState(30);
  const [tariff, setTariff] = useState(9);
  const [projection, setProjection] = useState<MonthlyProjection>({
    num_rooms: 100,
    avoided_power_w_per_room: 700,
    hours_per_day: 4,
    days_per_month: 30,
    tariff_inr_per_kwh: 9,
    daily_energy_avoided_kwh: 280,
    monthly_energy_avoided_kwh: 8400,
    monthly_cost_avoided_inr: 75600,
  });

  async function handleCompare() {
    setRunning(true);
    try {
      const snap = await api.compareSavings(durationMin);
      onStateChange(snap);
      onNotify("info", `Completed ${durationMin}-minute fair baseline-vs-managed simulation.`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setRunning(false);
    }
  }

  async function handleProject() {
    try {
      const res = await api.projectSavings({
        num_rooms: numRooms,
        avoided_power_w_per_room: avoidedW,
        hours_per_day: hoursDay,
        days_per_month: daysMonth,
        tariff_inr_per_kwh: tariff,
      });
      setProjection(res);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Projection failed");
    }
  }

  const cmp = state.savings?.comparison;
  const barOption: EChartsCoreOption = cmp
    ? {
        grid: { left: 54, right: 20, top: 20, bottom: 28 },
        tooltip: { trigger: "axis" },
        xAxis: { type: "category", data: ["Baseline (Fault Protection Only)", "Managed (Occupancy + Protection)"] },
        yAxis: { type: "value", name: "kWh" },
        series: [
          {
            type: "bar",
            barWidth: 48,
            data: [
              { value: cmp.baseline_energy_kwh, itemStyle: { color: "#9298A3", borderRadius: [8, 8, 0, 0] } },
              { value: cmp.managed_energy_kwh, itemStyle: { color: "#31966D", borderRadius: [8, 8, 0, 0] } },
            ],
          },
        ],
      }
    : {};

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Savings Intelligence</h1>
        <p className="text-xs text-[#737373]">
          Fair baseline-versus-managed simulation (identical fault protection; rule-based occupancy savings are not attributed to ML)
        </p>
      </div>

      <div className="enerstay-card p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold">A. Simulated Baseline vs. Managed Comparison</h2>
          <div className="flex items-center gap-2">
            <select
              aria-label="Comparison Duration"
              value={durationMin}
              onChange={(e) => setDurationMin(Number(e.target.value))}
              className="rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] px-3 py-1.5 text-xs"
            >
              <option value={30}>30 Minutes</option>
              <option value={60}>60 Minutes</option>
              <option value={120}>120 Minutes</option>
              <option value={240}>240 Minutes</option>
            </select>
            <button
              type="button"
              onClick={handleCompare}
              disabled={running}
              className="rounded-xl bg-[#F2AC19] px-4 py-1.5 text-xs font-semibold text-[#262626] hover:bg-[#e59f10]"
            >
              {running ? "Simulating..." : "Run Fair Comparison"}
            </button>
          </div>
        </div>

        {cmp ? (
          <>
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
              <div className="rounded-xl bg-[#FAF9F5] p-3 border border-[#EEECE5]">
                <p className="text-[11px] text-[#737373]">Baseline Energy</p>
                <p className="tabular-nums text-lg font-bold">{cmp.baseline_energy_kwh.toFixed(3)} kWh</p>
              </div>
              <div className="rounded-xl bg-[#FAF9F5] p-3 border border-[#EEECE5]">
                <p className="text-[11px] text-[#737373]">Managed Energy</p>
                <p className="tabular-nums text-lg font-bold">{cmp.managed_energy_kwh.toFixed(3)} kWh</p>
              </div>
              <div className="rounded-xl bg-[#E8F5ED] p-3 border border-[#31966D]/30">
                <p className="text-[11px] text-[#31966D]">Energy Avoided</p>
                <p className="tabular-nums text-lg font-bold text-[#31966D]">
                  {cmp.energy_avoided_kwh.toFixed(3)} kWh ({cmp.percentage_reduction.toFixed(1)}%)
                </p>
              </div>
              <div className="rounded-xl bg-[#E8F5ED] p-3 border border-[#31966D]/30">
                <p className="text-[11px] text-[#31966D]">Est. Cost Avoided</p>
                <p className="tabular-nums text-lg font-bold text-[#31966D]">₹{cmp.cost_avoided_inr.toFixed(2)}</p>
              </div>
              <div className="rounded-xl bg-[#FAF9F5] p-3 border border-[#EEECE5]">
                <p className="text-[11px] text-[#737373]">Automation Actions</p>
                <p className="tabular-nums text-lg font-bold">{state.savings?.automation_action_count ?? 0}</p>
              </div>
            </div>
            <EChartBox option={barOption} height={220} />
          </>
        ) : (
          <p className="text-xs text-[#737373]">Click <strong>Run Fair Comparison</strong> to execute baseline vs. managed simulations.</p>
        )}
      </div>

      {/* Illustrative Monthly Projection Calculator */}
      <div className="enerstay-card p-4 space-y-3">
        <div>
          <h2 className="text-sm font-semibold">B. Illustrative Monthly Business Projection Calculator</h2>
          <p className="text-[11px] text-[#737373]">
            Hypothetical financial projection separate from live simulation; does not claim guaranteed real-world utility bill reductions.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6 items-end">
          <label className="text-xs">
            <span className="text-[#737373]">Rooms</span>
            <input type="number" value={numRooms} onChange={(e) => setNumRooms(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label className="text-xs">
            <span className="text-[#737373]">Avoided W/Room</span>
            <input type="number" value={avoidedW} onChange={(e) => setAvoidedW(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label className="text-xs">
            <span className="text-[#737373]">Hours/Day</span>
            <input type="number" value={hoursDay} onChange={(e) => setHoursDay(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label className="text-xs">
            <span className="text-[#737373]">Days/Month</span>
            <input type="number" value={daysMonth} onChange={(e) => setDaysMonth(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label className="text-xs">
            <span className="text-[#737373]">Tariff (₹/kWh)</span>
            <input type="number" value={tariff} onChange={(e) => setTariff(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <button type="button" onClick={handleProject} className="rounded-xl bg-[#262626] px-4 py-2 text-xs font-semibold text-white">
            Calculate Projection
          </button>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-[#FAF9F5] p-3 border border-[#EEECE5]">
            <p className="text-[11px] text-[#737373]">Daily Energy Avoided</p>
            <p className="tabular-nums text-lg font-bold">{projection.daily_energy_avoided_kwh.toLocaleString()} kWh</p>
          </div>
          <div className="rounded-xl bg-[#FAF9F5] p-3 border border-[#EEECE5]">
            <p className="text-[11px] text-[#737373]">Monthly Energy Avoided</p>
            <p className="tabular-nums text-lg font-bold">{projection.monthly_energy_avoided_kwh.toLocaleString()} kWh</p>
          </div>
          <div className="rounded-xl bg-[#FFF8E6] p-3 border border-[#F2AC19]/40">
            <p className="text-[11px] text-[#737373]">Est. Monthly Cost Avoided</p>
            <p className="tabular-nums text-lg font-bold text-[#262626]">₹{projection.monthly_cost_avoided_inr.toLocaleString()}</p>
          </div>
        </div>
      </div>
    </div>
  );
}

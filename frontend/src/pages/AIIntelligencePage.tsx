import { useState } from "react";
import type { EChartsCoreOption } from "echarts/core";
import { AlertTriangle, Brain, Sparkles } from "lucide-react";
import { EChartBox } from "../components/EChartBox";
import { api } from "../services/api";
import type { HotelStateSnapshot } from "../types/simulation";

export function AIIntelligencePage({
  state,
  onStateChange,
  onNotify,
}: {
  state: HotelStateSnapshot;
  onStateChange: (snap: HotelStateSnapshot) => void;
  onNotify: (type: "info" | "error", text: string) => void;
}) {
  const [warming, setWarming] = useState(false);
  const ov = state.overview;
  const ml = state.ml_details;

  async function handleWarmup() {
    setWarming(true);
    try {
      const snap = await api.warmupSimulation(20);
      onStateChange(snap);
      onNotify("info", "Preloaded 20 warm-up steps for lagged ML inference.");
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Warmup failed");
    } finally {
      setWarming(false);
    }
  }

  const predOption: EChartsCoreOption = ml?.prediction_history.length
    ? {
        grid: { left: 48, right: 20, top: 20, bottom: 26 },
        tooltip: { trigger: "axis" },
        xAxis: {
          type: "category",
          data: ml.prediction_history.map((p) => p.timestamp.slice(11, 19)),
        },
        yAxis: { type: "value", name: "kWh" },
        series: [
          {
            name: "Predicted Next-1h (kWh)",
            type: "line",
            smooth: true,
            data: ml.prediction_history.map((p) => p.predicted_next_1h_kwh),
            lineStyle: { color: "#F2AC19", width: 2.5 },
            itemStyle: { color: "#F2AC19" },
          },
        ],
      }
    : {};

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Intelligence</h1>
          <p className="text-xs text-[#737373]">
            Separates HistGradientBoosting ML forecasting, Contextual Z-Score statistical anomaly detection, and deterministic protection rules
          </p>
        </div>
        {ov.forecast_compatible && ov.next_1h_forecast_kwh === null && (
          <button
            type="button"
            onClick={handleWarmup}
            disabled={warming}
            className="rounded-xl bg-[#F2AC19] px-4 py-2 text-xs font-semibold text-[#262626]"
          >
            {warming ? "Preloading..." : "Preload 20 Warm-up Steps"}
          </button>
        )}
      </div>

      {/* Compatibility & Forecast Summary */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Forecasting Model (ML)</p>
          <p className="text-sm font-bold">{ml?.model_name ?? "Not Loaded"}</p>
          <p className="text-[11px] text-[#737373]">
            {ml ? `v${ml.model_version} · ${ml.trained_total_rooms} rooms @ ${ml.trained_interval_s}s` : "—"}
          </p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Model Compatibility</p>
          <p className={`text-sm font-bold ${ov.forecast_compatible ? "text-[#31966D]" : "text-[#DC5050]"}`}>
            {ov.forecast_compatible ? "Compatible" : "Disabled (Incompatible)"}
          </p>
          <p className="text-[11px] text-[#737373]">{ov.compatibility_message}</p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Next-1h Forecast (4 intervals)</p>
          <p className="tabular-nums text-xl font-bold text-[#F2AC19]">
            {ov.forecast_compatible && ov.next_1h_forecast_kwh !== null
              ? `${ov.next_1h_forecast_kwh.toFixed(3)} kWh`
              : "Unavailable"}
          </p>
          <p className="text-[11px] text-[#737373]">{ov.forecast_status}</p>
        </div>
        <div className="enerstay-card p-4">
          <p className="text-[11px] text-[#737373]">Held-Out Test Metrics</p>
          {ml ? (
            <p className="tabular-nums text-xs font-semibold mt-1">
              MAE: {ml.test_metrics.mae_kwh} kWh · RMSE: {ml.test_metrics.rmse_kwh} kWh · R²: {ml.test_metrics.r2} (+{ml.test_metrics.vs_persistence_mae_pct}% vs Persistence)
            </p>
          ) : (
            <p className="text-xs text-[#737373]">—</p>
          )}
        </div>
      </div>

      {/* Forecast Chart & Statistical Anomaly Metrics */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="enerstay-card p-4 lg:col-span-7">
          <h2 className="flex items-center gap-1.5 text-sm font-semibold">
            <Brain className="h-4 w-4 text-[#F2AC19]" /> Next-1h Forecast History (kWh)
          </h2>
          {ml && ml.prediction_history.length > 0 ? (
            <EChartBox option={predOption} height={240} />
          ) : (
            <div className="flex h-[240px] items-center justify-center text-center text-xs text-[#737373] px-6">
              {ov.forecast_compatible
                ? "Advance simulation past 17 warm-up steps to observe live ML forecasts."
                : "Switch hotel configuration in the top bar to 20, 50, or 100 Guest Rooms (900s interval) to enable compatible ML forecasting."}
            </div>
          )}
        </div>

        <div className="enerstay-card p-4 lg:col-span-5 space-y-3">
          <h2 className="flex items-center gap-1.5 text-sm font-semibold">
            <AlertTriangle className="h-4 w-4 text-[#E9A319]" /> Statistical Anomaly Detector
          </h2>
          {ml ? (
            <div className="grid grid-cols-3 gap-2 text-center text-xs">
              <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
                <p className="text-[10px] text-[#737373]">Precision</p>
                <p className="tabular-nums font-bold">{ml.appliance_anomaly_metrics.precision.toFixed(4)}</p>
              </div>
              <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
                <p className="text-[10px] text-[#737373]">Recall</p>
                <p className="tabular-nums font-bold text-[#31966D]">{ml.appliance_anomaly_metrics.recall.toFixed(4)}</p>
              </div>
              <div className="rounded-xl bg-[#FAF9F5] p-2.5 border border-[#EEECE5]">
                <p className="text-[10px] text-[#737373]">F1-Score</p>
                <p className="tabular-nums font-bold">{ml.appliance_anomaly_metrics.f1_score.toFixed(4)}</p>
              </div>
            </div>
          ) : null}
          <div className="rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] p-3 text-[11px] text-[#737373] space-y-1">
            <p>
              <strong className="text-[#262626]">Known Limitations:</strong>
            </p>
            <p>• Contextual Z-Score is a statistical residual method (sensitive to uncalibrated 3–5% sensor noise in stress tests).</p>
            <p>• Offline sandbox prevented external UCI dataset download (offline script provided in <code>public_dataset_eval.py</code>).</p>
          </div>
        </div>
      </div>

      {/* Model Comparison & Recommendations */}
      {ml && (
        <div className="enerstay-card p-4">
          <h3 className="text-sm font-semibold mb-2">Validation Model Comparison (Selected by Lowest MAE)</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E5E2D9] text-[#737373]">
                  <th className="py-1.5">Model</th>
                  <th className="py-1.5">MAE (kWh)</th>
                  <th className="py-1.5">RMSE (kWh)</th>
                  <th className="py-1.5">R²</th>
                  <th className="py-1.5">vs Persistence</th>
                </tr>
              </thead>
              <tbody>
                {ml.validation_metrics.map((vm) => (
                  <tr key={vm.model_name} className="border-b border-[#EEECE5] tabular-nums">
                    <td className="py-1.5 font-semibold">{vm.model_name}</td>
                    <td className="py-1.5">{vm.mae_kwh}</td>
                    <td className="py-1.5">{vm.rmse_kwh}</td>
                    <td className="py-1.5">{vm.r2}</td>
                    <td className="py-1.5">{vm.vs_persistence_mae_pct > 0 ? `+${vm.vs_persistence_mae_pct}%` : `${vm.vs_persistence_mae_pct}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="enerstay-card p-4">
        <h3 className="flex items-center gap-1.5 text-sm font-semibold mb-2">
          <Sparkles className="h-4 w-4 text-[#F2AC19]" /> Intelligent Recommendations ({state.recommendations.length})
        </h3>
        {state.recommendations.length === 0 ? (
          <p className="text-xs text-[#737373]">No active recommendations at this step.</p>
        ) : (
          <div className="space-y-2">
            {state.recommendations.map((rec, i) => (
              <div key={i} className="rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold">{rec.room_id} / {rec.appliance_id}</span>
                  <span className="rounded-full bg-[#EEECE5] px-2 py-0.5 text-[10px] font-semibold">
                    {rec.source_type}
                  </span>
                </div>
                <p className="mt-1 text-[#262626]">{rec.reason} — <em>{rec.suggested_action}</em></p>
                <p className="text-[11px] text-[#737373] mt-0.5">{rec.supporting_data} · {rec.restrictions}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

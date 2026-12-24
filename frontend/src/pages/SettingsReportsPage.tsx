import { useState } from "react";
import { Download, RotateCcw, Save } from "lucide-react";
import { api } from "../services/api";
import type { HotelStateSnapshot } from "../types/simulation";

export function SettingsReportsPage({
  state,
  onStateChange,
  onNotify,
}: {
  state: HotelStateSnapshot;
  onStateChange: (snap: HotelStateSnapshot) => void;
  onNotify: (type: "info" | "error", text: string) => void;
}) {
  const cfg = state.runtime.config;
  const [useDefault, setUseDefault] = useState(cfg.use_default_hotel);
  const [guestRooms, setGuestRooms] = useState(cfg.num_guest_rooms);
  const [intervalS, setIntervalS] = useState(cfg.sampling_interval_seconds);
  const [speed, setSpeed] = useState(cfg.simulation_speed);
  const [tariff, setTariff] = useState(cfg.tariff_inr_per_kwh);
  const [autoEnabled, setAutoEnabled] = useState(cfg.enable_automation);
  const [vacDelay, setVacDelay] = useState(cfg.vacancy_delay_seconds);
  const [recDelay, setRecDelay] = useState(cfg.recovery_delay_seconds);
  const [acRestart, setAcRestart] = useState(cfg.min_ac_restart_seconds);
  const [confirmReset, setConfirmReset] = useState(false);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    try {
      const snap = await api.configureSimulation({
        use_default_hotel: useDefault,
        num_guest_rooms: guestRooms,
        sampling_interval_seconds: intervalS,
        simulation_speed: speed,
        tariff_inr_per_kwh: tariff,
        enable_automation: autoEnabled,
        vacancy_delay_seconds: vacDelay,
        recovery_delay_seconds: recDelay,
        min_ac_restart_seconds: acRestart,
      });
      onStateChange(snap);
      onNotify("info", "Simulation settings applied and runtime reset.");
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Invalid settings");
    }
  }

  async function handleReset() {
    const snap = await api.controlSimulation("reset");
    onStateChange(snap);
    setConfirmReset(false);
    onNotify("info", "Simulation reset to initial clean state.");
  }

  const reports: Array<{ key: "readings" | "energy" | "faults" | "events" | "savings"; label: string }> = [
    { key: "readings", label: "Electrical Readings CSV" },
    { key: "energy", label: "Energy Totals CSV" },
    { key: "faults", label: "Electrical Faults CSV" },
    { key: "events", label: "Automation Events CSV" },
    { key: "savings", label: "Savings Comparison CSV" },
  ];

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings & Reports</h1>
        <p className="text-xs text-[#737373]">
          Configure hotel scale, tariff, automation delays, and download simulated CSV reports
        </p>
      </div>

      <form onSubmit={handleSave} className="enerstay-card p-4 space-y-4">
        <h2 className="text-sm font-semibold">Simulation & Automation Configuration</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <label className="flex items-center gap-2 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] px-3 py-2">
            <input type="checkbox" checked={useDefault} onChange={(e) => setUseDefault(e.target.checked)} />
            <span>Use 5-Zone Default Hotel</span>
          </label>
          <label className="flex items-center gap-2 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] px-3 py-2">
            <input type="checkbox" checked={autoEnabled} onChange={(e) => setAutoEnabled(e.target.checked)} />
            <span>Enable Routine Automation</span>
          </label>
          <label>
            <span className="text-[#737373]">Guest Rooms (when custom)</span>
            <input type="number" min={1} max={100} value={guestRooms} disabled={useDefault} onChange={(e) => setGuestRooms(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label>
            <span className="text-[#737373]">Sampling Interval (s)</span>
            <input type="number" min={1} max={3600} value={intervalS} onChange={(e) => setIntervalS(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label>
            <span className="text-[#737373]">Simulation Speed (x)</span>
            <input type="number" step={0.5} min={0.5} max={10} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label>
            <span className="text-[#737373]">Tariff (₹/kWh)</span>
            <input type="number" step={0.5} min={0} max={100} value={tariff} onChange={(e) => setTariff(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label>
            <span className="text-[#737373]">Vacancy Delay (s)</span>
            <input type="number" min={0} max={3600} value={vacDelay} onChange={(e) => setVacDelay(Number(e.target.value))} className="mt-1 w-full rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2.5 py-1.5" />
          </label>
          <label>
            <span className="text-[#737373]">Recovery / AC Restart (s)</span>
            <div className="mt-1 grid grid-cols-2 gap-1.5">
              <input type="number" min={0} max={3600} value={recDelay} onChange={(e) => setRecDelay(Number(e.target.value))} className="rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2 py-1.5" />
              <input type="number" min={0} max={3600} value={acRestart} onChange={(e) => setAcRestart(Number(e.target.value))} className="rounded-lg border border-[#E5E2D9] bg-[#FAF9F5] px-2 py-1.5" />
            </div>
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" className="flex items-center gap-1.5 rounded-xl bg-[#F2AC19] px-4 py-2 text-xs font-semibold text-[#262626]">
            <Save className="h-3.5 w-3.5" /> Apply Settings & Reset
          </button>
          {!confirmReset ? (
            <button type="button" onClick={() => setConfirmReset(true)} className="flex items-center gap-1.5 rounded-xl bg-[#EEECE5] px-4 py-2 text-xs font-semibold text-[#262626]">
              <RotateCcw className="h-3.5 w-3.5" /> Reset Simulation
            </button>
          ) : (
            <button type="button" onClick={handleReset} className="rounded-xl bg-[#DC5050] px-4 py-2 text-xs font-semibold text-white">
              Confirm Full Reset
            </button>
          )}
        </div>
      </form>

      <div className="enerstay-card p-4 space-y-3">
        <div>
          <h2 className="text-sm font-semibold">Simulated CSV Report Exports</h2>
          <p className="text-[11px] text-[#737373]">
            Complete simulated records processed: <strong>{state.runtime.complete_record_count}</strong>. All exported rows preserve numeric types and <code>is_simulated=True</code>.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {reports.map((r) => (
            <a
              key={r.key}
              href={api.getReportUrl(r.key)}
              download
              className="flex items-center gap-1.5 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] px-3.5 py-2 text-xs font-semibold text-[#262626] hover:bg-[#EEECE5]"
            >
              <Download className="h-3.5 w-3.5 text-[#F2AC19]" /> {r.label}
            </a>
          ))}
        </div>
      </div>

      <div className="enerstay-card p-4 text-xs text-[#737373] space-y-1">
        <p className="font-semibold text-[#262626]">
          AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System
        </p>
        <p>
          Software Simulation Prototype · No physical ESP32 hardware, mains switching relays, or real hotel meter feeds are connected.
          Electrical limits are illustrative simulation settings, not certified protection devices.
        </p>
      </div>
    </div>
  );
}

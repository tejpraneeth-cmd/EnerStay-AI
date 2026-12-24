import { lazy, Suspense, useState } from "react";
import { useSimulation } from "./hooks/useSimulation";
import { AppShell, type ActivePage } from "./layouts/AppShell";
import { CommandCenterPage } from "./pages/CommandCenterPage";
import { api } from "./services/api";

const HotelSimulatorPage = lazy(() =>
  import("./pages/HotelSimulatorPage").then((m) => ({ default: m.HotelSimulatorPage }))
);
const ElectricalMonitoringPage = lazy(() =>
  import("./pages/ElectricalMonitoringPage").then((m) => ({
    default: m.ElectricalMonitoringPage,
  }))
);
const DeviceManagementPage = lazy(() =>
  import("./pages/DeviceManagementPage").then((m) => ({ default: m.DeviceManagementPage }))
);
const EnergyAnalyticsPage = lazy(() =>
  import("./pages/EnergyAnalyticsPage").then((m) => ({ default: m.EnergyAnalyticsPage }))
);
const SavingsIntelligencePage = lazy(() =>
  import("./pages/SavingsIntelligencePage").then((m) => ({
    default: m.SavingsIntelligencePage,
  }))
);
const AlertCenterPage = lazy(() =>
  import("./pages/AlertCenterPage").then((m) => ({ default: m.AlertCenterPage }))
);
const AIIntelligencePage = lazy(() =>
  import("./pages/AIIntelligencePage").then((m) => ({ default: m.AIIntelligencePage }))
);
const SettingsReportsPage = lazy(() =>
  import("./pages/SettingsReportsPage").then((m) => ({ default: m.SettingsReportsPage }))
);

export function App() {
  const { state, setState, connected, error, toast, showToast, runControl } =
    useSimulation();
  const [activePage, setActivePage] = useState<ActivePage>("command-center");
  const [simRoomId, setSimRoomId] = useState<string | undefined>(undefined);

  async function handleSwitchHotelSize(useDefault: boolean, guestRooms: number) {
    if (!state) return;
    try {
      const cfg = state.runtime.config;
      const snap = await api.configureSimulation({
        use_default_hotel: useDefault,
        num_guest_rooms: guestRooms,
        sampling_interval_seconds: useDefault ? 60 : 900,
        simulation_speed: cfg.simulation_speed,
        tariff_inr_per_kwh: cfg.tariff_inr_per_kwh,
        enable_automation: cfg.enable_automation,
        vacancy_delay_seconds: cfg.vacancy_delay_seconds,
        recovery_delay_seconds: cfg.recovery_delay_seconds,
        min_ac_restart_seconds: cfg.min_ac_restart_seconds,
      });
      setState(snap);
      showToast(
        "info",
        useDefault
          ? "Switched to 5-Zone Default Hotel (60s interval)."
          : `Switched to ${guestRooms} Guest Rooms (900s interval, ML-compatible).`
      );
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Failed to switch hotel scale");
    }
  }

  function renderPage() {
    if (!state) return null;
    switch (activePage) {
      case "command-center":
        return (
          <CommandCenterPage
            state={state}
            onStateChange={setState}
            onNotify={showToast}
            onOpenSimulator={(roomId) => {
              setSimRoomId(roomId);
              setActivePage("hotel-simulator");
            }}
          />
        );
      case "hotel-simulator":
        return (
          <HotelSimulatorPage
            state={state}
            initialRoomId={simRoomId}
            onStateChange={setState}
            onNotify={showToast}
          />
        );
      case "electrical":
        return <ElectricalMonitoringPage state={state} />;
      case "devices":
        return (
          <DeviceManagementPage
            state={state}
            onStateChange={setState}
            onNotify={showToast}
          />
        );
      case "analytics":
        return <EnergyAnalyticsPage state={state} />;
      case "savings":
        return (
          <SavingsIntelligencePage
            state={state}
            onStateChange={setState}
            onNotify={showToast}
          />
        );
      case "alerts":
        return <AlertCenterPage state={state} />;
      case "ai":
        return (
          <AIIntelligencePage
            state={state}
            onStateChange={setState}
            onNotify={showToast}
          />
        );
      case "settings":
        return (
          <SettingsReportsPage
            state={state}
            onStateChange={setState}
            onNotify={showToast}
          />
        );
    }
  }

  return (
    <AppShell
      state={state}
      connected={connected}
      activePage={activePage}
      onNavigate={setActivePage}
      onControl={runControl}
      onSwitchHotelSize={handleSwitchHotelSize}
    >
      {toast && (
        <div
          className={`mb-4 rounded-xl border px-4 py-2.5 text-xs font-medium ${
            toast.type === "error"
              ? "border-[#DC5050]/40 bg-[#FDECEC] text-[#DC5050]"
              : "border-[#31966D]/30 bg-[#E8F5ED] text-[#31966D]"
          }`}
        >
          {toast.text}
        </div>
      )}

      {!connected && error && (
        <div className="mb-4 rounded-xl border border-[#DC5050]/40 bg-[#FDECEC] px-4 py-3 text-xs text-[#DC5050]">
          <strong>Backend Connection Issue:</strong> {error}. Ensure FastAPI is running on{" "}
          <code>127.0.0.1:8000</code>.
        </div>
      )}

      {!state ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <div className="enerstay-card h-64 animate-pulse bg-white/60" />
          <div className="enerstay-card h-64 animate-pulse bg-white/60" />
          <div className="enerstay-card h-64 animate-pulse bg-white/60" />
        </div>
      ) : (
        <Suspense
          fallback={
            <div className="enerstay-card h-64 animate-pulse bg-white/60 p-6 text-xs text-[#737373]">
              Loading page...
            </div>
          }
        >
          {renderPage()}
        </Suspense>
      )}
    </AppShell>
  );
}

export default App;

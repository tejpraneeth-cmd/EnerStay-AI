import { useState, type ReactNode } from "react";
import {
  Bell,
  Building2,
  Info,
  Menu,
  Pause,
  Play,
  RotateCcw,
  SkipForward,
  X,
  Zap,
} from "lucide-react";
import type { HotelStateSnapshot } from "../types/simulation";

export type ActivePage =
  | "command-center"
  | "hotel-simulator"
  | "electrical"
  | "devices"
  | "analytics"
  | "savings"
  | "alerts"
  | "ai"
  | "settings";

export const NAV_ITEMS: Array<{ id: ActivePage; label: string; shortLabel: string }> = [
  { id: "command-center", label: "Command Center", shortLabel: "Overview" },
  { id: "hotel-simulator", label: "Hotel Simulator", shortLabel: "Simulator" },
  { id: "electrical", label: "Electrical", shortLabel: "Electrical" },
  { id: "devices", label: "Devices", shortLabel: "Devices" },
  { id: "analytics", label: "Analytics", shortLabel: "Analytics" },
  { id: "savings", label: "Savings", shortLabel: "Savings" },
  { id: "alerts", label: "Alert Center", shortLabel: "Alerts" },
  { id: "ai", label: "AI Intelligence", shortLabel: "AI" },
  { id: "settings", label: "Settings & Reports", shortLabel: "Settings" },
];

interface AppShellProps {
  state: HotelStateSnapshot | null;
  connected: boolean;
  activePage: ActivePage;
  onNavigate: (page: ActivePage) => void;
  onControl: (action: "start" | "pause" | "resume" | "stop" | "reset" | "step") => void;
  onSwitchHotelSize: (useDefault: boolean, guestRooms: number) => void;
  children: ReactNode;
}

export function AppShell({
  state,
  connected,
  activePage,
  onNavigate,
  onControl,
  onSwitchHotelSize,
  children,
}: AppShellProps) {
  const [confirmReset, setConfirmReset] = useState(false);
  const [showAbout, setShowAbout] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const status = state?.runtime.status ?? "IDLE";
  const simClock = state?.runtime.sim_clock
    ? state.runtime.sim_clock.replace("T", " ").slice(0, 19)
    : "2026-01-01 08:00:00";
  const activeFaults = state?.overview.active_faults ?? 0;
  const totalRooms = state?.overview.total_rooms ?? 5;

  const currentScaleValue = state?.runtime.config.use_default_hotel
    ? "default"
    : String(state?.runtime.config.num_guest_rooms ?? 20);

  return (
    <div className="min-h-screen bg-[#F5F3ED] text-[#262626]">
      <header className="sticky top-0 z-30 border-b border-[#E5E2D9] bg-[#F5F3ED]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1680px] flex-wrap items-center justify-between gap-2.5 px-4 py-2.5 sm:px-6">
          {/* Left: Product Identity */}
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label="Toggle Navigation Menu"
              className="rounded-xl border border-[#E5E2D9] bg-white p-1.5 text-[#262626] xl:hidden"
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-[#F2AC19] text-[#262626] shadow-xs">
              <Zap className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-bold tracking-tight">EnerStay AI</span>
                <span className="rounded-full bg-[#EEECE5] px-2 py-0.5 text-[10px] font-semibold uppercase text-[#737373]">
                  Simulated
                </span>
              </div>
              <p className="hidden sm:block text-[10px] text-[#737373]">Hotel Energy Intelligence</p>
            </div>
          </div>

          {/* Center: Compact 9-Page Pill Navigation (Desktop xl+) */}
          <nav
            aria-label="Primary Navigation"
            className="hidden xl:flex items-center gap-0.5 rounded-full border border-[#E5E2D9] bg-white p-1 shadow-xs"
          >
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                type="button"
                aria-current={activePage === item.id ? "page" : undefined}
                onClick={() => onNavigate(item.id)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F2AC19] ${
                  activePage === item.id
                    ? "bg-[#262626] text-white"
                    : "text-[#737373] hover:text-[#262626]"
                }`}
              >
                {item.shortLabel}
              </button>
            ))}
          </nav>

          {/* Right: Hotel Scale, Sim Clock, Runtime Controls */}
          <div className="flex flex-wrap items-center gap-1.5">
            <div className="flex items-center gap-1.5 rounded-xl border border-[#E5E2D9] bg-white px-2 py-1 text-xs">
              <Building2 className="h-3.5 w-3.5 text-[#737373]" />
              <select
                aria-label="Hotel Configuration"
                value={currentScaleValue}
                onChange={(e) => {
                  const val = e.target.value;
                  if (val === "default") onSwitchHotelSize(true, 3);
                  else onSwitchHotelSize(false, Number(val));
                }}
                className="bg-transparent text-xs font-medium text-[#262626] focus:outline-none"
              >
                <option value="default">5-Zone Default</option>
                <option value="20">20 Guest Rooms (22)</option>
                <option value="50">50 Guest Rooms (52)</option>
                <option value="100">100 Guest Rooms (102)</option>
              </select>
            </div>

            <div className="hidden md:flex items-center gap-1.5 rounded-xl border border-[#E5E2D9] bg-white px-2.5 py-1 text-xs">
              <span
                className={`h-2 w-2 rounded-full ${connected ? "bg-[#31966D]" : "bg-[#DC5050]"}`}
              />
              <span className="tabular-nums font-medium">{simClock}</span>
              <span className="rounded bg-[#EEECE5] px-1.5 py-0.5 text-[10px] font-semibold">
                {status}
              </span>
            </div>

            <div className="flex items-center gap-1 rounded-xl border border-[#E5E2D9] bg-white p-1">
              {status !== "RUNNING" ? (
                <button
                  type="button"
                  onClick={() => onControl(status === "PAUSED" ? "resume" : "start")}
                  className="flex items-center gap-1 rounded-lg bg-[#F2AC19] px-2.5 py-1 text-xs font-semibold text-[#262626] hover:bg-[#e59f10]"
                >
                  <Play className="h-3.5 w-3.5" />
                  <span>{status === "PAUSED" ? "Resume" : "Start"}</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => onControl("pause")}
                  className="flex items-center gap-1 rounded-lg bg-[#EEECE5] px-2.5 py-1 text-xs font-semibold text-[#262626]"
                >
                  <Pause className="h-3.5 w-3.5" />
                  <span>Pause</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => onControl("step")}
                title="Advance 1 Step"
                className="rounded-lg p-1 text-[#262626] hover:bg-[#EEECE5]"
              >
                <SkipForward className="h-3.5 w-3.5" />
              </button>
              {!confirmReset ? (
                <button
                  type="button"
                  onClick={() => setConfirmReset(true)}
                  title="Reset Simulation"
                  className="rounded-lg p-1 text-[#737373] hover:bg-[#EEECE5] hover:text-[#262626]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    onControl("reset");
                    setConfirmReset(false);
                  }}
                  className="rounded-lg bg-[#DC5050] px-2 py-0.5 text-[11px] font-semibold text-white"
                >
                  Confirm
                </button>
              )}
            </div>

            <button
              type="button"
              onClick={() => onNavigate("alerts")}
              title={`${activeFaults} active electrical fault(s) across ${totalRooms} rooms`}
              className={`flex items-center gap-1 rounded-xl border px-2 py-1 text-xs font-semibold ${
                activeFaults > 0
                  ? "border-[#DC5050]/40 bg-[#FDECEC] text-[#DC5050]"
                  : "border-[#E5E2D9] bg-white text-[#737373]"
              }`}
            >
              <Bell className="h-3.5 w-3.5" />
              <span className="tabular-nums">{activeFaults}</span>
            </button>
            <button
              type="button"
              onClick={() => setShowAbout((v) => !v)}
              aria-label="About EnerStay AI"
              className="rounded-xl border border-[#E5E2D9] bg-white p-1.5 text-[#737373] hover:text-[#262626]"
            >
              <Info className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Responsive Drawer Navigation (<1280px) */}
        {mobileMenuOpen && (
          <nav
            aria-label="Responsive Navigation"
            className="border-t border-[#E5E2D9] bg-white px-4 py-2.5 xl:hidden"
          >
            <div className="flex flex-wrap gap-1.5">
              {NAV_ITEMS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    onNavigate(item.id);
                    setMobileMenuOpen(false);
                  }}
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    activePage === item.id
                      ? "bg-[#262626] text-white"
                      : "bg-[#EEECE5] text-[#262626]"
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </nav>
        )}

        {showAbout && (
          <div className="border-t border-[#E5E2D9] bg-white px-6 py-2 text-xs text-[#737373]">
            <strong className="text-[#262626]">
              AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System
            </strong>{" "}
            — Software Simulation Prototype. No physical ESP32 hardware or mains switching is connected.
          </div>
        )}
      </header>

      <main className="mx-auto max-w-[1680px] px-4 py-5 sm:px-6">{children}</main>
    </div>
  );
}

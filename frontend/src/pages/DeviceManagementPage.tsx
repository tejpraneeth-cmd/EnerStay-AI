import { useMemo, useState } from "react";
import { AirVent, Fan, Lightbulb, Power, Search, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import type { HotelStateSnapshot } from "../types/simulation";

interface DeviceManagementPageProps {
  state: HotelStateSnapshot;
  onStateChange: (snap: HotelStateSnapshot) => void;
  onNotify: (type: "info" | "error", text: string) => void;
}

export function DeviceManagementPage({
  state,
  onStateChange,
  onNotify,
}: DeviceManagementPageProps) {
  const [query, setQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState<"ALL" | "AC" | "FAN" | "LIGHTING">("ALL");
  const [supplyFilter, setSupplyFilter] = useState<"ALL" | "AC" | "DC">("ALL");

  const items = useMemo(() => {
    const out = [];
    for (const room of state.rooms) {
      for (const app of room.appliances) {
        if (typeFilter !== "ALL" && app.appliance_type !== typeFilter) continue;
        if (supplyFilter !== "ALL" && app.supply_type !== supplyFilter) continue;
        if (
          query &&
          !app.name.toLowerCase().includes(query.toLowerCase()) &&
          !app.appliance_id.toLowerCase().includes(query.toLowerCase()) &&
          !room.room_name.toLowerCase().includes(query.toLowerCase())
        ) {
          continue;
        }
        out.push({ room, app });
      }
    }
    return out;
  }, [state.rooms, query, typeFilter, supplyFilter]);

  async function handleSwitch(roomId: string, applianceId: string, turnOn: boolean) {
    try {
      const res = await api.controlAppliance(roomId, applianceId, turnOn);
      onStateChange(res.state);
      onNotify(res.accepted ? "info" : "error", res.reason);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Switch failed");
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Device Management</h1>
        <p className="text-xs text-[#737373]">
          Searchable hotel appliance inventory ({items.length} shown) · All controls enforce backend safety & AC restart interlocks
        </p>
      </div>

      <div className="enerstay-card flex flex-wrap items-center gap-3 p-3.5">
        <div className="flex items-center gap-1.5 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] px-3 py-1.5 text-xs">
          <Search className="h-3.5 w-3.5 text-[#737373]" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search appliance or room..."
            className="bg-transparent focus:outline-none w-48"
          />
        </div>
        {(["ALL", "AC", "FAN", "LIGHTING"] as const).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTypeFilter(t)}
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              typeFilter === t ? "bg-[#262626] text-white" : "bg-[#EEECE5] text-[#737373]"
            }`}
          >
            {t}
          </button>
        ))}
        {(["ALL", "AC", "DC"] as const).map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setSupplyFilter(s)}
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              supplyFilter === s ? "bg-[#F2AC19] text-[#262626]" : "bg-[#EEECE5] text-[#737373]"
            }`}
          >
            {s} Supply
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
        {items.slice(0, 60).map(({ room, app }) => {
          const Icon =
            app.appliance_type === "AC"
              ? AirVent
              : app.appliance_type === "FAN"
                ? Fan
                : Lightbulb;
          const isFault = app.anomaly_status !== "NORMAL" && app.anomaly_status !== "AWAITING_STEP";

          return (
            <div
              key={app.appliance_id}
              className={`enerstay-card p-4 ${isFault ? "border-[#DC5050]/50 bg-[#FDECEC]/30" : ""}`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#FAF9F5] border border-[#E5E2D9]">
                    <Icon className="h-4 w-4 text-[#F2AC19]" />
                  </div>
                  <div>
                    <h3 className="text-xs font-bold">{app.name}</h3>
                    <p className="text-[11px] text-[#737373]">
                      {room.room_name} · {app.supply_type} {app.nominal_voltage_v}V
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleSwitch(room.room_id, app.appliance_id, !app.is_enabled)}
                  className={`flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold ${
                    app.is_enabled ? "bg-[#F2AC19] text-[#262626]" : "bg-[#EEECE5] text-[#737373]"
                  }`}
                >
                  <Power className="h-3.5 w-3.5" /> {app.is_enabled ? "ON" : "OFF"}
                </button>
              </div>

              <div className="mt-3 grid grid-cols-3 gap-2 text-center text-xs">
                <div className="rounded-lg bg-[#FAF9F5] p-2 border border-[#EEECE5]">
                  <p className="text-[10px] text-[#737373]">Live Power</p>
                  <p className="tabular-nums font-bold">
                    {app.has_measurement ? `${(app.real_power_w ?? 0).toFixed(1)} W` : "Idle"}
                  </p>
                </div>
                <div className="rounded-lg bg-[#FAF9F5] p-2 border border-[#EEECE5]">
                  <p className="text-[10px] text-[#737373]">Rated</p>
                  <p className="tabular-nums font-bold">{app.rated_power_w.toFixed(0)} W</p>
                </div>
                <div className="rounded-lg bg-[#FAF9F5] p-2 border border-[#EEECE5]">
                  <p className="text-[10px] text-[#737373]">Energy</p>
                  <p className="tabular-nums font-bold">{app.energy_kwh.toFixed(4)} kWh</p>
                </div>
              </div>

              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-1 text-[11px] text-[#737373]">
                <span>{app.automation_status}</span>
                <div className="flex items-center gap-1.5">
                  {app.is_essential && (
                    <span className="flex items-center gap-0.5 rounded bg-[#E8F5ED] px-1.5 py-0.5 text-[10px] font-semibold text-[#31966D]">
                      <ShieldCheck className="h-3 w-3" /> Essential
                    </span>
                  )}
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                      isFault ? "bg-[#FDECEC] text-[#DC5050]" : "bg-[#EEECE5] text-[#262626]"
                    }`}
                  >
                    {app.anomaly_status}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

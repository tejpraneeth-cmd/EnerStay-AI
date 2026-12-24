import { useState } from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert, Zap } from "lucide-react";
import type { HotelStateSnapshot } from "../types/simulation";

export function AlertCenterPage({ state }: { state: HotelStateSnapshot }) {
  const [tab, setTab] = useState<"FAULTS" | "EVENTS" | "ANOMALIES" | "WASTAGE">("FAULTS");
  const [acknowledgedIds, setAcknowledgedIds] = useState<Record<string, boolean>>({});
  const [statusFilter, setStatusFilter] = useState<"ALL" | "ACTIVE" | "RESOLVED">("ALL");

  const filteredAlerts = state.alerts.filter((a) => {
    if (statusFilter === "ACTIVE") return a.active;
    if (statusFilter === "RESOLVED") return !a.active;
    return true;
  });

  const wastageRooms = state.rooms.filter((r) => r.wastage_flag);
  const mlAnoms = state.ml_details?.appliance_anomalies ?? [];

  function toggleAck(key: string) {
    setAcknowledgedIds((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Alert Center</h1>
          <p className="text-xs text-[#737373]">
            Unified electrical faults, statistical anomalies, wastage, and automation timeline. Acknowledging an alert never disables electrical protection.
          </p>
        </div>
        <div className="flex items-center gap-1.5">
          {(["ALL", "ACTIVE", "RESOLVED"] as const).map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => setStatusFilter(s)}
              className={`rounded-full px-3 py-1 text-xs font-semibold ${
                statusFilter === s ? "bg-[#262626] text-white" : "bg-white border border-[#E5E2D9] text-[#737373]"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setTab("FAULTS")}
          className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
            tab === "FAULTS" ? "bg-[#262626] text-white" : "bg-white border border-[#E5E2D9]"
          }`}
        >
          Electrical Alerts ({filteredAlerts.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("EVENTS")}
          className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
            tab === "EVENTS" ? "bg-[#262626] text-white" : "bg-white border border-[#E5E2D9]"
          }`}
        >
          Protection & Automation Timeline ({state.events.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("ANOMALIES")}
          className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
            tab === "ANOMALIES" ? "bg-[#262626] text-white" : "bg-white border border-[#E5E2D9]"
          }`}
        >
          Statistical Anomalies ({mlAnoms.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("WASTAGE")}
          className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
            tab === "WASTAGE" ? "bg-[#262626] text-white" : "bg-white border border-[#E5E2D9]"
          }`}
        >
          Energy Wastage ({wastageRooms.length})
        </button>
      </div>

      {tab === "FAULTS" && (
        <div className="enerstay-card p-4 space-y-2">
          {filteredAlerts.length === 0 ? (
            <p className="text-xs text-[#737373]">No electrical alerts match the selected filter.</p>
          ) : (
            filteredAlerts.map((a, idx) => {
              const key = `${a.timestamp}-${a.appliance_id}-${a.alert_type}-${idx}`;
              const ack = Boolean(acknowledgedIds[key]);
              return (
                <div
                  key={key}
                  className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-3 text-xs ${
                    a.active ? "border-[#DC5050]/40 bg-[#FDECEC]/60" : "border-[#E5E2D9] bg-[#FAF9F5]"
                  }`}
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      {a.active ? (
                        <ShieldAlert className="h-4 w-4 text-[#DC5050]" />
                      ) : (
                        <CheckCircle2 className="h-4 w-4 text-[#31966D]" />
                      )}
                      <span className="font-bold">{a.alert_type}</span>
                      <span className="text-[#737373]">
                        {a.room_id} / {a.appliance_id}
                      </span>
                      <span className="rounded px-1.5 py-0.5 text-[10px] font-semibold bg-white border border-[#E5E2D9]">
                        {a.active ? "ACTIVE" : "RESOLVED"}
                      </span>
                    </div>
                    <p className="text-[11px] text-[#737373]">{a.message}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="tabular-nums text-[11px] text-[#737373]">{a.timestamp.slice(11, 19)}</span>
                    <button
                      type="button"
                      onClick={() => toggleAck(key)}
                      className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold ${
                        ack ? "bg-[#E8F5ED] text-[#31966D]" : "bg-[#EEECE5] text-[#262626]"
                      }`}
                    >
                      {ack ? "Acknowledged (UI)" : "Acknowledge"}
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      )}

      {tab === "EVENTS" && (
        <div className="enerstay-card p-4 space-y-2">
          {state.events.length === 0 ? (
            <p className="text-xs text-[#737373]">No automation or protective events logged yet.</p>
          ) : (
            state.events.map((ev, i) => (
              <div
                key={i}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E5E2D9] bg-[#FAF9F5] p-3 text-xs"
              >
                <div>
                  <span className="font-bold">{ev.room_id} / {ev.appliance_id}</span>{" "}
                  <span className="rounded bg-[#EEECE5] px-1.5 py-0.5 text-[10px] font-semibold">
                    {ev.category}
                  </span>
                  <p className="text-[11px] text-[#737373] mt-0.5">{ev.reason}</p>
                </div>
                <div className="text-right tabular-nums text-[11px]">
                  <p className="font-semibold">
                    {ev.previous_state ? "ON" : "OFF"} → {ev.new_state ? "ON" : "OFF"}
                  </p>
                  <p className="text-[#737373]">{ev.timestamp.slice(11, 19)}</p>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "ANOMALIES" && (
        <div className="enerstay-card p-4 space-y-2">
          {mlAnoms.length === 0 ? (
            <p className="text-xs text-[#737373]">No statistical appliance anomalies flagged on the latest simulation step.</p>
          ) : (
            mlAnoms.map((m, i) => (
              <div key={i} className="flex items-center justify-between rounded-xl border border-[#F2AC19]/40 bg-[#FFF8E6] p-3 text-xs">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-[#E9A319]" />
                  <span>
                    <strong>{m.room_id} / {m.appliance_id}</strong> ({m.appliance_type})
                  </span>
                </div>
                <span className="tabular-nums">
                  {m.power_w} W · NormResidual={m.normalized_residual.toFixed(3)}
                </span>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "WASTAGE" && (
        <div className="enerstay-card p-4 space-y-2">
          {wastageRooms.length === 0 ? (
            <p className="text-xs text-[#737373]">No vacant rooms currently have avoidable nonessential loads running.</p>
          ) : (
            wastageRooms.map((r) => (
              <div key={r.room_id} className="flex items-center justify-between rounded-xl border border-[#F2AC19]/40 bg-[#FFF8E6] p-3 text-xs">
                <span className="flex items-center gap-1.5 font-semibold">
                  <Zap className="h-4 w-4 text-[#F2AC19]" /> {r.room_name} (Vacant with active nonessential loads)
                </span>
                <span className="tabular-nums font-bold">{r.current_power_w.toFixed(1)} W</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}

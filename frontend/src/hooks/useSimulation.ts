import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";
import type { HotelStateSnapshot } from "../types/simulation";

export function useSimulation() {
  const [state, setState] = useState<HotelStateSnapshot | null>(null);
  const [connected, setConnected] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<{ type: "info" | "error"; text: string } | null>(null);

  const refresh = useCallback(async () => {
    try {
      const snap = await api.getState();
      setState(snap);
      setConnected(true);
      setError(null);
    } catch (err) {
      setConnected(false);
      setError(err instanceof Error ? err.message : "Backend disconnected");
    }
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => {
      void refresh();
    }, 2000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const showToast = useCallback((type: "info" | "error", text: string) => {
    setToast({ type, text });
    window.setTimeout(() => setToast(null), 4000);
  }, []);

  const runControl = useCallback(
    async (action: "start" | "pause" | "resume" | "stop" | "reset" | "step") => {
      try {
        const snap = await api.controlSimulation(action);
        setState(snap);
        setConnected(true);
      } catch (err) {
        showToast("error", err instanceof Error ? err.message : "Command failed");
      }
    },
    [showToast]
  );

  return {
    state,
    setState,
    connected,
    error,
    toast,
    showToast,
    refresh,
    runControl,
  };
}

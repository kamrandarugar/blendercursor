import { useEffect, useRef, useCallback } from "react";
import { useAgentStore } from "../store/agentStore";

const WS_URL = "ws://localhost:8000/ws";
const API_URL = "http://localhost:8000";

export function useAgentStream() {
  const wsRef = useRef<WebSocket | null>(null);
  const pingRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const {
    clientId,
    setWsConnected,
    setBlenderConnected,
    startFlow,
    advanceStep,
    completeFlow,
    failFlow,
  } = useAgentStore();

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(`${WS_URL}/${clientId}`);
    wsRef.current = ws;

    ws.onopen = () => {
      setWsConnected(true);
      // Check Blender connection
      fetch(`${API_URL}/health`)
        .then((r) => r.json())
        .then((d) => setBlenderConnected(d.blender_connected))
        .catch(() => setBlenderConnected(false));

      // Heartbeat
      pingRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 5000);
    };

    ws.onclose = () => {
      setWsConnected(false);
      if (pingRef.current) clearInterval(pingRef.current);
      // Reconnect after 2s
      setTimeout(connect, 2000);
    };

    ws.onerror = () => {
      setWsConnected(false);
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);

      switch (msg.type) {
        case "flow_start":
          break;

        case "step_start":
          advanceStep(msg.step);
          break;

        case "flow_complete":
          completeFlow({
            script: msg.script,
            nodeTree: msg.node_tree,
            viewport: msg.viewport,
            intent: msg.intent,
            analysis: msg.analysis,
            success: msg.success,
            attempt: msg.attempt,
          });
          break;

        case "flow_error":
          failFlow(msg.error);
          break;
      }
    };
  }, [clientId, setWsConnected, setBlenderConnected, advanceStep, completeFlow, failFlow]);

  useEffect(() => {
    connect();
    return () => {
      if (pingRef.current) clearInterval(pingRef.current);
      wsRef.current?.close();
    };
  }, [connect]);

  const generate = useCallback(
    async (message: string) => {
      startFlow(message);
      await fetch(`${API_URL}/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, client_id: clientId }),
      });
    },
    [clientId, startFlow]
  );

  return { generate };
}

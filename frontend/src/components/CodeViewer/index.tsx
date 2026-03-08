import React, { useEffect, useRef, useState } from "react";
import { useAgentStore } from "../../store/agentStore";
import { Circle, Terminal, Play, Loader2, CheckCircle2, AlertCircle } from "lucide-react";

const API_URL = "http://localhost:8000";

export function CodeViewer() {
    const { generations, activeGenerationId } = useAgentStore();
    const activeGen = generations.find(g => g.id === activeGenerationId) || generations[0];
    const scriptContent = activeGen?.script || "";
    const containerRef = useRef<HTMLDivElement>(null);
    const [executing, setExecuting] = useState(false);
    const [executeResult, setExecuteResult] = useState<{ success: boolean; error?: string } | null>(null);

    // Auto scroll to bottom when new code is streamed
    useEffect(() => {
        if (containerRef.current) {
            containerRef.current.scrollTop = containerRef.current.scrollHeight;
        }
    }, [scriptContent]);

    const runInBlender = async () => {
        if (!scriptContent) return;
        setExecuting(true);
        setExecuteResult(null);
        try {
            const res = await fetch(`${API_URL}/execute_script`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ script: scriptContent }),
            });
            const data = await res.json();
            setExecuteResult(data.success ? { success: true } : { success: false, error: data.error || "Unknown error" });
        } catch (e) {
            setExecuteResult({ success: false, error: (e as Error).message });
        } finally {
            setExecuting(false);
        }
    };

    return (
        <div className="w-full h-full relative flex flex-col bg-slate-900/60 border-l border-white/5">
            <div className="absolute top-0 w-full h-px bg-gradient-to-r from-transparent via-blue-500/50 to-transparent opacity-50 z-10" />

            <div className="flex items-center justify-between px-4 py-3 border-b border-white/5 bg-white/[0.01]">
                <div className="flex items-center gap-2">
                    <Terminal className="w-4 h-4 text-blue-400" />
                    <span className="text-xs font-mono font-medium tracking-wider text-slate-400">GENERATED_SCRIPT.PY</span>
                </div>
                <div className="flex items-center gap-2">
                    {scriptContent && (
                        <button
                            onClick={runInBlender}
                            disabled={executing}
                            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-indigo-500/80 hover:bg-indigo-500 text-white text-xs font-medium disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                        >
                            {executing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                            {executing ? "Sending…" : "Run in Blender"}
                        </button>
                    )}
                    <div className="flex gap-2">
                        <div className="w-2.5 h-2.5 rounded-full bg-red-500/50"></div>
                        <div className="w-2.5 h-2.5 rounded-full bg-yellow-500/50"></div>
                        <div className="w-2.5 h-2.5 rounded-full bg-green-500/50"></div>
                    </div>
                </div>
            </div>

            {executeResult && (
                <div className={`px-4 py-2 flex items-center gap-2 text-xs ${executeResult.success ? "bg-emerald-500/10 text-emerald-400 border-b border-emerald-500/20" : "bg-red-500/10 text-red-400 border-b border-red-500/20"}`}>
                    {executeResult.success ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
                    {executeResult.success ? "Script sent to Blender. Check your viewport." : executeResult.error}
                </div>
            )}

            <div
                ref={containerRef}
                className="flex-1 overflow-y-auto p-4 font-mono text-xs leading-relaxed custom-scrollbar"
                style={{ color: "#c9d1d9" }}
            >
                {scriptContent ? (
                    <pre className="whitespace-pre-wrap break-words">
                        <code>{scriptContent}</code>
                    </pre>
                ) : (
                    <div className="h-full flex flex-col items-center justify-center text-gray-500/50 italic select-none">
                        <Circle className="w-8 h-8 mb-4 animate-pulse opacity-20" />
                        <p>Awaiting prompt synthesis...</p>
                    </div>
                )}
            </div>

            <div className="absolute bottom-0 left-0 right-0 h-32 bg-gradient-to-t from-slate-900/60 to-transparent pointer-events-none" />
        </div>
    );
}

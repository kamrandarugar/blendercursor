import React from "react";
import { useAgentStore } from "../../store/agentStore";
import { CheckCircle2, Circle, Loader2, AlertCircle, Wifi, WifiOff } from "lucide-react";
import clsx from "clsx";

export function ActivityBar() {
    const { steps, wsConnected } = useAgentStore();

    return (
        <div className="w-64 bg-slate-900/40 border-r border-white/5 flex flex-col shrink-0 min-h-0 relative">
            <div className="p-4 border-b border-white/5 bg-white/[0.02]">
                <h2 className="text-[10px] font-mono text-indigo-400 uppercase tracking-[0.2em] mb-4">Pipeline Status</h2>
                <div className="space-y-3">
                    <div className="flex items-center gap-3 text-sm">
                        <div className={clsx("p-1.5 rounded-full bg-slate-800 border shadow-[0_0_10px_rgba(0,0,0,0.3)]", wsConnected ? "border-emerald-500/50 shadow-emerald-500/20" : "border-red-500/50")}>
                            {wsConnected ? <Wifi className="w-3.5 h-3.5 text-emerald-400" /> : <WifiOff className="w-3.5 h-3.5 text-red-400" />}
                        </div>
                        <span className={clsx("text-xs font-mono tracking-wide", wsConnected ? "text-slate-300" : "text-slate-500")}>
                            AGENT_CORE
                        </span>
                    </div>
                </div>
            </div>

            <div className="p-4 flex-1 overflow-y-auto custom-scrollbar">
                <h2 className="text-[10px] font-mono text-gray-500 uppercase tracking-[0.2em] mb-5">Execution Log</h2>
                {steps.map((step) => {
                    const isActive = step.status === "active";
                    const isDone = step.status === "done";
                    const isError = step.status === "error";

                    return (
                        <div key={step.id} className={clsx("flex flex-col gap-2 relative pl-6 pb-6 transition-opacity duration-300", (isDone || isActive) ? "opacity-100" : "opacity-30")}>
                            <div className="absolute left-[9px] top-6 bottom-0 w-px bg-gradient-to-b from-white/10 to-transparent" />
                            <div className="absolute left-0 top-0.5 bg-[#0d1117]">
                                {isActive && <Loader2 className="w-5 h-5 text-indigo-400 animate-spin" />}
                                {isDone && <CheckCircle2 className="w-5 h-5 text-green-400/80" />}
                                {isError && <AlertCircle className="w-5 h-5 text-red-500" />}
                                {step.status === "pending" && <Circle className="w-5 h-5 text-gray-700" />}
                            </div>
                            <span className={clsx("text-xs tracking-wide",
                                isActive && "text-indigo-300 font-medium tracking-wider",
                                isDone && "text-gray-400",
                                isError && "text-red-400",
                                step.status === "pending" && "text-gray-600"
                            )}>
                                {step.label}
                            </span>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}

import React, { useState } from "react";
import { useAgentStore } from "../../store/agentStore";
import { Play, Loader2, Mic } from "lucide-react";

export function Composer({ onSubmit }: { onSubmit: (text: string) => void }) {
    const [input, setInput] = useState("");
    const { isRunning, wsConnected } = useAgentStore();

    // No longer requiring blenderConnected since execution is headless
    const canSubmit = input.trim().length > 0 && !isRunning && wsConnected;

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!canSubmit) return;
        onSubmit(input.trim());
        setInput("");
    };

    return (
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 w-full max-w-2xl px-4 z-10 font-sans">
            {!isRunning && (
                <div className="flex gap-2 mb-3 px-2 overflow-x-auto custom-scrollbar pb-1">
                    {["Generate an abstract sci-fi reactor core.", "Create a field of glowing blue cubes.", "Design a low-poly terrain mesh.", "Make a twisted metallic helix."].map((tip, i) => (
                        <button
                            key={i}
                            onClick={() => setInput(tip)}
                            className="text-[10px] whitespace-nowrap px-3 py-1.5 rounded-full bg-white/[0.03] border border-white/10 hover:bg-white/10 text-gray-400 hover:text-gray-200 transition-colors cursor-pointer"
                        >
                            {tip}
                        </button>
                    ))}
                </div>
            )}
            <form
                onSubmit={handleSubmit}
                className="bg-slate-800/80 border border-white/10 rounded-2xl shadow-[0_8px_32px_rgba(0,0,0,0.5)] overflow-hidden backdrop-blur-xl transition-all focus-within:border-indigo-400/50 focus-within:shadow-[0_0_20px_rgba(99,102,241,0.3)]"
            >
                <div className="flex items-center pl-4 pr-2 py-2">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="E.g. Generate a dark glowing abstraction..."
                        className="flex-1 bg-transparent text-slate-100 outline-none placeholder:text-slate-400 min-w-0 font-medium"
                        disabled={isRunning || !wsConnected}
                        autoFocus
                    />
                    <button
                        type="button"
                        className="p-2 text-gray-500 hover:text-gray-300 transition-colors disabled:opacity-50"
                        disabled={true}
                        title="Voice input coming soon..."
                    >
                        <Mic className="w-5 h-5" />
                    </button>
                    <button
                        type="submit"
                        disabled={!canSubmit}
                        className="ml-2 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white rounded-xl p-2 disabled:from-gray-800 disabled:to-gray-800 disabled:text-gray-600 transition-all flex items-center justify-center w-10 h-10 shrink-0 shadow-lg"
                    >
                        {isRunning ? <Loader2 className="w-5 h-5 animate-spin" /> : <Play className="w-4 h-4 ml-0.5" />}
                    </button>
                </div>
            </form>
        </div>
    );
}

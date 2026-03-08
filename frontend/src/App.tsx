import React from "react";
import { Composer } from "./components/Composer";
import { CodeViewer } from "./components/CodeViewer";
import { Viewport } from "./components/Viewport";
import { ActivityBar } from "./components/ActivityBar";
import { useAgentStream } from "./hooks/useAgentStream";

export default function App() {
    const { generate } = useAgentStream();

    return (
        <div className="flex h-screen bg-[#0f172a] text-slate-100 overflow-hidden font-sans">
            <ActivityBar />
            <div className="flex-1 flex flex-col min-w-0">
                <header className="h-14 border-b border-white/5 flex items-center px-6 shrink-0 bg-slate-900/50 backdrop-blur-md">
                    <h1 className="font-bold text-lg bg-gradient-to-r from-blue-400 via-indigo-300 to-purple-400 bg-clip-text text-transparent">
                        Blendsor <span className="text-xs text-indigo-400 font-mono tracking-widest uppercase ml-3">Agentic Engine</span>
                    </h1>
                </header>
                <div className="flex-1 flex flex-row overflow-hidden relative">
                    {/* Viewport & Prompt Area */}
                    <div className="flex-1 flex flex-col relative z-10 w-1/2">
                        <Viewport />
                        <Composer onSubmit={generate} />
                    </div>
                    {/* Live Code Area */}
                    <div className="w-1/2 flex flex-col z-20 shadow-2xl">
                        <CodeViewer />
                    </div>
                </div>
            </div>
        </div>
    );
}

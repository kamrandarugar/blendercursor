import React from "react";
import { useAgentStore } from "../../store/agentStore";

export function Viewport() {
    const { currentViewport } = useAgentStore();

    return (
        <div className="flex-1 bg-black relative flex items-center justify-center overflow-hidden">
            {currentViewport ? (
                <img
                    src={`data:image/png;base64,${currentViewport}`}
                    alt="Blendsor Viewport"
                    className="w-full h-full object-contain"
                />
            ) : (
                <div className="text-gray-600 flex flex-col items-center">
                    <svg className="w-16 h-16 mb-4 opacity-20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                    </svg>
                    <p className="text-sm">Viewport will appear here once generated</p>
                </div>
            )}
            <div className="absolute top-4 left-4 text-[10px] font-mono tracking-widest text-indigo-300 bg-indigo-900/40 border border-indigo-500/30 px-3 py-1.5 rounded-full shadow-lg backdrop-blur-md">
                GENERATIVE_OUTPUT
            </div>
        </div>
    );
}

import React from 'react';
import { ShieldCheck, HardDrive, Cpu, Trash2, Activity, Zap, Lock } from 'lucide-react';
import { SessionStats, EngineStatus } from '../types';

interface TopNavProps {
  stats: SessionStats | null;
  engineStatus: EngineStatus | null;
  onToggleEngine: (target: 'gemini' | 'local') => Promise<void>;
  onPurge: () => void;
  isPurging: boolean;
}

export const TopNav: React.FC<TopNavProps> = ({
  stats,
  engineStatus,
  onToggleEngine,
  onPurge,
  isPurging,
}) => {
  const isGemini = engineStatus?.engine === 'gemini';

  return (
    <header className="h-16 border-b border-white/10 bg-[#0f172a]/80 backdrop-blur-md px-6 flex items-center justify-between z-20">
      {/* Brand & Mode */}
      <div className="flex items-center space-x-3">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-cyan-400 p-[1px] shadow-lg shadow-indigo-500/20">
          <div className="w-full h-full bg-[#0b0f17] rounded-[11px] flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-indigo-400" />
          </div>
        </div>
        <div>
          <div className="flex items-center space-x-2">
            <span className="font-bold text-lg tracking-tight brand-font bg-gradient-to-r from-white via-slate-100 to-slate-400 bg-clip-text text-transparent">
              EphemLogixAI
            </span>
            <span className="px-2 py-0.5 text-[10px] font-semibold tracking-wider uppercase bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 rounded-full flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
              Zero-Persistence Enclave
            </span>
          </div>
          <p className="text-xs text-slate-400 font-mono">Volatile RAM Only • 8GB i3 Bounded</p>
        </div>
      </div>

      {/* Hardware & Telemetry Bar */}
      <div className="hidden lg:flex items-center space-x-6 px-4 py-1.5 rounded-xl bg-white/[0.03] border border-white/5 font-mono text-xs">
        <div className="flex items-center space-x-2 text-slate-300">
          <Cpu className="w-3.5 h-3.5 text-indigo-400" />
          <span>RAM: <strong className="text-white font-sans">{stats?.estimated_ram_kb || 0} KB</strong></span>
        </div>
        <div className="h-3 w-[1px] bg-white/10" />
        <div className="flex items-center space-x-2 text-slate-300">
          <HardDrive className="w-3.5 h-3.5 text-cyan-400" />
          <span>Disk Write: <strong className="text-emerald-400 font-sans">0.00 KB (Air-Gapped)</strong></span>
        </div>
        <div className="h-3 w-[1px] bg-white/10" />
        <div className="flex items-center space-x-2 text-slate-300">
          <Activity className="w-3.5 h-3.5 text-amber-400" />
          <span>PII Scrubbed: <strong className="text-white font-sans">{stats?.total_redactions || 0}</strong></span>
        </div>
      </div>

      {/* Engine Switcher & Actions */}
      <div className="flex items-center space-x-3">
        {/* Engine Toggle Button */}
        <button
          onClick={() => onToggleEngine(isGemini ? 'local' : 'gemini')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-all duration-200 flex items-center space-x-1.5 ${
            isGemini
              ? 'bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-300 border-indigo-500/30'
              : 'bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
          }`}
          title={
            isGemini
              ? 'Active: Google Gemini 2.5 Flash on Vertex AI (uses GCP cloud credits). Click to switch to 100% Free Offline Local RAM.'
              : 'Active: 100% Offline Local RAM RAG ($0.00 Cloud Cost). Click to switch to Gemini Flash on Vertex AI.'
          }
        >
          {isGemini ? (
            <>
              <Zap className="w-3.5 h-3.5 text-indigo-400 fill-indigo-400" />
              <span>Gemini 2.5 Flash <span className="text-[10px] text-indigo-400/80 font-mono">(Cloud Credits)</span></span>
            </>
          ) : (
            <>
              <Lock className="w-3.5 h-3.5 text-emerald-400" />
              <span>Offline Air-Gapped <span className="text-[10px] text-emerald-400/80 font-mono">($0.00 Cost)</span></span>
            </>
          )}
        </button>

        <button
          onClick={onPurge}
          disabled={isPurging}
          className="px-3.5 py-1.5 rounded-lg text-xs font-medium text-rose-300 bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/20 transition-all duration-200 flex items-center space-x-1.5 hover:shadow-lg hover:shadow-rose-500/10 active:scale-95 disabled:opacity-50"
          title="Instantly flush all in-memory vectors and documents to zeroes"
        >
          <Trash2 className="w-3.5 h-3.5" />
          <span>{isPurging ? 'Purging RAM...' : 'Purge Session'}</span>
        </button>
      </div>
    </header>
  );
};

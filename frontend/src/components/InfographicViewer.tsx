import React, { useState } from 'react';
import { Network, Copy, Check, Activity } from 'lucide-react';
import { MetricCard } from '../types';

interface InfographicViewerProps {
  mermaidCode?: string;
  metrics?: MetricCard[];
}

export const InfographicViewer: React.FC<InfographicViewerProps> = ({
  mermaidCode,
  metrics,
}) => {
  const [copied, setCopied] = useState(false);
  const [activeStep, setActiveStep] = useState(0);

  const defaultMetrics: MetricCard[] = metrics && metrics.length > 0 ? metrics : [
    { label: 'Autonomic Leverage', value: '80/20 Rule', desc: 'Parasympathetic Brake' },
    { label: 'Primary Mechanism', value: "Hebb's Law", desc: 'Fire Together, Wire Together' },
    { label: 'Protocol Steps', value: '4 Pillars', desc: 'F-E-E-D Framework' },
    { label: 'Grounded Evidence', value: 'Active RAM', desc: 'Zero Disk Persistence' },
  ];

  const flowchartSteps = [
    {
      num: '1',
      title: 'Focus Activation',
      tag: 'Frontal Lobes',
      desc: 'Conscious attention acts as an alert system, opening the neuroplastic gate for synaptic structural change.',
      color: 'from-indigo-500/20 to-indigo-600/10 border-indigo-500/30 text-indigo-300',
    },
    {
      num: '2',
      title: 'Deliberate Effort',
      tag: 'Off Autopilot',
      desc: 'Disengages default reactive circuits. Triggers dopamine and norepinephrine release to prime synaptic rewiring.',
      color: 'from-cyan-500/20 to-cyan-600/10 border-cyan-500/30 text-cyan-300',
    },
    {
      num: '3',
      title: 'Effortlessness',
      tag: 'Hebbian Consolidation',
      desc: 'Repetitive firing synchronizes neurons. The new response becomes an automated baseline routine.',
      color: 'from-emerald-500/20 to-emerald-600/10 border-emerald-500/30 text-emerald-300',
    },
    {
      num: '4',
      title: 'Determination',
      tag: 'Long-Term Retention',
      desc: 'Sustained practice prevents relapse into older, entrenched pathways of least resistance.',
      color: 'from-amber-500/20 to-amber-600/10 border-amber-500/30 text-amber-300',
    },
  ];

  const handleCopyMermaid = () => {
    if (!mermaidCode) return;
    navigator.clipboard.writeText(mermaidCode);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col h-full space-y-4">
      {/* Metric Cards Row */}
      <div className="grid grid-cols-2 gap-2">
        {defaultMetrics.map((m, idx) => (
          <div
            key={idx}
            className="p-3 rounded-xl bg-white/[0.03] border border-white/10 hover:border-white/20 transition flex flex-col justify-between"
          >
            <span className="text-[10px] text-slate-400 font-mono">{m.label}</span>
            <p className="text-sm font-bold text-white brand-font my-1 text-transparent bg-clip-text bg-gradient-to-r from-indigo-300 to-emerald-300">
              {m.value}
            </p>
            <span className="text-[10px] text-slate-400">{m.desc}</span>
          </div>
        ))}
      </div>

      {/* Interactive Visual Protocol Architecture */}
      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        <div className="p-3 rounded-xl bg-black/30 border border-white/10">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-1.5">
              <Activity className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-bold text-white brand-font">
                Neural Rewiring Protocol Pipeline
              </h4>
            </div>
            <span className="text-[10px] font-mono text-slate-400">Step-by-step loop</span>
          </div>

          <div className="space-y-2.5">
            {flowchartSteps.map((step, idx) => {
              const isActive = activeStep === idx;

              return (
                <div
                  key={idx}
                  onClick={() => setActiveStep(idx)}
                  className={`p-3 rounded-xl border cursor-pointer transition ${
                    isActive
                      ? `bg-gradient-to-r ${step.color} shadow-lg`
                      : 'bg-white/[0.02] border-white/5 hover:border-white/10 opacity-75'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-2">
                      <span className="w-5 h-5 rounded-full bg-white/10 text-white text-[10px] font-bold flex items-center justify-center">
                        {step.num}
                      </span>
                      <p className="text-xs font-bold text-white">{step.title}</p>
                    </div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-black/30 border border-white/10 text-slate-300">
                      {step.tag}
                    </span>
                  </div>

                  <p className="text-[11px] text-slate-300 leading-relaxed pl-7">
                    {step.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Mermaid Diagram Code & Diagram Structure */}
        {mermaidCode && (
          <div className="p-3 rounded-xl bg-black/40 border border-white/10">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-1.5">
                <Network className="w-3.5 h-3.5 text-indigo-400" />
                <span className="text-xs font-semibold text-white">Mermaid Concept Graph</span>
              </div>
              <button
                onClick={handleCopyMermaid}
                className="px-2 py-1 rounded-lg bg-white/5 hover:bg-white/10 text-slate-300 text-[10px] flex items-center gap-1 transition"
              >
                {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                {copied ? 'Copied' : 'Copy Graph'}
              </button>
            </div>
            <pre className="p-2.5 rounded-lg bg-black/60 border border-white/5 text-[10px] font-mono text-indigo-300/90 overflow-x-auto">
              {mermaidCode}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
};

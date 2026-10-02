import React, { useState } from 'react';
import { FileText, BookOpen, HelpCircle, Radio, Copy, Check, Sparkles } from 'lucide-react';
import { StudioArtifact } from '../types';

interface StudioPanelProps {
  onGenerate: (type: 'brief' | 'study_guide' | 'faq' | 'podcast') => Promise<void>;
  artifact: StudioArtifact | null;
  isSynthesizing: boolean;
  hasSources: boolean;
}

export const StudioPanel: React.FC<StudioPanelProps> = ({
  onGenerate,
  artifact,
  isSynthesizing,
  hasSources,
}) => {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState<'brief' | 'study_guide' | 'faq' | 'podcast'>('brief');

  const handleCopy = () => {
    if (!artifact) return;
    navigator.clipboard.writeText(artifact.content_markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleAction = async (type: 'brief' | 'study_guide' | 'faq' | 'podcast') => {
    setActiveTab(type);
    await onGenerate(type);
  };

  return (
    <aside className="w-96 border-l border-white/10 bg-[#0f172a]/40 flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-white/10 flex items-center justify-between">
        <div>
          <h2 className="font-semibold text-sm tracking-wide text-white brand-font flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-indigo-400" />
            <span>Studio Synthesis</span>
          </h2>
          <p className="text-xs text-slate-400">NotebookLM Deliverables</p>
        </div>
      </div>

      {/* Synthesis Action Cards */}
      <div className="p-3 grid grid-cols-2 gap-2 border-b border-white/5">
        <button
          onClick={() => handleAction('brief')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2.5 rounded-xl border text-left transition duration-150 disabled:opacity-40 flex flex-col gap-1.5 ${
            activeTab === 'brief'
              ? 'bg-indigo-600/15 border-indigo-500/40 text-indigo-300'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <FileText className="w-4 h-4 text-indigo-400" />
          <div>
            <p className="text-xs font-semibold">Executive Brief</p>
            <p className="text-[10px] text-slate-400">Key themes & findings</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('study_guide')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2.5 rounded-xl border text-left transition duration-150 disabled:opacity-40 flex flex-col gap-1.5 ${
            activeTab === 'study_guide'
              ? 'bg-indigo-600/15 border-indigo-500/40 text-indigo-300'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <BookOpen className="w-4 h-4 text-cyan-400" />
          <div>
            <p className="text-xs font-semibold">Study Guide</p>
            <p className="text-[10px] text-slate-400">Glossary & review quiz</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('faq')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2.5 rounded-xl border text-left transition duration-150 disabled:opacity-40 flex flex-col gap-1.5 ${
            activeTab === 'faq'
              ? 'bg-indigo-600/15 border-indigo-500/40 text-indigo-300'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <HelpCircle className="w-4 h-4 text-amber-400" />
          <div>
            <p className="text-xs font-semibold">Technical FAQ</p>
            <p className="text-[10px] text-slate-400">Cited Q&A matrix</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('podcast')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2.5 rounded-xl border text-left transition duration-150 disabled:opacity-40 flex flex-col gap-1.5 ${
            activeTab === 'podcast'
              ? 'bg-indigo-600/15 border-indigo-500/40 text-indigo-300'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <Radio className="w-4 h-4 text-emerald-400" />
          <div>
            <p className="text-xs font-semibold">Podcast Script</p>
            <p className="text-[10px] text-slate-400">2-Host deep dive</p>
          </div>
        </button>
      </div>

      {/* Artifact View Area */}
      <div className="flex-1 overflow-y-auto p-4 flex flex-col">
        {isSynthesizing ? (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-6 space-y-3">
            <div className="w-8 h-8 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
            <p className="text-xs font-medium text-slate-300">Synthesizing {activeTab.replace('_', ' ')} in RAM...</p>
            <p className="text-[11px] text-slate-500">Extracting grounded themes across sources</p>
          </div>
        ) : artifact ? (
          <div className="flex-1 flex flex-col space-y-3">
            <div className="flex items-center justify-between pb-2 border-b border-white/5">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-indigo-400 font-semibold">
                  {artifact.artifact_type.replace('_', ' ')}
                </span>
                <h3 className="text-sm font-bold text-white brand-font">{artifact.title}</h3>
              </div>
              <button
                onClick={handleCopy}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition flex items-center gap-1 text-xs"
                title="Copy markdown"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                <span className="text-[10px]">{copied ? 'Copied' : 'Copy'}</span>
              </button>
            </div>

            <div className="flex-1 overflow-y-auto bg-black/20 p-3 rounded-xl border border-white/5 text-xs text-slate-300 font-sans leading-relaxed whitespace-pre-wrap select-text">
              {artifact.content_markdown}
            </div>

            {artifact.sources_used.length > 0 && (
              <div className="pt-2 text-[10px] text-slate-400 font-mono">
                <span>Sources consulted: {artifact.sources_used.join(', ')}</span>
              </div>
            )}
          </div>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-6 text-slate-500">
            <Sparkles className="w-8 h-8 mx-auto mb-2 opacity-30" />
            <p className="text-xs font-medium">No studio artifact generated</p>
            <p className="text-[11px] text-slate-600 mt-1">
              Select one of the 4 cards above to produce an executive brief, study guide, FAQ, or podcast script.
            </p>
          </div>
        )}
      </div>
    </aside>
  );
};

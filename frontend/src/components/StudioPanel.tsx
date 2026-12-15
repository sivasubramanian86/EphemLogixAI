import React, { useState } from 'react';
import {
  FileText,
  BookOpen,
  Radio,
  Layers,
  Award,
  Activity,
  Copy,
  Check,
  Sparkles,
  Eye,
  FileCode,
} from 'lucide-react';
import { StudioArtifact, StudioArtifactType } from '../types';
import { FlashcardDeck } from './FlashcardDeck';
import { QuizRunner } from './QuizRunner';
import { PodcastPlayer } from './PodcastPlayer';
import { InfographicViewer } from './InfographicViewer';

interface StudioPanelProps {
  onGenerate: (type: StudioArtifactType) => Promise<void>;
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
  const [selectedType, setSelectedType] = useState<StudioArtifactType>('detailed_analysis');
  const [viewMode, setViewMode] = useState<'interactive' | 'markdown'>('interactive');

  const handleCopy = (content: string) => {
    navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleAction = async (type: StudioArtifactType) => {
    setSelectedType(type);
    setViewMode('interactive');
    await onGenerate(type);
  };

  const hasInteractiveWidget =
    artifact?.structured_data &&
    ((artifact.artifact_type === 'flashcards' && !!artifact.structured_data.cards) ||
      (artifact.artifact_type === 'quiz' && !!artifact.structured_data.questions) ||
      (artifact.artifact_type === 'podcast' && !!artifact.structured_data.dialogue) ||
      (artifact.artifact_type === 'infographic'));

  return (
    <aside className="w-[420px] border-l border-white/10 bg-[#0f172a]/50 flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="p-3.5 border-b border-white/10 flex items-center justify-between">
        <div>
          <h2 className="font-semibold text-sm tracking-wide text-white brand-font flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-indigo-400" />
            <span>Research Studio</span>
          </h2>
          <p className="text-[11px] text-slate-400">NotebookLM-Grade Zero-Persistence Deliverables</p>
        </div>

        {artifact && hasInteractiveWidget && (
          <div className="flex items-center gap-1 bg-white/5 p-0.5 rounded-lg border border-white/10">
            <button
              onClick={() => setViewMode('interactive')}
              className={`px-2 py-1 rounded text-[10px] font-medium transition flex items-center gap-1 ${
                viewMode === 'interactive'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              }`}
              title="Interactive UI"
            >
              <Eye className="w-3 h-3" /> Widget
            </button>
            <button
              onClick={() => setViewMode('markdown')}
              className={`px-2 py-1 rounded text-[10px] font-medium transition flex items-center gap-1 ${
                viewMode === 'markdown'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              }`}
              title="Raw Markdown"
            >
              <FileCode className="w-3 h-3" /> Text
            </button>
          </div>
        )}
      </div>

      {/* Synthesis Deliverable Action Cards */}
      <div className="p-3 grid grid-cols-3 gap-1.5 border-b border-white/5">
        <button
          onClick={() => handleAction('detailed_analysis')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2 rounded-xl border text-left transition disabled:opacity-40 flex flex-col gap-1 ${
            selectedType === 'detailed_analysis'
              ? 'bg-indigo-600/20 border-indigo-500/50 text-indigo-200'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <FileText className="w-3.5 h-3.5 text-indigo-400" />
          <div>
            <p className="text-[11px] font-semibold">Detailed Analysis</p>
            <p className="text-[9px] text-slate-400">Pareto 80/20 & Thesis</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('flashcards')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2 rounded-xl border text-left transition disabled:opacity-40 flex flex-col gap-1 ${
            selectedType === 'flashcards'
              ? 'bg-indigo-600/20 border-indigo-500/50 text-indigo-200'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <Layers className="w-3.5 h-3.5 text-cyan-400" />
          <div>
            <p className="text-[11px] font-semibold">Flashcards</p>
            <p className="text-[9px] text-slate-400">3D Active Recall</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('quiz')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2 rounded-xl border text-left transition disabled:opacity-40 flex flex-col gap-1 ${
            selectedType === 'quiz'
              ? 'bg-indigo-600/20 border-indigo-500/50 text-indigo-200'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <Award className="w-3.5 h-3.5 text-amber-400" />
          <div>
            <p className="text-[11px] font-semibold">Mastery Quiz</p>
            <p className="text-[9px] text-slate-400">Interactive Tests</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('podcast')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2 rounded-xl border text-left transition disabled:opacity-40 flex flex-col gap-1 ${
            selectedType === 'podcast'
              ? 'bg-indigo-600/20 border-indigo-500/50 text-indigo-200'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <Radio className="w-3.5 h-3.5 text-emerald-400" />
          <div>
            <p className="text-[11px] font-semibold">Audio Overview</p>
            <p className="text-[9px] text-slate-400">2-Host Deep Dive</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('infographic')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2 rounded-xl border text-left transition disabled:opacity-40 flex flex-col gap-1 ${
            selectedType === 'infographic'
              ? 'bg-indigo-600/20 border-indigo-500/50 text-indigo-200'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <Activity className="w-3.5 h-3.5 text-purple-400" />
          <div>
            <p className="text-[11px] font-semibold">Infographic</p>
            <p className="text-[9px] text-slate-400">Architecture Flow</p>
          </div>
        </button>

        <button
          onClick={() => handleAction('study_guide')}
          disabled={!hasSources || isSynthesizing}
          className={`p-2 rounded-xl border text-left transition disabled:opacity-40 flex flex-col gap-1 ${
            selectedType === 'study_guide'
              ? 'bg-indigo-600/20 border-indigo-500/50 text-indigo-200'
              : 'bg-white/[0.02] border-white/5 text-slate-300 hover:border-white/20'
          }`}
        >
          <BookOpen className="w-3.5 h-3.5 text-pink-400" />
          <div>
            <p className="text-[11px] font-semibold">Study Guide</p>
            <p className="text-[9px] text-slate-400">Glossary & FAQs</p>
          </div>
        </button>
      </div>

      {/* Artifact View Area */}
      <div className="flex-1 overflow-y-auto p-4 flex flex-col">
        {isSynthesizing ? (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-6 space-y-3">
            <div className="w-8 h-8 rounded-full border-2 border-indigo-500 border-t-transparent animate-spin" />
            <p className="text-xs font-medium text-slate-200">
              Synthesizing {selectedType.replace('_', ' ')} in RAM...
            </p>
            <p className="text-[11px] text-slate-500">
              Analyzing in-memory vector index and extracting grounded concepts
            </p>
          </div>
        ) : artifact ? (
          <div className="flex-1 flex flex-col space-y-3 h-full">
            {/* Artifact Title & Provenance Bar */}
            <div className="flex items-center justify-between pb-2 border-b border-white/5">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-indigo-400 font-semibold">
                  {artifact.artifact_type.replace('_', ' ')}
                </span>
                <h3 className="text-xs font-bold text-white brand-font">{artifact.title}</h3>
              </div>
              <button
                onClick={() => handleCopy(artifact.content_markdown)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition flex items-center gap-1 text-xs"
                title="Copy markdown content"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                <span className="text-[10px]">{copied ? 'Copied' : 'Copy'}</span>
              </button>
            </div>

            {/* Interactive Widget or Markdown Text */}
            <div className="flex-1 overflow-hidden flex flex-col">
              {viewMode === 'interactive' && artifact.structured_data ? (
                <>
                  {artifact.artifact_type === 'flashcards' && artifact.structured_data.cards && (
                    <FlashcardDeck cards={artifact.structured_data.cards} />
                  )}

                  {artifact.artifact_type === 'quiz' && artifact.structured_data.questions && (
                    <QuizRunner questions={artifact.structured_data.questions} />
                  )}

                  {artifact.artifact_type === 'podcast' && artifact.structured_data.dialogue && (
                    <PodcastPlayer dialogue={artifact.structured_data.dialogue} />
                  )}

                  {artifact.artifact_type === 'infographic' && (
                    <InfographicViewer
                      mermaidCode={artifact.structured_data.mermaid}
                      metrics={artifact.structured_data.metrics}
                    />
                  )}

                  {artifact.artifact_type !== 'flashcards' &&
                    artifact.artifact_type !== 'quiz' &&
                    artifact.artifact_type !== 'podcast' &&
                    artifact.artifact_type !== 'infographic' && (
                      <div className="flex-1 overflow-y-auto bg-black/20 p-3 rounded-xl border border-white/5 text-xs text-slate-300 font-sans leading-relaxed whitespace-pre-wrap select-text">
                        {artifact.content_markdown}
                      </div>
                    )}
                </>
              ) : (
                <div className="flex-1 overflow-y-auto bg-black/20 p-3 rounded-xl border border-white/5 text-xs text-slate-300 font-sans leading-relaxed whitespace-pre-wrap select-text">
                  {artifact.content_markdown}
                </div>
              )}
            </div>

            {artifact.sources_used.length > 0 && (
              <div className="pt-2 text-[10px] text-slate-400 font-mono flex items-center justify-between border-t border-white/5">
                <span>Sources: {artifact.sources_used.join(', ')}</span>
                <span className="text-emerald-400">Zero-Persistence Active</span>
              </div>
            )}
          </div>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-6 text-slate-500">
            <Sparkles className="w-8 h-8 mx-auto mb-2 opacity-30 text-indigo-400" />
            <p className="text-xs font-semibold text-slate-300">Generate NotebookLM Deliverables</p>
            <p className="text-[11px] text-slate-500 mt-1 max-w-xs">
              Select one of the 6 options above to synthesize Detailed Analysis, Flashcards, Quiz, Audio Overview, Infographic, or Study Guide directly from memory.
            </p>
          </div>
        )}
      </div>
    </aside>
  );
};

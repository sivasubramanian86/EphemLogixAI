import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Sparkles, BookOpen, Clock, ShieldCheck, HelpCircle } from 'lucide-react';
import { ChatMessage, CitationItem, SurgicalCategory } from '../types';

interface ChatStudioProps {
  messages: ChatMessage[];
  onSendMessage: (query: string) => Promise<void>;
  isLoading: boolean;
  hasSources: boolean;
  surgicalCategories?: SurgicalCategory[];
}

export const ChatStudio: React.FC<ChatStudioProps> = ({
  messages,
  onSendMessage,
  isLoading,
  hasSources,
  surgicalCategories,
}) => {
  const [input, setInput] = useState('');
  const [activeCitation, setActiveCitation] = useState<CitationItem | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    onSendMessage(input.trim());
    setInput('');
  };

  const handleCitationClick = (citation: CitationItem) => {
    setActiveCitation((prev) => (prev?.chunk_id === citation.chunk_id ? null : citation));
  };

  // Render text with clickable citation pills [1], [2]
  const renderMessageContent = (text: string, citations?: CitationItem[]) => {
    if (!citations || citations.length === 0) {
      return <p className="whitespace-pre-wrap leading-relaxed">{text}</p>;
    }

    const parts = text.split(/(\[\d+\])/g);
    return (
      <div className="whitespace-pre-wrap leading-relaxed space-y-2">
        {parts.map((part, i) => {
          const match = part.match(/\[(\d+)\]/);
          if (match) {
            const citeIndex = parseInt(match[1], 10);
            const citation = citations.find((c) => c.index === citeIndex);
            if (citation) {
              return (
                <button
                  key={i}
                  onClick={() => handleCitationClick(citation)}
                  className="citation-pill inline-flex items-center gap-1 font-mono text-[11px] bg-indigo-500/20 hover:bg-indigo-500/40 text-indigo-300 border border-indigo-500/40 rounded px-1.5 py-0.5 mx-0.5 align-baseline transition-all active:scale-95"
                  title={`Source: ${citation.source_name} (Page ${citation.page_number})`}
                >
                  [{citeIndex}]
                </button>
              );
            }
          }
          return <span key={i}>{part}</span>;
        })}
      </div>
    );
  };

  return (
    <main className="flex-1 flex flex-col h-full bg-[#0b0f17] relative overflow-hidden">
      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center max-w-2xl mx-auto py-12">
            <div className="w-14 h-14 rounded-2xl bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center mb-4 text-indigo-400">
              <Sparkles className="w-7 h-7" />
            </div>
            <h2 className="text-xl font-bold brand-font text-white mb-2">
              Surgical Document Intelligence Studio
            </h2>
            <p className="text-xs text-slate-400 mb-6 leading-relaxed max-w-lg">
              Documents are processed directly in volatile memory with zero disk retention.
              Execute deep surgical analyses with exact page citations.
            </p>

            {hasSources ? (
              <div className="w-full space-y-4">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider font-mono">
                    Surgical Prompt Battery (One-Click Analysis)
                  </p>
                  <span className="text-[10px] text-indigo-400 font-mono">Click to execute instantly</span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-left">
                  {(surgicalCategories && surgicalCategories.length > 0
                    ? surgicalCategories.flatMap((cat) => cat.prompts)
                    : [
                        { id: '1', label: 'Chapter Blueprint & TOC', query: 'How many chapters in this book and list chapter names with page numbers?' },
                        { id: '2', label: 'Executive Key Takeaways', query: 'What are the key takeaways from this book?' },
                        { id: '3', label: '80/20 Leverage Rule', query: 'What is the 80/20 rule of this book: the 20% of concepts that yield 80% of results?' },
                        { id: '4', label: 'List All 100 Companies', query: 'List all 100 companies or key entities mentioned in this document with their exact page citations and metrics?' },
                        { id: '5', label: 'Critical Verdict: Worth Reading?', query: 'Is this book worth reading, who should read it, and what are the main caveats?' },
                        { id: '6', label: 'Core Frameworks & Formulas', query: 'What are the core frameworks, mental models, or formulas defined in this book?' },
                      ]
                  ).map((prompt, idx) => (
                    <button
                      key={idx}
                      onClick={() => onSendMessage(prompt.query)}
                      className="p-3 text-xs rounded-xl bg-white/[0.03] hover:bg-indigo-600/15 border border-white/5 hover:border-indigo-500/30 text-slate-300 transition text-left flex items-start justify-between group"
                    >
                      <div className="pr-2">
                        <span className="font-medium text-slate-200 block mb-0.5">{prompt.label}</span>
                        <span className="text-[11px] text-slate-500 line-clamp-1 group-hover:text-slate-400">"{prompt.query}"</span>
                      </div>
                      <Send className="w-3.5 h-3.5 text-slate-500 group-hover:text-indigo-400 transition shrink-0 mt-0.5" />
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs flex items-center gap-2">
                <HelpCircle className="w-4 h-4 shrink-0" />
                <span>Upload a document in the left sidebar to activate grounded search.</span>
              </div>
            )}
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-3 max-w-3xl ${
                msg.sender === 'user' ? 'ml-auto flex-row-reverse' : 'mr-auto'
              }`}
            >
              {/* Avatar */}
              <div
                className={`w-8 h-8 rounded-lg shrink-0 flex items-center justify-center text-xs font-bold ${
                  msg.sender === 'user'
                    ? 'bg-slate-700 text-slate-200'
                    : 'bg-indigo-600/20 text-indigo-400 border border-indigo-500/30'
                }`}
              >
                {msg.sender === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              {/* Message Bubble */}
              <div className="space-y-2 max-w-[85%]">
                <div
                  className={`p-4 rounded-2xl text-xs ${
                    msg.sender === 'user'
                      ? 'bg-indigo-600 text-white rounded-tr-none'
                      : 'glass-panel text-slate-200 rounded-tl-none border border-white/10'
                  }`}
                >
                  {renderMessageContent(msg.text, msg.citations)}
                </div>

                {/* Grounding & Verification Footer (Assistant Only) */}
                {msg.sender === 'assistant' && (
                  <div className="flex flex-wrap items-center gap-3 px-1 text-[10px] text-slate-400 font-mono">
                    {msg.confidence !== undefined && (
                      <span className="flex items-center gap-1 text-emerald-400">
                        <ShieldCheck className="w-3 h-3" />
                        Confidence: {(msg.confidence * 100).toFixed(0)}%
                      </span>
                    )}
                    {msg.latencyMs !== undefined && (
                      <span className="flex items-center gap-1 text-slate-400">
                        <Clock className="w-3 h-3" />
                        {msg.latencyMs}ms
                      </span>
                    )}
                    {msg.model && (
                      <span className="text-slate-500">
                        Engine: {msg.model}
                      </span>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {/* Loading Spinner */}
        {isLoading && (
          <div className="flex gap-3 max-w-3xl mr-auto">
            <div className="w-8 h-8 rounded-lg bg-indigo-600/20 text-indigo-400 border border-indigo-500/30 flex items-center justify-center">
              <Bot className="w-4 h-4 animate-pulse" />
            </div>
            <div className="glass-panel p-4 rounded-2xl rounded-tl-none border border-white/10 text-xs text-slate-400 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-indigo-400 animate-ping"></span>
              <span>Evaluating in-memory vector embeddings...</span>
            </div>
          </div>
        )}

        <div ref={scrollRef} />
      </div>

      {/* Floating Citation Tooltip / Drawer */}
      {activeCitation && (
        <div className="mx-6 mb-3 p-3.5 rounded-xl bg-[#1e293b] border border-indigo-500/30 shadow-xl text-xs animate-in fade-in slide-in-from-bottom-2">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-2 font-mono text-[11px] text-indigo-300">
              <BookOpen className="w-3.5 h-3.5 text-indigo-400" />
              <span className="font-semibold">[{activeCitation.index}] {activeCitation.source_name}</span>
              <span>• Page {activeCitation.page_number}</span>
            </div>
            <button
              onClick={() => setActiveCitation(null)}
              className="text-slate-400 hover:text-white text-xs px-1"
            >
              ✕
            </button>
          </div>
          <p className="text-slate-200 text-xs italic bg-black/20 p-2 rounded border border-white/5 font-sans leading-relaxed">
            "{activeCitation.snippet}"
          </p>
        </div>
      )}

      {/* Quick Surgical Prompts Bar */}
      {hasSources && (
        <div className="px-4 py-2 bg-[#0b0f17]/90 border-t border-white/5 flex items-center gap-1.5 overflow-x-auto no-scrollbar text-xs">
          <span className="text-[10px] uppercase font-mono text-slate-500 shrink-0 font-semibold flex items-center gap-1">
            <Sparkles className="w-3 h-3 text-indigo-400" />
            Surgical:
          </span>
          {[
            { label: 'Chapters & TOC', query: 'How many chapters in this book and list chapter names with page numbers?' },
            { label: 'Key Takeaways', query: 'What are the key takeaways from this book?' },
            { label: '80/20 Rule', query: 'What is the 80/20 rule of this book: the 20% of concepts that yield 80% of results?' },
            { label: 'List All 100 Companies', query: 'List all 100 companies or key entities mentioned in this document with their exact page citations and metrics?' },
            { label: 'Is It Worth Reading?', query: 'Is this book worth reading, who should read it, and what are the main caveats?' },
            { label: 'Core Frameworks', query: 'What are the core frameworks, mental models, or formulas defined in this book?' },
          ].map((item, idx) => (
            <button
              key={idx}
              onClick={() => onSendMessage(item.query)}
              disabled={isLoading}
              className="shrink-0 px-2.5 py-1 rounded-full bg-white/[0.04] hover:bg-indigo-600/20 text-slate-300 hover:text-indigo-200 border border-white/10 hover:border-indigo-500/30 text-[11px] transition active:scale-95 disabled:opacity-40"
            >
              {item.label}
            </button>
          ))}
        </div>
      )}

      {/* Input Form */}
      <div className="p-4 border-t border-white/10 bg-[#0f172a]/60 backdrop-blur-md">
        <form onSubmit={handleSubmit} className="relative flex items-center">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              hasSources
                ? "Ask a question about the active sources... (Enter to send)"
                : "Upload sources in the left sidebar to start..."
            }
            disabled={!hasSources || isLoading}
            className="w-full bg-[#111827] border border-white/10 rounded-xl px-4 py-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 disabled:opacity-40 pr-12 transition shadow-inner font-sans"
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading || !hasSources}
            className="absolute right-2 p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-30 transition shadow-md shadow-indigo-600/30 active:scale-95"
          >
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
      </div>
    </main>
  );
};

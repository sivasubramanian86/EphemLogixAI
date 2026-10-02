import React, { useState } from 'react';
import { Layers, RotateCcw, ChevronLeft, ChevronRight, Shuffle, Sparkles, BookOpen } from 'lucide-react';
import { FlashcardItem } from '../types';

interface FlashcardDeckProps {
  cards: FlashcardItem[];
}

export const FlashcardDeck: React.FC<FlashcardDeckProps> = ({ cards }) => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [deck, setDeck] = useState<FlashcardItem[]>(cards);

  if (!deck || deck.length === 0) {
    return (
      <div className="p-6 text-center text-slate-400 text-xs">
        No flashcards available in this artifact.
      </div>
    );
  }

  const currentCard = deck[currentIndex];

  const handleNext = () => {
    setIsFlipped(false);
    setCurrentIndex((prev) => (prev + 1) % deck.length);
  };

  const handlePrev = () => {
    setIsFlipped(false);
    setCurrentIndex((prev) => (prev - 1 + deck.length) % deck.length);
  };

  const handleShuffle = () => {
    setIsFlipped(false);
    const shuffled = [...deck].sort(() => Math.random() - 0.5);
    setDeck(shuffled);
    setCurrentIndex(0);
  };

  const handleReset = () => {
    setIsFlipped(false);
    setDeck(cards);
    setCurrentIndex(0);
  };

  return (
    <div className="flex flex-col h-full space-y-4">
      {/* Header bar */}
      <div className="flex items-center justify-between px-1">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
            {currentCard.category}
          </span>
          <span className="text-[11px] text-slate-400 font-mono">
            {currentIndex + 1} / {deck.length}
          </span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={handleShuffle}
            title="Shuffle deck"
            className="p-1 rounded text-slate-400 hover:text-white hover:bg-white/5 transition"
          >
            <Shuffle className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={handleReset}
            title="Reset deck"
            className="p-1 rounded text-slate-400 hover:text-white hover:bg-white/5 transition"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* 3D Flip Card Container */}
      <div
        onClick={() => setIsFlipped(!isFlipped)}
        className="perspective-1000 relative flex-1 min-h-[220px] cursor-pointer group"
      >
        <div
          className={`w-full h-full transition-transform duration-500 transform-style-3d relative rounded-2xl border border-white/10 ${
            isFlipped ? 'rotate-y-180' : ''
          }`}
        >
          {/* Card Front */}
          <div className="backface-hidden absolute inset-0 bg-gradient-to-br from-[#1e1b4b]/80 via-[#0f172a] to-[#1e293b]/90 p-5 rounded-2xl flex flex-col justify-between shadow-xl border border-indigo-500/20">
            <div className="flex items-center justify-between text-indigo-400">
              <span className="text-[10px] font-mono uppercase tracking-widest flex items-center gap-1">
                <Sparkles className="w-3 h-3" /> Prompt / Question
              </span>
              <span className="text-[10px] text-slate-500">Click to flip</span>
            </div>

            <div className="my-auto text-center px-2">
              <p className="text-sm font-semibold text-white leading-relaxed font-sans">
                {currentCard.front}
              </p>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-white/5 text-[10px] text-slate-400">
              <span className="flex items-center gap-1 font-mono">
                <BookOpen className="w-3 h-3 text-indigo-400" />
                Source: Page {currentCard.page}
              </span>
              <span className="text-indigo-400 group-hover:underline">Tap to reveal answer &rarr;</span>
            </div>
          </div>

          {/* Card Back */}
          <div className="backface-hidden rotate-y-180 absolute inset-0 bg-gradient-to-br from-[#064e3b]/80 via-[#0f172a] to-[#1e293b]/90 p-5 rounded-2xl flex flex-col justify-between shadow-xl border border-emerald-500/20">
            <div className="flex items-center justify-between text-emerald-400">
              <span className="text-[10px] font-mono uppercase tracking-widest flex items-center gap-1">
                <Layers className="w-3 h-3" /> Grounded Evidence
              </span>
              <span className="text-[10px] text-slate-500">Click to flip back</span>
            </div>

            <div className="my-auto text-center px-2">
              <p className="text-xs text-emerald-100/90 leading-relaxed font-sans">
                {currentCard.back}
              </p>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-white/5 text-[10px] text-slate-400">
              <span className="font-mono text-emerald-400 font-semibold">
                Citation: {currentCard.citation}
              </span>
              <span className="text-slate-500">&larr; Back to question</span>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation Controls */}
      <div className="flex items-center justify-between pt-1">
        <button
          onClick={handlePrev}
          className="px-3 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 text-slate-200 text-xs font-medium flex items-center gap-1 transition"
        >
          <ChevronLeft className="w-3.5 h-3.5" /> Prev
        </button>

        <button
          onClick={() => setIsFlipped(!isFlipped)}
          className="px-4 py-1.5 rounded-xl bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-200 text-xs font-semibold border border-indigo-500/40 transition"
        >
          {isFlipped ? 'Show Question' : 'Reveal Answer'}
        </button>

        <button
          onClick={handleNext}
          className="px-3 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 text-slate-200 text-xs font-medium flex items-center gap-1 transition"
        >
          Next <ChevronRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};

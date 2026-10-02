import React, { useState } from 'react';
import { CheckCircle2, XCircle, HelpCircle, RotateCcw, Award, BookOpen } from 'lucide-react';
import { QuizQuestion } from '../types';

interface QuizRunnerProps {
  questions: QuizQuestion[];
}

export const QuizRunner: React.FC<QuizRunnerProps> = ({ questions }) => {
  const [selectedAnswers, setSelectedAnswers] = useState<Record<number, number>>({});
  const [showExplanations, setShowExplanations] = useState<Record<number, boolean>>({});

  if (!questions || questions.length === 0) {
    return (
      <div className="p-6 text-center text-slate-400 text-xs">
        No quiz questions available in this artifact.
      </div>
    );
  }

  const handleSelectOption = (questionId: number, optionIdx: number) => {
    if (selectedAnswers[questionId] !== undefined) return; // Prevent changing after answered
    setSelectedAnswers((prev) => ({ ...prev, [questionId]: optionIdx }));
    // Auto show explanation after selection
    setShowExplanations((prev) => ({ ...prev, [questionId]: true }));
  };

  const handleReset = () => {
    setSelectedAnswers({});
    setShowExplanations({});
  };

  // Calculate score
  const totalQuestions = questions.length;
  const answeredCount = Object.keys(selectedAnswers).length;
  const correctCount = questions.reduce((acc, q) => {
    return acc + (selectedAnswers[q.id] === q.correct_idx ? 1 : 0);
  }, 0);

  return (
    <div className="flex flex-col h-full space-y-4">
      {/* Quiz Progress & Score Header */}
      <div className="p-3 rounded-xl bg-white/[0.03] border border-white/10 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Award className="w-4 h-4 text-amber-400" />
          <div>
            <p className="text-xs font-semibold text-white">Mastery Assessment</p>
            <p className="text-[10px] text-slate-400">
              {answeredCount === 0
                ? 'Select an option to test your comprehension'
                : `${correctCount} of ${totalQuestions} correct (${Math.round((correctCount / totalQuestions) * 100)}%)`}
            </p>
          </div>
        </div>

        <button
          onClick={handleReset}
          className="px-2 py-1 rounded-lg bg-white/5 hover:bg-white/10 text-slate-300 text-[10px] flex items-center gap-1 transition"
        >
          <RotateCcw className="w-3 h-3" /> Reset
        </button>
      </div>

      {/* Questions List */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-1">
        {questions.map((q, qIndex) => {
          const userAnswer = selectedAnswers[q.id];
          const hasAnswered = userAnswer !== undefined;
          const isCorrect = hasAnswered && userAnswer === q.correct_idx;

          return (
            <div
              key={q.id}
              className={`p-3.5 rounded-xl border transition ${
                hasAnswered
                  ? isCorrect
                    ? 'bg-emerald-950/20 border-emerald-500/30'
                    : 'bg-rose-950/20 border-rose-500/30'
                  : 'bg-white/[0.02] border-white/5 hover:border-white/10'
              }`}
            >
              {/* Question Header */}
              <div className="flex items-start gap-2 mb-2.5">
                <span className="w-5 h-5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 text-[10px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                  {qIndex + 1}
                </span>
                <p className="text-xs font-semibold text-white leading-snug">
                  {q.question}
                </p>
              </div>

              {/* Options */}
              <div className="space-y-1.5 pl-7">
                {q.options.map((option, optIdx) => {
                  const isSelected = userAnswer === optIdx;
                  const isThisCorrect = optIdx === q.correct_idx;

                  let optClass = 'bg-white/[0.03] border-white/5 text-slate-300 hover:bg-white/10';

                  if (hasAnswered) {
                    if (isThisCorrect) {
                      optClass = 'bg-emerald-600/20 border-emerald-500/50 text-emerald-200 font-medium';
                    } else if (isSelected && !isThisCorrect) {
                      optClass = 'bg-rose-600/20 border-rose-500/50 text-rose-200';
                    } else {
                      optClass = 'bg-white/[0.01] border-white/5 text-slate-500 opacity-60';
                    }
                  }

                  return (
                    <button
                      key={optIdx}
                      onClick={() => handleSelectOption(q.id, optIdx)}
                      disabled={hasAnswered}
                      className={`w-full p-2 rounded-lg border text-left text-xs transition flex items-center justify-between gap-2 ${optClass}`}
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-mono opacity-70">
                          {String.fromCharCode(65 + optIdx)})
                        </span>
                        <span>{option}</span>
                      </div>

                      {hasAnswered && (
                        <span>
                          {isThisCorrect ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                          ) : isSelected ? (
                            <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                          ) : null}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>

              {/* Explanation & Citation */}
              {showExplanations[q.id] && (
                <div className="mt-3 ml-7 p-2.5 rounded-lg bg-black/30 border border-white/10 text-[11px] leading-relaxed">
                  <div className="flex items-center gap-1 font-semibold mb-1 text-slate-300">
                    <HelpCircle className="w-3.5 h-3.5 text-indigo-400" />
                    <span>Explanation</span>
                  </div>
                  <p className="text-slate-300">{q.explanation}</p>
                  <div className="mt-1.5 pt-1.5 border-t border-white/5 flex items-center gap-1 font-mono text-[10px] text-indigo-400">
                    <BookOpen className="w-3 h-3" />
                    <span>Provenance Citation: Page {q.page}</span>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

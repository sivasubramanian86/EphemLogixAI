import React, { useState, useEffect, useRef } from 'react';
import { Play, Pause, RotateCcw, Mic, Radio, Gauge } from 'lucide-react';
import { DialogueTurn } from '../types';

interface PodcastPlayerProps {
  dialogue: DialogueTurn[];
}

export const PodcastPlayer: React.FC<PodcastPlayerProps> = ({ dialogue }) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTurnIndex, setCurrentTurnIndex] = useState(0);
  const [playbackSpeed, setPlaybackSpeed] = useState(1.0);
  const dialogueEndRef = useRef<HTMLDivElement>(null);
  const isPlayingRef = useRef(false);

  isPlayingRef.current = isPlaying;

  // Stop speech when component unmounts
  useEffect(() => {
    return () => {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const playTurn = (index: number) => {
    if (!('speechSynthesis' in window)) {
      alert('Speech synthesis is not supported in this browser.');
      return;
    }

    if (index >= dialogue.length) {
      setIsPlaying(false);
      setCurrentTurnIndex(0);
      return;
    }

    setCurrentTurnIndex(index);
    const turn = dialogue[index];
    const utterance = new SpeechSynthesisUtterance(turn.text);

    // Differentiate hosts Alex (Lead) vs Sam (Co-Host)
    const isAlex = turn.speaker.toLowerCase().includes('alex');
    utterance.rate = playbackSpeed;
    utterance.pitch = isAlex ? 0.95 : 1.25; // Distinct host pitch profiles

    // Select available system voices if available
    const voices = window.speechSynthesis.getVoices();
    if (voices.length > 0) {
      if (isAlex) {
        const maleVoice = voices.find(
          (v) => v.lang.startsWith('en') && (v.name.includes('David') || v.name.includes('Male'))
        );
        if (maleVoice) utterance.voice = maleVoice;
      } else {
        const femaleVoice = voices.find(
          (v) => v.lang.startsWith('en') && (v.name.includes('Zira') || v.name.includes('Female'))
        );
        if (femaleVoice) utterance.voice = femaleVoice;
      }
    }

    utterance.onend = () => {
      if (isPlayingRef.current) {
        playTurn(index + 1);
      }
    };

    utterance.onerror = () => {
      setIsPlaying(false);
    };

    window.speechSynthesis.speak(utterance);
  };

  const handlePlay = () => {
    if (isPlaying) {
      window.speechSynthesis.pause();
      setIsPlaying(false);
    } else {
      if (window.speechSynthesis.paused) {
        window.speechSynthesis.resume();
      } else {
        window.speechSynthesis.cancel();
        playTurn(currentTurnIndex);
      }
      setIsPlaying(true);
    }
  };

  const handleReset = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setIsPlaying(false);
    setCurrentTurnIndex(0);
  };

  const handleSpeedToggle = () => {
    const speeds = [1.0, 1.2, 0.9];
    const nextSpeed = speeds[(speeds.indexOf(playbackSpeed) + 1) % speeds.length];
    setPlaybackSpeed(nextSpeed);
    if (isPlaying) {
      window.speechSynthesis.cancel();
      playTurn(currentTurnIndex);
    }
  };

  if (!dialogue || dialogue.length === 0) {
    return (
      <div className="p-6 text-center text-slate-400 text-xs">
        No podcast dialogue available in this artifact.
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full space-y-3">
      {/* Player Controller Bar */}
      <div className="p-3 rounded-xl bg-gradient-to-r from-emerald-950/40 via-indigo-950/40 to-slate-900 border border-emerald-500/20 flex items-center justify-between shadow-lg">
        <div className="flex items-center gap-3">
          <button
            onClick={handlePlay}
            className="w-10 h-10 rounded-full bg-emerald-500 hover:bg-emerald-400 text-slate-950 flex items-center justify-center shadow-lg transition active:scale-95"
            title={isPlaying ? 'Pause' : 'Play audio deep dive'}
          >
            {isPlaying ? <Pause className="w-4 h-4 fill-slate-950" /> : <Play className="w-4 h-4 fill-slate-950 ml-0.5" />}
          </button>

          <div>
            <div className="flex items-center gap-1.5">
              <Radio className="w-3.5 h-3.5 text-emerald-400 animate-pulse" />
              <p className="text-xs font-bold text-white brand-font">Audio Deep Dive</p>
            </div>
            <p className="text-[10px] text-slate-400">
              {isPlaying ? 'Synthesizing offline browser speech...' : 'Click play to start 2-host overview'}
            </p>
          </div>
        </div>

        {/* Audio Equalizer & Speed Controls */}
        <div className="flex items-center gap-2">
          {isPlaying && (
            <div className="flex items-end gap-0.5 h-4 px-2">
              <span className="w-1 bg-emerald-400 rounded-full eq-bar-1" />
              <span className="w-1 bg-indigo-400 rounded-full eq-bar-2" />
              <span className="w-1 bg-emerald-400 rounded-full eq-bar-3" />
              <span className="w-1 bg-cyan-400 rounded-full eq-bar-4" />
            </div>
          )}

          <button
            onClick={handleSpeedToggle}
            className="px-2 py-1 rounded-lg bg-white/5 hover:bg-white/10 text-slate-300 text-[10px] font-mono flex items-center gap-1 transition"
            title="Adjust speech rate"
          >
            <Gauge className="w-3 h-3 text-indigo-400" />
            {playbackSpeed}x
          </button>

          <button
            onClick={handleReset}
            className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-slate-400 hover:text-white transition"
            title="Reset to beginning"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Real-time Dialogue Script */}
      <div className="flex-1 overflow-y-auto space-y-2.5 pr-1 font-sans">
        {dialogue.map((turn, idx) => {
          const isCurrent = isPlaying && currentTurnIndex === idx;
          const isAlex = turn.speaker.toLowerCase().includes('alex');

          return (
            <div
              key={idx}
              className={`p-3 rounded-xl border transition duration-200 ${
                isCurrent
                  ? isAlex
                    ? 'bg-indigo-950/40 border-indigo-500/60 shadow-[0_0_15px_rgba(99,102,241,0.2)]'
                    : 'bg-emerald-950/40 border-emerald-500/60 shadow-[0_0_15px_rgba(16,185,129,0.2)]'
                  : 'bg-white/[0.02] border-white/5 opacity-80 hover:opacity-100'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span
                  className={`text-[10px] font-mono font-bold uppercase tracking-wider px-2 py-0.5 rounded-md ${
                    isAlex
                      ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                      : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                  }`}
                >
                  {turn.speaker} {isAlex ? '(Lead Host)' : '(Co-Host)'}
                </span>

                {isCurrent && (
                  <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-mono animate-pulse">
                    <Mic className="w-3 h-3" /> Speaking...
                  </span>
                )}
              </div>

              <p className="text-xs text-slate-200 leading-relaxed pl-1">
                {turn.text}
              </p>
            </div>
          );
        })}
        <div ref={dialogueEndRef} />
      </div>
    </div>
  );
};

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { PodcastPlayer } from '../PodcastPlayer';
import { DialogueTurn } from '../../types';

describe('PodcastPlayer Component', () => {
  const dialogue: DialogueTurn[] = [
    { speaker: 'Alex', text: 'Welcome to the enclave deep dive.' },
    { speaker: 'Sam', text: 'Zero disk writes, pure RAM intelligence.' },
  ];

  let utterances: Array<{
    text: string;
    rate: number;
    pitch: number;
    voice: unknown;
    onend: (() => void) | null;
    onerror: (() => void) | null;
  }>;
  let mockSpeechSynthesis: {
    paused: boolean;
    speak: ReturnType<typeof vi.fn>;
    cancel: ReturnType<typeof vi.fn>;
    pause: ReturnType<typeof vi.fn>;
    resume: ReturnType<typeof vi.fn>;
    getVoices: ReturnType<typeof vi.fn>;
  };

  beforeEach(() => {
    utterances = [];
    class MockUtterance {
      text: string;
      rate = 1;
      pitch = 1;
      voice: unknown = null;
      onend: (() => void) | null = null;
      onerror: (() => void) | null = null;
      constructor(text: string) {
        this.text = text;
        utterances.push(this);
      }
    }
    vi.stubGlobal('SpeechSynthesisUtterance', MockUtterance);

    mockSpeechSynthesis = {
      paused: false,
      speak: vi.fn(),
      cancel: vi.fn(),
      pause: vi.fn(() => {
        mockSpeechSynthesis.paused = true;
      }),
      resume: vi.fn(() => {
        mockSpeechSynthesis.paused = false;
      }),
      getVoices: vi.fn(() => [
        { lang: 'en-US', name: 'Microsoft David Desktop' },
        { lang: 'en-US', name: 'Microsoft Zira Desktop' },
      ]),
    };
    Object.defineProperty(window, 'speechSynthesis', {
      configurable: true,
      writable: true,
      value: mockSpeechSynthesis,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('renders empty state when dialogue is empty', () => {
    render(<PodcastPlayer dialogue={[]} />);
    expect(screen.getByText('No podcast dialogue available in this artifact.')).toBeInTheDocument();
  });

  it('alerts when speechSynthesis is unsupported', () => {
    // Delete property so `'speechSynthesis' in window` is false
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    delete (window as any).speechSynthesis;
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {});

    const { unmount } = render(<PodcastPlayer dialogue={dialogue} />);
    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    expect(alertSpy).toHaveBeenCalledWith('Speech synthesis is not supported in this browser.');

    fireEvent.click(screen.getByTitle('Reset to beginning'));
    unmount();
  });

  it('plays through turns, pauses, resumes, toggles speed, handles errors, and resets', () => {
    const { unmount } = render(<PodcastPlayer dialogue={dialogue} />);

    // Play turn 0 (Alex)
    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    expect(mockSpeechSynthesis.cancel).toHaveBeenCalled();
    expect(mockSpeechSynthesis.speak).toHaveBeenCalledTimes(1);
    expect(utterances[0].pitch).toBe(0.95);
    expect(screen.getByText('Speaking...')).toBeInTheDocument();

    // Advance to turn 1 (Sam) via onend
    act(() => {
      utterances[0].onend?.();
    });
    expect(mockSpeechSynthesis.speak).toHaveBeenCalledTimes(2);
    expect(utterances[1].pitch).toBe(1.25);

    // Toggle speed while playing (1.0 -> 1.2 -> 0.9 -> 1.0)
    fireEvent.click(screen.getByTitle('Adjust speech rate'));
    expect(screen.getByText('1.2x')).toBeInTheDocument();
    expect(mockSpeechSynthesis.speak).toHaveBeenCalledTimes(3);

    // Pause and Resume
    fireEvent.click(screen.getByTitle('Pause'));
    expect(mockSpeechSynthesis.pause).toHaveBeenCalled();

    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    expect(mockSpeechSynthesis.resume).toHaveBeenCalled();

    // Complete final turn -> resets to idle
    act(() => {
      utterances[2].onend?.();
    });
    expect(screen.getByText('Click play to start 2-host overview')).toBeInTheDocument();

    // Test onend when not playing (no advance) and onerror
    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    const latestIdx = utterances.length - 1;
    act(() => {
      utterances[latestIdx].onerror?.();
    });
    expect(screen.getByText('Click play to start 2-host overview')).toBeInTheDocument();

    // Toggle speed while paused/idle, then play with empty voices list and non-matching voices
    mockSpeechSynthesis.getVoices.mockReturnValue([]);
    fireEvent.click(screen.getByTitle('Adjust speech rate'));
    expect(screen.getByText('0.9x')).toBeInTheDocument();

    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    // Pause immediately then fire onend while paused (isPlayingRef.current is false)
    const emptyVoiceUtt = utterances[utterances.length - 1];
    fireEvent.click(screen.getByTitle('Pause'));
    act(() => {
      emptyVoiceUtt.onend?.();
    });

    // Reset and play with non-matching voices for both Alex and Sam
    fireEvent.click(screen.getByTitle('Reset to beginning'));
    mockSpeechSynthesis.paused = false;
    mockSpeechSynthesis.getVoices.mockReturnValue([{ lang: 'fr-FR', name: 'Pierre' }]);
    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    const alexNonMatch = utterances[utterances.length - 1];
    act(() => {
      alexNonMatch.onend?.();
    });

    // Play with 'Male' / 'Female' voice names (second branch of || in voice matching)
    fireEvent.click(screen.getByTitle('Reset to beginning'));
    mockSpeechSynthesis.getVoices.mockReturnValue([
      { lang: 'en-US', name: 'English Male' },
      { lang: 'en-US', name: 'English Female' },
    ]);
    fireEvent.click(screen.getByTitle('Play audio deep dive'));
    const alexMale = utterances[utterances.length - 1];
    act(() => {
      alexMale.onend?.();
    });

    // Reset button
    fireEvent.click(screen.getByTitle('Reset to beginning'));
    expect(mockSpeechSynthesis.cancel).toHaveBeenCalled();

    unmount();
  });
});

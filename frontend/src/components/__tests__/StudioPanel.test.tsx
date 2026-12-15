import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { StudioPanel } from '../StudioPanel';
import { StudioArtifact } from '../../types';

describe('StudioPanel Component', () => {
  it('renders empty state and triggers all 6 deliverable buttons', () => {
    const onGenerate = vi.fn().mockResolvedValue(undefined);
    render(
      <StudioPanel
        onGenerate={onGenerate}
        artifact={null}
        isSynthesizing={false}
        hasSources={true}
      />
    );

    expect(screen.getByText('Generate NotebookLM Deliverables')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Detailed Analysis'));
    fireEvent.click(screen.getByText('Flashcards'));
    fireEvent.click(screen.getByText('Mastery Quiz'));
    fireEvent.click(screen.getByText('Audio Overview'));
    fireEvent.click(screen.getByText('Infographic'));
    fireEvent.click(screen.getByText('Study Guide'));

    expect(onGenerate).toHaveBeenCalledTimes(6);
    expect(onGenerate).toHaveBeenCalledWith('study_guide');
  });

  it('renders synthesizing spinner state', () => {
    render(
      <StudioPanel
        onGenerate={vi.fn()}
        artifact={null}
        isSynthesizing={true}
        hasSources={true}
      />
    );
    expect(screen.getByText(/synthesizing detailed analysis in ram/i)).toBeInTheDocument();
  });

  it('renders interactive widgets, toggles Widget/Text view, and copies markdown', () => {
    vi.useFakeTimers();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    const flashArtifact: StudioArtifact = {
      artifact_type: 'flashcards',
      title: 'Flashcards: Spec',
      content_markdown: '# Flashcards MD',
      sources_used: ['spec.md'],
      structured_data: {
        cards: [
          { id: 1, front: 'Front Q', back: 'Back A', category: 'Cat', page: 1, citation: '[1]' },
        ],
      },
    };

    const { rerender } = render(
      <StudioPanel
        onGenerate={vi.fn()}
        artifact={flashArtifact}
        isSynthesizing={false}
        hasSources={true}
      />
    );

    expect(screen.getByText('Front Q')).toBeInTheDocument();
    expect(screen.getByText('Sources: spec.md')).toBeInTheDocument();

    // Switch to raw markdown Text view and back to Widget view
    fireEvent.click(screen.getByTitle('Raw Markdown'));
    expect(screen.getByText('# Flashcards MD')).toBeInTheDocument();
    fireEvent.click(screen.getByTitle('Interactive UI'));
    expect(screen.getByText('Front Q')).toBeInTheDocument();

    // Copy markdown button
    fireEvent.click(screen.getByTitle('Copy markdown content'));
    expect(writeText).toHaveBeenCalledWith('# Flashcards MD');
    expect(screen.getByText('Copied')).toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(2000);
    });
    expect(screen.getByText('Copy')).toBeInTheDocument();
    vi.useRealTimers();

    // Quiz widget
    rerender(
      <StudioPanel
        onGenerate={vi.fn()}
        artifact={{
          artifact_type: 'quiz',
          title: 'Quiz',
          content_markdown: '# Quiz MD',
          sources_used: [],
          structured_data: {
            questions: [
              { id: 1, question: 'Q1?', options: ['A', 'B'], correct_idx: 0, explanation: 'Exp', page: 1 },
            ],
          },
        }}
        isSynthesizing={false}
        hasSources={true}
      />
    );
    expect(screen.getByText('Q1?')).toBeInTheDocument();

    // Podcast widget
    rerender(
      <StudioPanel
        onGenerate={vi.fn()}
        artifact={{
          artifact_type: 'podcast',
          title: 'Podcast',
          content_markdown: '# Pod MD',
          sources_used: [],
          structured_data: {
            dialogue: [{ speaker: 'Alex', text: 'Hello listeners' }],
          },
        }}
        isSynthesizing={false}
        hasSources={true}
      />
    );
    expect(screen.getByText('Hello listeners')).toBeInTheDocument();

    // Infographic widget
    rerender(
      <StudioPanel
        onGenerate={vi.fn()}
        artifact={{
          artifact_type: 'infographic',
          title: 'Infographic',
          content_markdown: '# Info MD',
          sources_used: [],
          structured_data: {
            mermaid: 'graph TD; X-->Y;',
            metrics: [{ label: 'M1', value: 'V1', desc: 'D1' }],
          },
        }}
        isSynthesizing={false}
        hasSources={true}
      />
    );
    expect(screen.getByText('V1')).toBeInTheDocument();

    // Non-widget artifact with structured_data (covers markdown fallback inside interactive view)
    rerender(
      <StudioPanel
        onGenerate={vi.fn()}
        artifact={{
          artifact_type: 'brief',
          title: 'Brief',
          content_markdown: '# Brief Content',
          sources_used: [],
          structured_data: { note: 'extra' },
        }}
        isSynthesizing={false}
        hasSources={true}
      />
    );
    expect(screen.getByText('# Brief Content')).toBeInTheDocument();
  });
});

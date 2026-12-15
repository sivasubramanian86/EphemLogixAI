import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ChatStudio } from '../ChatStudio';
import { SurgicalCategory } from '../../types';

describe('ChatStudio Component', () => {
  const mockCategories: SurgicalCategory[] = [
    {
      category: 'Structural Topology',
      icon: 'BookOpen',
      prompts: [
        {
          id: 'chapters',
          label: '📖 Chapters',
          query: 'List all chapters with exact starting page numbers',
        },
      ],
    },
    {
      category: 'Core Thesis & 80/20',
      icon: 'Sparkles',
      prompts: [
        {
          id: 'core_thesis',
          label: '💡 80/20',
          query: 'What is the core thesis of this work in 3 sentences?',
        },
      ],
    },
  ];

  it('renders welcome empty state when no messages and sources exist', () => {
    render(
      <ChatStudio
        messages={[]}
        onSendMessage={vi.fn()}
        isLoading={false}
        hasSources={true}
        surgicalCategories={mockCategories}
      />
    );

    expect(screen.getByText('Surgical Document Intelligence Studio')).toBeInTheDocument();
    expect(screen.getByText('Surgical Prompt Battery (One-Click Analysis)')).toBeInTheDocument();
    expect(screen.getByText('📖 Chapters')).toBeInTheDocument();
  });

  it('renders quick surgical prompt buttons and triggers query on click', () => {
    const handleSend = vi.fn().mockResolvedValue(undefined);

    render(
      <ChatStudio
        messages={[]}
        onSendMessage={handleSend}
        isLoading={false}
        hasSources={true}
        surgicalCategories={mockCategories}
      />
    );

    const chapterButton = screen.getAllByRole('button', { name: /📖 chapters/i })[0];
    expect(chapterButton).toBeInTheDocument();

    fireEvent.click(chapterButton);
    expect(handleSend).toHaveBeenCalledWith('List all chapters with exact starting page numbers');
  });

  it('allows user to type a query and submit form', () => {
    const handleSend = vi.fn().mockResolvedValue(undefined);

    render(
      <ChatStudio
        messages={[]}
        onSendMessage={handleSend}
        isLoading={false}
        hasSources={true}
        surgicalCategories={mockCategories}
      />
    );

    const input = screen.getByPlaceholderText(/ask a question about the active sources/i);
    fireEvent.change(input, { target: { value: 'Summarize key findings' } });
    expect(input).toHaveValue('Summarize key findings');

    const submitBtn = screen.getByRole('button', { name: '' });
    fireEvent.click(submitBtn);

    expect(handleSend).toHaveBeenCalledWith('Summarize key findings');
  });

  it('renders chat message bubbles and citations', () => {
    const mockMessages = [
      {
        id: 'msg-1',
        sender: 'user' as const,
        text: 'What are the main findings?',
        timestamp: '10:00 AM',
      },
      {
        id: 'msg-2',
        sender: 'assistant' as const,
        text: 'The findings indicate high compounding potential [1].',
        citations: [
          {
            index: 1,
            chunk_id: 'chk-1',
            document_id: 'doc-1',
            source_name: 'Analysis.pdf',
            page_number: 14,
            snippet: 'Compounding potential was observed across all cohorts.',
            similarity_score: 0.94,
          },
        ],
        timestamp: '10:01 AM',
      },
    ];

    render(
      <ChatStudio
        messages={mockMessages}
        onSendMessage={vi.fn()}
        isLoading={false}
        hasSources={true}
        surgicalCategories={mockCategories}
      />
    );

    expect(screen.getByText('What are the main findings?')).toBeInTheDocument();
    expect(screen.getByText(/the findings indicate high compounding potential/i)).toBeInTheDocument();
    expect(screen.getByText('[1]')).toBeInTheDocument();
  });

  it('handles no-sources state, default surgical prompts, loading spinner, citation drawer, and empty submit guard', () => {
    const handleSend = vi.fn().mockResolvedValue(undefined);

    const { rerender } = render(
      <ChatStudio
        messages={[]}
        onSendMessage={handleSend}
        isLoading={false}
        hasSources={false}
      />
    );
    expect(
      screen.getByText('Upload a document in the left sidebar to activate grounded search.')
    ).toBeInTheDocument();

    // Default surgical prompts when surgicalCategories omitted + empty submit guard
    rerender(
      <ChatStudio
        messages={[]}
        onSendMessage={handleSend}
        isLoading={false}
        hasSources={true}
      />
    );
    expect(screen.getByText('Chapter Blueprint & TOC')).toBeInTheDocument();
    fireEvent.click(screen.getByText('Chapters & TOC'));
    expect(handleSend).toHaveBeenCalledTimes(1);

    const form = screen.getByPlaceholderText(/ask a question/i).closest('form')!;
    fireEvent.submit(form);
    expect(handleSend).toHaveBeenCalledTimes(1);

    // Messages with confidence, latency, model, loading spinner, matching & non-matching citation [99]
    const richMessages = [
      {
        id: 'm1',
        sender: 'assistant' as const,
        text: 'Evidence [1] and missing [99].',
        confidence: 0.92,
        latencyMs: 12.4,
        model: 'Local Engine',
        citations: [
          {
            index: 1,
            chunk_id: 'chk-1',
            document_id: 'doc-1',
            source_name: 'Analysis.pdf',
            page_number: 7,
            snippet: 'Grounded excerpt.',
            similarity_score: 0.92,
          },
        ],
        timestamp: '10:02 AM',
      },
    ];
    rerender(
      <ChatStudio
        messages={richMessages}
        onSendMessage={handleSend}
        isLoading={true}
        hasSources={true}
      />
    );

    expect(screen.getByText('Confidence: 92%')).toBeInTheDocument();
    expect(screen.getByText('12.4ms')).toBeInTheDocument();
    expect(screen.getByText('Engine: Local Engine')).toBeInTheDocument();
    expect(screen.getByText('Evaluating in-memory vector embeddings...')).toBeInTheDocument();
    expect(screen.getByText('[99]')).toBeInTheDocument();

    // Click citation pill to open drawer, click again to toggle closed, reopen and close with ✕
    const pill = screen.getByRole('button', { name: '[1]' });
    fireEvent.click(pill);
    expect(screen.getByText('"Grounded excerpt."')).toBeInTheDocument();
    fireEvent.click(pill);
    expect(screen.queryByText('"Grounded excerpt."')).not.toBeInTheDocument();

    fireEvent.click(pill);
    fireEvent.click(screen.getByRole('button', { name: '✕' }));
    expect(screen.queryByText('"Grounded excerpt."')).not.toBeInTheDocument();
  });
});

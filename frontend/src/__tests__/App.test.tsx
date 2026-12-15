import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import App from '../App';

describe('App Integration', () => {
  const sampleDocs = [
    {
      document_id: 'doc-1',
      filename: 'spec.pdf',
      file_type: 'application/pdf',
      page_count: 5,
      char_count: 2500,
      chunk_count: 8,
      redactions_count: 1,
    },
  ];
  const sampleStats = {
    active_documents: 1,
    total_chunks: 8,
    total_characters: 2500,
    total_redactions: 1,
    estimated_ram_kb: 120,
    documents: sampleDocs,
  };
  const sampleEngine = {
    engine: 'local' as const,
    model: 'In-Memory Cosine Vector RAG',
    airgap_mode: true,
    uses_cloud_credits: false,
    gcp_project: null,
    gcp_location: null,
    fallback_models: ['gemini-2.5-flash'],
  };
  const samplePrompts = [
    {
      category: 'Structural',
      icon: 'Layers',
      prompts: [{ id: 'p1', label: 'Quick Summary', query: 'Summarize this document' }],
    },
  ];

  const okJson = (data: unknown) =>
    Promise.resolve({ ok: true, json: () => Promise.resolve(data) } as Response);
  const failRes = () => Promise.resolve({ ok: false, json: () => Promise.resolve({}) } as Response);

  beforeEach(() => {
    vi.spyOn(window, 'alert').mockImplementation(() => {});
    vi.spyOn(window, 'confirm').mockReturnValue(true);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('hydrates initial session data and exercises upload, select, chat, studio, engine, and purge', async () => {
    const fetchMock = vi.fn((url: RequestInfo | URL, init?: RequestInit) => {
      const u = String(url);
      if (u === '/api/documents' && (!init || init.method === undefined)) return okJson(sampleDocs);
      if (u === '/api/session/stats') return okJson(sampleStats);
      if (u === '/api/settings/engine' && (!init || init.method === undefined))
        return okJson(sampleEngine);
      if (u === '/api/surgical/prompts') return okJson(samplePrompts);
      if (u === '/api/documents/upload') return okJson({ status: 'success' });
      if (u === '/api/documents/text') return okJson({ status: 'success' });
      if (u === '/api/documents/doc-1' && init?.method === 'DELETE')
        return okJson({ status: 'deleted' });
      if (u === '/api/chat/query') {
        return okJson({
          answer: 'Grounded response [1].',
          citations: [],
          confidence_score: 0.9,
          model_used: 'Local Engine',
          latency_ms: 5.2,
        });
      }
      if (u === '/api/studio/synthesize') {
        return okJson({
          artifact_type: 'brief',
          title: 'Brief: spec.pdf',
          content_markdown: '# Executive Brief',
          sources_used: ['spec.pdf'],
        });
      }
      if (u === '/api/settings/engine' && init?.method === 'POST') {
        return okJson({ ...sampleEngine, engine: 'gemini', airgap_mode: false });
      }
      if (u === '/api/session/purge') return okJson({ status: 'purged' });
      return failRes();
    });
    vi.stubGlobal('fetch', fetchMock);

    const { container } = render(<App />);

    await waitFor(() => {
      expect(screen.getByText('spec.pdf')).toBeInTheDocument();
    });

    // Toggle individual doc selection off then back on, plus Select All
    fireEvent.click(screen.getByText('spec.pdf'));
    expect(screen.getByText('0 active in query')).toBeInTheDocument();
    fireEvent.click(screen.getByText('spec.pdf'));
    expect(screen.getByText('1 active in query')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Deselect All' }));
    fireEvent.click(screen.getByRole('button', { name: 'Select All' }));
    expect(screen.getByText('1 active in query')).toBeInTheDocument();

    // Send chat query while selectedDocIds > 0
    fireEvent.click(screen.getByText('Quick Summary'));
    await waitFor(() => {
      expect(screen.getByText('Grounded response [1].')).toBeInTheDocument();
    });

    // Deselect all and generate studio artifact with selectedDocIds empty
    fireEvent.click(screen.getByRole('button', { name: 'Deselect All' }));
    fireEvent.click(screen.getByText('Detailed Analysis'));
    await waitFor(() => {
      expect(screen.getByText('# Executive Brief')).toBeInTheDocument();
    });

    // Send another query with selectedDocIds empty
    const input = screen.getByPlaceholderText(/ask a question/i);
    fireEvent.change(input, { target: { value: 'Follow up' } });
    fireEvent.submit(input.closest('form')!);
    await waitFor(() => {
      expect(screen.getByText('Follow up')).toBeInTheDocument();
    });

    // Upload file
    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    const file = new File(['abc'], 'new.txt', { type: 'text/plain' });
    fireEvent.change(fileInput, { target: { files: [file] } });
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith('/api/documents/upload', expect.any(Object));
    });

    // Upload text note
    fireEvent.click(screen.getByTitle('Add text note'));
    fireEvent.change(screen.getByPlaceholderText('e.g. Architectural Notes'), {
      target: { value: 'Note1' },
    });
    fireEvent.change(screen.getByPlaceholderText(/paste sensitive excerpts/i), {
      target: { value: 'Body1' },
    });
    fireEvent.submit(screen.getByPlaceholderText('e.g. Architectural Notes').closest('form')!);
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith('/api/documents/text', expect.any(Object));
    });

    // Toggle engine
    fireEvent.click(screen.getByRole('button', { name: /offline air-gapped/i }));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /gemini 2\.5 flash/i })).toBeInTheDocument();
    });

    // Delete document
    fireEvent.click(screen.getByTitle('Remove from memory'));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith('/api/documents/doc-1', { method: 'DELETE' });
    });

    // Purge cancelled first, then confirmed
    vi.spyOn(window, 'confirm').mockReturnValueOnce(false);
    fireEvent.click(screen.getByRole('button', { name: /purge session/i }));
    expect(fetchMock).not.toHaveBeenCalledWith('/api/session/purge', expect.any(Object));

    fireEvent.click(screen.getByRole('button', { name: /purge session/i }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith('/api/session/purge', { method: 'POST' });
    });
  }, 15000);

  it('handles non-ok responses and network errors gracefully', async () => {
    let shouldReject = false;
    const fetchMock = vi.fn((url: RequestInfo | URL, init?: RequestInit) => {
      if (shouldReject) return Promise.reject(new Error('Network down'));
      const u = String(url);
      if (u === '/api/documents' && (!init || init.method === undefined)) return okJson(sampleDocs);
      if (u === '/api/session/stats') return failRes();
      if (u === '/api/settings/engine' && (!init || init.method === undefined)) return failRes();
      if (u === '/api/surgical/prompts') return failRes();
      return failRes();
    });
    vi.stubGlobal('fetch', fetchMock);

    const { container } = render(<App />);
    await waitFor(() => {
      expect(screen.getByText('spec.pdf')).toBeInTheDocument();
    });

    // Non-ok branches for upload, text, delete, query, studio, toggle engine, purge
    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(fileInput, {
      target: { files: [new File(['x'], 'f.txt', { type: 'text/plain' })] },
    });

    fireEvent.click(screen.getByTitle('Add text note'));
    fireEvent.change(screen.getByPlaceholderText('e.g. Architectural Notes'), {
      target: { value: 'T' },
    });
    fireEvent.change(screen.getByPlaceholderText(/paste sensitive excerpts/i), {
      target: { value: 'C' },
    });
    fireEvent.submit(screen.getByPlaceholderText('e.g. Architectural Notes').closest('form')!);

    fireEvent.click(screen.getByTitle('Remove from memory'));
    fireEvent.click(screen.getByRole('button', { name: /offline air-gapped/i }));
    fireEvent.click(screen.getByText('Detailed Analysis'));
    fireEvent.click(screen.getByRole('button', { name: /purge session/i }));

    const input = screen.getByPlaceholderText(/ask a question/i);
    fireEvent.change(input, { target: { value: 'Fail query' } });
    fireEvent.submit(input.closest('form')!);
    await waitFor(() => {
      expect(screen.getByText('Error processing query against memory vector index.')).toBeInTheDocument();
    });

    // Now switch fetch to reject (network errors)
    shouldReject = true;
    await waitFor(() => {
      // Trigger fetchSessionData error via mount or actions
    });

    fireEvent.change(fileInput, {
      target: { files: [new File(['x'], 'f2.txt', { type: 'text/plain' })] },
    });
    fireEvent.click(screen.getByTitle('Add text note'));
    fireEvent.change(screen.getByPlaceholderText('e.g. Architectural Notes'), {
      target: { value: 'T2' },
    });
    fireEvent.change(screen.getByPlaceholderText(/paste sensitive excerpts/i), {
      target: { value: 'C2' },
    });
    fireEvent.submit(screen.getByPlaceholderText('e.g. Architectural Notes').closest('form')!);

    fireEvent.click(screen.getByTitle('Remove from memory'));
    fireEvent.click(screen.getByRole('button', { name: /offline air-gapped/i }));
    fireEvent.click(screen.getByText('Detailed Analysis'));
    fireEvent.click(screen.getByRole('button', { name: /purge session/i }));

    fireEvent.change(input, { target: { value: 'Reject query' } });
    fireEvent.submit(input.closest('form')!);
    await waitFor(() => {
      expect(
        screen.getByText('Connection to backend lost. Is EphemLogixAI server running?')
      ).toBeInTheDocument();
    });

    expect(window.alert).toHaveBeenCalled();

    // Unmount and render fresh with !docsRes.ok and then initial fetch rejecting
    const failFetch = vi.fn(() => failRes());
    vi.stubGlobal('fetch', failFetch);
    render(<App />);
    await waitFor(() => {
      expect(failFetch).toHaveBeenCalledWith('/api/documents');
    });

    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalled();
    });
  }, 15000);
});

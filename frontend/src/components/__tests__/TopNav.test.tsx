import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TopNav } from '../TopNav';

describe('TopNav Component', () => {
  const mockStats = {
    active_documents: 2,
    total_chunks: 10,
    total_characters: 5000,
    estimated_ram_kb: 450,
    total_redactions: 5,
    documents: [],
  };

  const mockEngineGemini = {
    engine: 'gemini' as const,
    model: 'gemini-2.5-flash',
    airgap_mode: false,
    uses_cloud_credits: true,
    gcp_project: 'genai-apac-2026',
    gcp_location: 'us-central1',
    fallback_models: ['gemini-2.5-flash-lite'],
  };

  const mockEngineLocal = {
    engine: 'local' as const,
    model: 'fast-hash-embedder-256d',
    airgap_mode: true,
    uses_cloud_credits: false,
    gcp_project: null,
    gcp_location: null,
    fallback_models: [],
  };

  it('renders branding and zero-persistence badge', () => {
    render(
      <TopNav
        stats={mockStats}
        engineStatus={mockEngineGemini}
        onToggleEngine={vi.fn()}
        onPurge={vi.fn()}
        isPurging={false}
      />
    );

    expect(screen.getByText('EphemLogixAI')).toBeInTheDocument();
    expect(screen.getByText('Zero-Persistence Enclave')).toBeInTheDocument();
    expect(screen.getByText('Volatile RAM Only • 8GB i3 Bounded')).toBeInTheDocument();
  });

  it('displays telemetry RAM, disk write 0.00 KB, and PII counts', () => {
    render(
      <TopNav
        stats={mockStats}
        engineStatus={mockEngineGemini}
        onToggleEngine={vi.fn()}
        onPurge={vi.fn()}
        isPurging={false}
      />
    );

    expect(screen.getByText('450 KB')).toBeInTheDocument();
    expect(screen.getByText('0.00 KB (Air-Gapped)')).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument();
  });

  it('renders Gemini Cloud status and switches to local on click', async () => {
    const handleToggle = vi.fn().mockResolvedValue(undefined);

    render(
      <TopNav
        stats={mockStats}
        engineStatus={mockEngineGemini}
        onToggleEngine={handleToggle}
        onPurge={vi.fn()}
        isPurging={false}
      />
    );

    const toggleBtn = screen.getByRole('button', { name: /gemini 2\.5 flash/i });
    expect(toggleBtn).toBeInTheDocument();

    fireEvent.click(toggleBtn);
    expect(handleToggle).toHaveBeenCalledWith('local');
  });

  it('renders Offline Air-gapped status and switches to gemini on click', async () => {
    const handleToggle = vi.fn().mockResolvedValue(undefined);

    render(
      <TopNav
        stats={mockStats}
        engineStatus={mockEngineLocal}
        onToggleEngine={handleToggle}
        onPurge={vi.fn()}
        isPurging={false}
      />
    );

    const toggleBtn = screen.getByRole('button', { name: /offline air-gapped/i });
    expect(toggleBtn).toBeInTheDocument();

    fireEvent.click(toggleBtn);
    expect(handleToggle).toHaveBeenCalledWith('gemini');
  });

  it('triggers onPurge when Purge Session is clicked', () => {
    const handlePurge = vi.fn();

    render(
      <TopNav
        stats={mockStats}
        engineStatus={mockEngineLocal}
        onToggleEngine={vi.fn()}
        onPurge={handlePurge}
        isPurging={false}
      />
    );

    const purgeBtn = screen.getByRole('button', { name: /purge session/i });
    fireEvent.click(purgeBtn);
    expect(handlePurge).toHaveBeenCalledTimes(1);
  });

  it('handles null stats and purging state', () => {
    render(
      <TopNav
        stats={null}
        engineStatus={null}
        onToggleEngine={vi.fn()}
        onPurge={vi.fn()}
        isPurging={true}
      />
    );

    expect(screen.getByText('0 KB')).toBeInTheDocument();
    expect(screen.getByText('0')).toBeInTheDocument();
    const purgingBtn = screen.getByRole('button', { name: /purging ram/i });
    expect(purgingBtn).toBeDisabled();
  });
});

import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { InfographicViewer } from '../InfographicViewer';

describe('InfographicViewer Component', () => {
  it('renders default metrics without mermaid code and supports step selection', () => {
    render(<InfographicViewer />);
    expect(screen.getByText('Autonomic Leverage')).toBeInTheDocument();
    expect(screen.queryByText('Mermaid Concept Graph')).not.toBeInTheDocument();

    // Click step 2 to change active step
    fireEvent.click(screen.getByText('Deliberate Effort'));
    expect(screen.getByText('Off Autopilot')).toBeInTheDocument();
  });

  it('renders custom metrics and mermaid code, and copies mermaid graph', () => {
    vi.useFakeTimers();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });

    render(
      <InfographicViewer
        mermaidCode="graph TD; A-->B;"
        metrics={[{ label: 'Volume', value: '10 Pages', desc: 'RAM' }]}
      />
    );

    expect(screen.getByText('10 Pages')).toBeInTheDocument();
    expect(screen.getByText('graph TD; A-->B;')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /copy graph/i }));
    expect(writeText).toHaveBeenCalledWith('graph TD; A-->B;');
    expect(screen.getByText('Copied')).toBeInTheDocument();

    act(() => {
      vi.advanceTimersByTime(2000);
    });
    expect(screen.getByText('Copy Graph')).toBeInTheDocument();
    vi.useRealTimers();
  });
});

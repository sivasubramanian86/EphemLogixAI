import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { FlashcardDeck } from '../FlashcardDeck';
import { FlashcardItem } from '../../types';

describe('FlashcardDeck Component', () => {
  const cards: FlashcardItem[] = [
    {
      id: 1,
      front: 'What is zero-persistence?',
      back: 'Volatile RAM storage with zero disk writes.',
      category: 'Architecture',
      page: 1,
      citation: '[spec.pdf, Page 1]',
    },
    {
      id: 2,
      front: 'What is PII scrubbing?',
      back: 'Pre-flight regex redaction of sensitive entities.',
      category: 'Privacy',
      page: 2,
      citation: '[spec.pdf, Page 2]',
    },
  ];

  it('renders empty state when no cards are provided', () => {
    render(<FlashcardDeck cards={[]} />);
    expect(screen.getByText('No flashcards available in this artifact.')).toBeInTheDocument();
  });

  it('flips cards, navigates next/prev, shuffles, and resets', () => {
    vi.spyOn(Math, 'random').mockReturnValue(0.1);
    render(<FlashcardDeck cards={cards} />);

    expect(screen.getByText('What is zero-persistence?')).toBeInTheDocument();
    expect(screen.getByText('1 / 2')).toBeInTheDocument();

    // Flip by clicking card container
    fireEvent.click(screen.getByText('What is zero-persistence?'));
    expect(screen.getByRole('button', { name: 'Show Question' })).toBeInTheDocument();

    // Flip back using Reveal/Show button
    fireEvent.click(screen.getByRole('button', { name: 'Show Question' }));
    expect(screen.getByRole('button', { name: 'Reveal Answer' })).toBeInTheDocument();

    // Navigate Next and Prev (wrapping around)
    fireEvent.click(screen.getByRole('button', { name: /next/i }));
    expect(screen.getByText('What is PII scrubbing?')).toBeInTheDocument();
    expect(screen.getByText('2 / 2')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /prev/i }));
    expect(screen.getByText('What is zero-persistence?')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /prev/i }));
    expect(screen.getByText('What is PII scrubbing?')).toBeInTheDocument();

    // Shuffle and Reset
    fireEvent.click(screen.getByTitle('Shuffle deck'));
    expect(screen.getByText('1 / 2')).toBeInTheDocument();

    fireEvent.click(screen.getByTitle('Reset deck'));
    expect(screen.getByText('What is zero-persistence?')).toBeInTheDocument();
    vi.restoreAllMocks();
  });
});

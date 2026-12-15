import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QuizRunner } from '../QuizRunner';
import { QuizQuestion } from '../../types';

describe('QuizRunner Component', () => {
  const questions: QuizQuestion[] = [
    {
      id: 1,
      question: 'Where are documents stored?',
      options: ['Disk', 'Volatile RAM', 'S3 Bucket'],
      correct_idx: 1,
      explanation: 'Documents remain strictly in RAM.',
      page: 3,
    },
    {
      id: 2,
      question: 'What runs on PII?',
      options: ['Scrubber', 'Logger'],
      correct_idx: 0,
      explanation: 'PiiScrubber redacts sensitive patterns.',
      page: 5,
    },
  ];

  it('renders empty state when no questions exist', () => {
    render(<QuizRunner questions={[]} />);
    expect(screen.getByText('No quiz questions available in this artifact.')).toBeInTheDocument();
  });

  it('tracks correct/incorrect answers, shows explanations, locks answered questions, and resets', () => {
    render(<QuizRunner questions={questions} />);

    expect(screen.getByText('Select an option to test your comprehension')).toBeInTheDocument();

    // Answer Q1 correctly
    fireEvent.click(screen.getByRole('button', { name: /volatile ram/i }));
    expect(screen.getByText('1 of 2 correct (50%)')).toBeInTheDocument();
    expect(screen.getByText('Documents remain strictly in RAM.')).toBeInTheDocument();
    expect(screen.getByText('Provenance Citation: Page 3')).toBeInTheDocument();

    // Attempting to click another option on Q1 does nothing (disabled)
    fireEvent.click(screen.getByRole('button', { name: /disk/i }));
    expect(screen.getByText('1 of 2 correct (50%)')).toBeInTheDocument();

    // Answer Q2 incorrectly
    fireEvent.click(screen.getByRole('button', { name: /logger/i }));
    expect(screen.getByText('1 of 2 correct (50%)')).toBeInTheDocument();
    expect(screen.getByText('PiiScrubber redacts sensitive patterns.')).toBeInTheDocument();

    // Reset quiz
    fireEvent.click(screen.getByRole('button', { name: /reset/i }));
    expect(screen.getByText('Select an option to test your comprehension')).toBeInTheDocument();
  });
});

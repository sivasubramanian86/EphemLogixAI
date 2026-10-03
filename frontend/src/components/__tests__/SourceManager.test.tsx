import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { SourceManager } from '../SourceManager';
import { DocumentMetadata } from '../../types';

describe('SourceManager Component', () => {
  const mockDocuments: DocumentMetadata[] = [
    {
      document_id: 'doc-1',
      filename: 'Quarterly_Report_2026.pdf',
      file_type: 'pdf',
      page_count: 12,
      chunk_count: 24,
      char_count: 5000,
      redactions_count: 3,
    },
    {
      document_id: 'doc-2',
      filename: 'Research_Notes.md',
      file_type: 'md',
      page_count: 1,
      chunk_count: 4,
      char_count: 800,
      redactions_count: 0,
    },
  ];

  it('renders uploaded documents with titles and metadata badges', () => {
    render(
      <SourceManager
        documents={mockDocuments}
        selectedDocIds={['doc-1']}
        onToggleSelect={vi.fn()}
        onSelectAll={vi.fn()}
        onUploadFile={vi.fn()}
        onUploadText={vi.fn()}
        onDeleteDocument={vi.fn()}
        isUploading={false}
      />
    );

    expect(screen.getByText('Quarterly_Report_2026.pdf')).toBeInTheDocument();
    expect(screen.getByText('Research_Notes.md')).toBeInTheDocument();
    expect(screen.getByText(/12 pages/i)).toBeInTheDocument();
  });

  it('calls onToggleSelect when document item is clicked', () => {
    const handleToggle = vi.fn();

    render(
      <SourceManager
        documents={mockDocuments}
        selectedDocIds={['doc-1']}
        onToggleSelect={handleToggle}
        onSelectAll={vi.fn()}
        onUploadFile={vi.fn()}
        onUploadText={vi.fn()}
        onDeleteDocument={vi.fn()}
        isUploading={false}
      />
    );

    const docCard = screen.getByText('Research_Notes.md');
    fireEvent.click(docCard);
    expect(handleToggle).toHaveBeenCalledWith('doc-2');
  });

  it('calls onDeleteDocument when trash icon button is clicked', () => {
    const handleDelete = vi.fn().mockResolvedValue(undefined);

    render(
      <SourceManager
        documents={mockDocuments}
        selectedDocIds={['doc-1']}
        onToggleSelect={vi.fn()}
        onSelectAll={vi.fn()}
        onUploadFile={vi.fn()}
        onUploadText={vi.fn()}
        onDeleteDocument={handleDelete}
        isUploading={false}
      />
    );

    const deleteButtons = screen.getAllByTitle('Remove from memory');
    fireEvent.click(deleteButtons[0]);
    expect(handleDelete).toHaveBeenCalledWith('doc-1');
  });

  it('opens paste text note modal when Add text note button is clicked', () => {
    render(
      <SourceManager
        documents={[]}
        selectedDocIds={[]}
        onToggleSelect={vi.fn()}
        onSelectAll={vi.fn()}
        onUploadFile={vi.fn()}
        onUploadText={vi.fn()}
        onDeleteDocument={vi.fn()}
        isUploading={false}
      />
    );

    const addNoteBtn = screen.getByTitle('Add text note');
    fireEvent.click(addNoteBtn);

    expect(screen.getByPlaceholderText('e.g. Architectural Notes')).toBeInTheDocument();
  });
});

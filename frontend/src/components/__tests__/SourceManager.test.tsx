import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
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

  it('handles file selection, drag-and-drop, select-all, uploading state, and paste modal submit/cancel', async () => {
    const onUploadFile = vi.fn().mockResolvedValue(undefined);
    const onUploadText = vi.fn().mockResolvedValue(undefined);
    const onSelectAll = vi.fn();

    const { container } = render(
      <SourceManager
        documents={mockDocuments}
        selectedDocIds={['doc-1', 'doc-2']}
        onToggleSelect={vi.fn()}
        onSelectAll={onSelectAll}
        onUploadFile={onUploadFile}
        onUploadText={onUploadText}
        onDeleteDocument={vi.fn()}
        isUploading={true}
      />
    );

    expect(screen.getByText('Streaming to RAM...')).toBeInTheDocument();
    const deselectBtn = screen.getByRole('button', { name: 'Deselect All' });
    fireEvent.click(deselectBtn);
    expect(onSelectAll).toHaveBeenCalledTimes(1);

    // Click dropzone to trigger hidden file input, fire change with and without files
    const dropzoneText = screen.getByText('Streaming to RAM...');
    const dropzone = dropzoneText.closest('div')!;
    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    const clickSpy = vi.spyOn(fileInput, 'click');
    fireEvent.click(dropzone);
    expect(clickSpy).toHaveBeenCalled();

    const sampleFile = new File(['hello'], 'notes.txt', { type: 'text/plain' });
    fireEvent.change(fileInput, { target: { files: [] } });
    fireEvent.change(fileInput, { target: { files: [sampleFile] } });
    expect(onUploadFile).toHaveBeenCalledWith(sampleFile);

    // Drag and drop events (with and without files)
    fireEvent.dragOver(dropzone);
    fireEvent.dragLeave(dropzone);
    fireEvent.drop(dropzone, { dataTransfer: { files: [] } });
    fireEvent.drop(dropzone, { dataTransfer: { files: [sampleFile] } });
    expect(onUploadFile).toHaveBeenCalledTimes(2);

    // Paste modal: empty submit guard, valid submit, and Cancel
    fireEvent.click(screen.getByTitle('Add text note'));
    const form = screen.getByPlaceholderText('e.g. Architectural Notes').closest('form')!;
    fireEvent.submit(form);
    expect(onUploadText).not.toHaveBeenCalled();

    fireEvent.change(screen.getByPlaceholderText('e.g. Architectural Notes'), {
      target: { value: 'My Note' },
    });
    fireEvent.change(screen.getByPlaceholderText(/paste sensitive excerpts/i), {
      target: { value: 'My Content' },
    });
    fireEvent.submit(form);
    await waitFor(() => {
      expect(onUploadText).toHaveBeenCalledWith('My Note', 'My Content');
    });

    // Re-open and test Cancel
    fireEvent.click(screen.getByTitle('Add text note'));
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByPlaceholderText('e.g. Architectural Notes')).not.toBeInTheDocument();
  });
});

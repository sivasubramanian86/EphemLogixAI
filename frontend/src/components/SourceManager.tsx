import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, CheckCircle2, Circle, Trash2, Plus, Shield } from 'lucide-react';
import { DocumentMetadata } from '../types';

interface SourceManagerProps {
  documents: DocumentMetadata[];
  selectedDocIds: string[];
  onToggleSelect: (id: string) => void;
  onSelectAll: () => void;
  onUploadFile: (file: File) => Promise<void>;
  onUploadText: (title: string, content: string) => Promise<void>;
  onDeleteDocument: (id: string) => Promise<void>;
  isUploading: boolean;
}

export const SourceManager: React.FC<SourceManagerProps> = ({
  documents,
  selectedDocIds,
  onToggleSelect,
  onSelectAll,
  onUploadFile,
  onUploadText,
  onDeleteDocument,
  isUploading,
}) => {
  const [showPasteModal, setShowPasteModal] = useState(false);
  const [noteTitle, setNoteTitle] = useState('');
  const [noteContent, setNoteContent] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      onUploadFile(e.target.files[0]);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onUploadFile(e.dataTransfer.files[0]);
    }
  };

  const handlePasteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteTitle.trim() || !noteContent.trim()) return;
    await onUploadText(noteTitle, noteContent);
    setNoteTitle('');
    setNoteContent('');
    setShowPasteModal(false);
  };

  return (
    <aside className="w-80 border-r border-white/10 bg-[#0f172a]/40 flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-white/10 flex items-center justify-between">
        <div>
          <h2 className="font-semibold text-sm tracking-wide text-white brand-font flex items-center gap-2">
            <span>Sources</span>
            <span className="px-1.5 py-0.2 bg-white/10 text-slate-300 text-xs rounded font-mono">
              {documents.length}
            </span>
          </h2>
          <p className="text-xs text-slate-400">Volatile RAM storage</p>
        </div>
        <div className="flex items-center space-x-1">
          <button
            onClick={() => setShowPasteModal(true)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/5 transition"
            title="Add text note"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Upload Dropzone */}
      <div className="p-4 border-b border-white/5">
        <div
          onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`border border-dashed rounded-xl p-4 text-center cursor-pointer transition-all duration-200 ${
            isDragging
              ? 'border-indigo-500 bg-indigo-500/10'
              : 'border-white/15 hover:border-indigo-500/50 hover:bg-white/[0.02]'
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.md"
            onChange={handleFileChange}
            className="hidden"
          />
          <UploadCloud className="w-6 h-6 mx-auto mb-2 text-indigo-400" />
          <p className="text-xs font-medium text-slate-200">
            {isUploading ? 'Streaming to RAM...' : 'Drop PDF, TXT or MD'}
          </p>
          <p className="text-[10px] text-slate-400 mt-1 font-mono">Max 25MB • Zero Disk Trace</p>
        </div>
      </div>

      {/* Source Selection Toolbar */}
      {documents.length > 0 && (
        <div className="px-4 py-2 border-b border-white/5 flex items-center justify-between text-xs text-slate-400">
          <button
            onClick={onSelectAll}
            className="hover:text-slate-200 transition font-medium"
          >
            {selectedDocIds.length === documents.length ? 'Deselect All' : 'Select All'}
          </button>
          <span>{selectedDocIds.length} active in query</span>
        </div>
      )}

      {/* Documents List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {documents.length === 0 ? (
          <div className="text-center py-12 px-4 text-slate-500">
            <FileText className="w-8 h-8 mx-auto mb-2 opacity-40" />
            <p className="text-xs font-medium">No sources loaded</p>
            <p className="text-[11px] text-slate-600 mt-1">Upload a research paper or note to begin grounded Q&A.</p>
          </div>
        ) : (
          documents.map((doc) => {
            const isSelected = selectedDocIds.includes(doc.document_id);
            return (
              <div
                key={doc.document_id}
                className={`p-3 rounded-xl border transition-all duration-200 text-left relative group ${
                  isSelected
                    ? 'bg-indigo-950/20 border-indigo-500/30 shadow-sm shadow-indigo-500/5'
                    : 'bg-white/[0.02] border-white/5 opacity-60 hover:opacity-90'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <button
                    onClick={() => onToggleSelect(doc.document_id)}
                    className="flex items-start gap-2.5 flex-1 min-w-0 text-left"
                  >
                    <div className="mt-0.5">
                      {isSelected ? (
                        <CheckCircle2 className="w-4 h-4 text-indigo-400 shrink-0" />
                      ) : (
                        <Circle className="w-4 h-4 text-slate-500 shrink-0" />
                      )}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-semibold text-slate-200 truncate">
                        {doc.filename}
                      </p>
                      <div className="flex items-center gap-2 mt-1 font-mono text-[10px] text-slate-400">
                        <span>{doc.page_count} {doc.page_count === 1 ? 'page' : 'pages'}</span>
                        <span>•</span>
                        <span>{doc.chunk_count} chunks</span>
                      </div>
                      {doc.redactions_count > 0 && (
                        <div className="mt-1 flex items-center gap-1 text-[10px] text-amber-400 font-mono">
                          <Shield className="w-2.5 h-2.5" />
                          <span>{doc.redactions_count} PII scrubbed</span>
                        </div>
                      )}
                    </div>
                  </button>

                  <button
                    onClick={() => onDeleteDocument(doc.document_id)}
                    className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-rose-500/20 text-slate-400 hover:text-rose-400 transition"
                    title="Remove from memory"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Paste Note Modal */}
      {showPasteModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#111827] border border-white/10 rounded-2xl w-full max-w-md p-5 shadow-2xl">
            <h3 className="font-semibold text-sm text-white mb-3 brand-font">Paste Research Note</h3>
            <form onSubmit={handlePasteSubmit} className="space-y-3">
              <div>
                <label className="text-xs text-slate-400 block mb-1">Title</label>
                <input
                  type="text"
                  placeholder="e.g. Architectural Notes"
                  value={noteTitle}
                  onChange={(e) => setNoteTitle(e.target.value)}
                  className="w-full bg-[#0b0f17] border border-white/10 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                  required
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 block mb-1">Content (Markdown or Plaintext)</label>
                <textarea
                  rows={6}
                  placeholder="Paste sensitive excerpts, meeting minutes, or specifications..."
                  value={noteContent}
                  onChange={(e) => setNoteContent(e.target.value)}
                  className="w-full bg-[#0b0f17] border border-white/10 rounded-lg p-3 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 resize-none font-mono"
                  required
                />
              </div>
              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowPasteModal(false)}
                  className="px-3 py-1.5 rounded-lg text-xs text-slate-400 hover:bg-white/5"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/20"
                >
                  Save to RAM
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </aside>
  );
};

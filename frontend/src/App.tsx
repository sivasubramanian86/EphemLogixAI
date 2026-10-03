import React, { useState, useEffect } from 'react';
import { TopNav } from './components/TopNav';
import { SourceManager } from './components/SourceManager';
import { ChatStudio } from './components/ChatStudio';
import { StudioPanel } from './components/StudioPanel';
import {
  DocumentMetadata,
  ChatMessage,
  StudioArtifact,
  StudioArtifactType,
  SessionStats,
  EngineStatus,
  SurgicalCategory,
} from './types';

const API_BASE = '/api';

export const App: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentMetadata[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [stats, setStats] = useState<SessionStats | null>(null);
  const [engineStatus, setEngineStatus] = useState<EngineStatus | null>(null);
  const [surgicalCategories, setSurgicalCategories] = useState<SurgicalCategory[]>([]);
  const [studioArtifact, setStudioArtifact] = useState<StudioArtifact | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isLoadingQuery, setIsLoadingQuery] = useState(false);
  const [isSynthesizing, setIsSynthesizing] = useState(false);
  const [isPurging, setIsPurging] = useState(false);

  // Fetch initial documents, session stats, and engine state
  const fetchSessionData = async () => {
    try {
      const [docsRes, statsRes, engineRes, promptsRes] = await Promise.all([
        fetch(`${API_BASE}/documents`),
        fetch(`${API_BASE}/session/stats`),
        fetch(`${API_BASE}/settings/engine`),
        fetch(`${API_BASE}/surgical/prompts`),
      ]);
      if (docsRes.ok) {
        const docsData: DocumentMetadata[] = await docsRes.json();
        setDocuments(docsData);
        // Default select all loaded docs
        setSelectedDocIds(docsData.map((d) => d.document_id));
      }
      if (statsRes.ok) {
        const statsData: SessionStats = await statsRes.json();
        setStats(statsData);
      }
      if (engineRes.ok) {
        const engineData: EngineStatus = await engineRes.json();
        setEngineStatus(engineData);
      }
      if (promptsRes.ok) {
        const promptsData: SurgicalCategory[] = await promptsRes.json();
        setSurgicalCategories(promptsData);
      }
    } catch {
      // Offline / server starting
    }
  };

  useEffect(() => {
    fetchSessionData();
  }, []);

  // Upload file bytes directly into RAM
  const handleUploadFile = async (file: File) => {
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await fetch(`${API_BASE}/documents/upload`, {
        method: 'POST',
        body: formData,
      });
      if (res.ok) {
        await fetchSessionData();
      }
    } catch {
      alert('Upload failed. Ensure backend server is running.');
    } finally {
      setIsUploading(false);
    }
  };

  // Upload raw text snippet into RAM
  const handleUploadText = async (title: string, content: string) => {
    setIsUploading(true);
    try {
      const res = await fetch(`${API_BASE}/documents/text`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, content }),
      });
      if (res.ok) {
        await fetchSessionData();
      }
    } catch {
      alert('Note upload failed.');
    } finally {
      setIsUploading(false);
    }
  };

  // Delete document from RAM
  const handleDeleteDocument = async (id: string) => {
    try {
      const res = await fetch(`${API_BASE}/documents/${id}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        await fetchSessionData();
        setSelectedDocIds((prev) => prev.filter((dId) => dId !== id));
      }
    } catch {
      alert('Delete failed.');
    }
  };

  // Toggle selection
  const handleToggleSelect = (id: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleSelectAll = () => {
    if (selectedDocIds.length === documents.length) {
      setSelectedDocIds([]);
    } else {
      setSelectedDocIds(documents.map((d) => d.document_id));
    }
  };

  // Chat Query
  const handleSendMessage = async (queryText: string) => {
    const userMsg: ChatMessage = {
      id: `usr_${Date.now()}`,
      sender: 'user',
      text: queryText,
      timestamp: new Date().toLocaleTimeString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setIsLoadingQuery(true);

    try {
      const res = await fetch(`${API_BASE}/chat/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: queryText,
          top_k: 4,
          filter_document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        const assistantMsg: ChatMessage = {
          id: `asst_${Date.now()}`,
          sender: 'assistant',
          text: data.answer,
          citations: data.citations,
          confidence: data.confidence_score,
          model: data.model_used,
          latencyMs: data.latency_ms,
          timestamp: new Date().toLocaleTimeString(),
        };
        setMessages((prev) => [...prev, assistantMsg]);
        await fetchSessionData();
      } else {
        const errMsg: ChatMessage = {
          id: `err_${Date.now()}`,
          sender: 'assistant',
          text: 'Error processing query against memory vector index.',
          timestamp: new Date().toLocaleTimeString(),
        };
        setMessages((prev) => [...prev, errMsg]);
      }
    } catch {
      const errMsg: ChatMessage = {
        id: `err_${Date.now()}`,
        sender: 'assistant',
        text: 'Connection to backend lost. Is EphemLogixAI server running?',
        timestamp: new Date().toLocaleTimeString(),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setIsLoadingQuery(false);
    }
  };

  // Studio Deliverable Generation
  const handleGenerateArtifact = async (type: StudioArtifactType) => {
    setIsSynthesizing(true);
    try {
      const res = await fetch(`${API_BASE}/studio/synthesize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          artifact_type: type,
          filter_document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
        }),
      });

      if (res.ok) {
        const data: StudioArtifact = await res.json();
        setStudioArtifact(data);
      }
    } catch {
      alert('Studio synthesis failed.');
    } finally {
      setIsSynthesizing(false);
    }
  };

  // Purge Session (Zero out RAM)
  const handlePurgeSession = async () => {
    if (!window.confirm('Wipe all in-memory documents, embeddings, and chat history? This cannot be undone.')) {
      return;
    }

    setIsPurging(true);
    try {
      const res = await fetch(`${API_BASE}/session/purge`, {
        method: 'POST',
      });
      if (res.ok) {
        setDocuments([]);
        setSelectedDocIds([]);
        setMessages([]);
        setStudioArtifact(null);
        await fetchSessionData();
      }
    } catch {
      alert('Purge command failed.');
    } finally {
      setIsPurging(false);
    }
  };

  // Toggle inference engine (Gemini Flash vs Local Air-Gapped)
  const handleToggleEngine = async (target: 'gemini' | 'local') => {
    try {
      const res = await fetch(`${API_BASE}/settings/engine`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine: target }),
      });
      if (res.ok) {
        const data: EngineStatus = await res.json();
        setEngineStatus(data);
      }
    } catch {
      alert('Failed to toggle inference engine.');
    }
  };

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden bg-[#0b0f17] text-slate-100">
      {/* Top Telemetry & Purge Nav */}
      <TopNav
        stats={stats}
        engineStatus={engineStatus}
        onToggleEngine={handleToggleEngine}
        onPurge={handlePurgeSession}
        isPurging={isPurging}
      />

      {/* Main 3-Pane Workspace */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left: Sources & Uploads */}
        <SourceManager
          documents={documents}
          selectedDocIds={selectedDocIds}
          onToggleSelect={handleToggleSelect}
          onSelectAll={handleSelectAll}
          onUploadFile={handleUploadFile}
          onUploadText={handleUploadText}
          onDeleteDocument={handleDeleteDocument}
          isUploading={isUploading}
        />

        {/* Center: Grounded Chat Studio */}
        <ChatStudio
          messages={messages}
          onSendMessage={handleSendMessage}
          isLoading={isLoadingQuery}
          hasSources={documents.length > 0}
          surgicalCategories={surgicalCategories}
        />

        {/* Right: NotebookLM Studio Deliverables */}
        <StudioPanel
          onGenerate={handleGenerateArtifact}
          artifact={studioArtifact}
          isSynthesizing={isSynthesizing}
          hasSources={documents.length > 0}
        />
      </div>
    </div>
  );
};

export default App;

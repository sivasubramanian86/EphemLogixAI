export interface DocumentMetadata {
  document_id: string;
  filename: string;
  file_type: string;
  page_count: number;
  char_count: number;
  chunk_count: number;
  redactions_count: number;
}

export interface CitationItem {
  index: number;
  chunk_id: string;
  document_id: string;
  source_name: string;
  page_number: number;
  snippet: string;
  similarity_score: number;
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  citations?: CitationItem[];
  confidence?: number;
  model?: string;
  latencyMs?: number;
  timestamp: string;
}

export interface StudioArtifact {
  artifact_type: 'brief' | 'study_guide' | 'faq' | 'podcast';
  title: string;
  content_markdown: string;
  sources_used: string[];
}

export interface SessionStats {
  active_documents: number;
  total_chunks: number;
  total_characters: number;
  total_redactions: number;
  estimated_ram_kb: number;
  documents: DocumentMetadata[];
}

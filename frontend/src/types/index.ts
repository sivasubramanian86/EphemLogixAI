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

export interface FlashcardItem {
  id: number;
  front: string;
  back: string;
  category: string;
  page: number;
  citation: string;
}

export interface QuizQuestion {
  id: number;
  question: string;
  options: string[];
  correct_idx: number;
  explanation: string;
  page: number;
}

export interface DialogueTurn {
  speaker: string;
  text: string;
}

export interface MetricCard {
  label: string;
  value: string;
  desc: string;
}

export type StudioArtifactType =
  | 'detailed_analysis'
  | 'flashcards'
  | 'quiz'
  | 'podcast'
  | 'infographic'
  | 'brief'
  | 'study_guide'
  | 'faq'
  | 'veo_video';

export interface SurgicalPromptItem {
  id: string;
  label: string;
  query: string;
}

export interface SurgicalCategory {
  category: string;
  icon: string;
  prompts: SurgicalPromptItem[];
}

export interface EngineStatus {
  engine: 'gemini' | 'local';
  model: string;
  airgap_mode: boolean;
  uses_cloud_credits: boolean;
  gcp_project: string | null;
  gcp_location: string | null;
  fallback_models: string[];
}

export interface StudioStructuredData {
  cards?: FlashcardItem[];
  total_cards?: number;
  questions?: QuizQuestion[];
  total_questions?: number;
  dialogue?: DialogueTurn[];
  total_turns?: number;
  mermaid?: string;
  metrics?: MetricCard[];
  [key: string]: any;
}

export interface StudioArtifact {
  artifact_type: StudioArtifactType;
  title: string;
  content_markdown: string;
  sources_used: string[];
  structured_data?: StudioStructuredData | null;
}

export interface SessionStats {
  active_documents: number;
  total_chunks: number;
  total_characters: number;
  total_redactions: number;
  estimated_ram_kb: number;
  documents: DocumentMetadata[];
}

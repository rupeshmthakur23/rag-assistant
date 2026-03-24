export interface Source {
  chunk_id: number;
  source: string;
  score: number;
  text_preview: string;
}

export interface AskResponse {
  answer: string;
  sources: Source[];
  model: string;
  error: string | null;
}

export interface HealthResponse {
  status: string;
  index_ready: boolean;
  num_chunks: number;
  backend: string;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  model?: string;
  timestamp: number;
}

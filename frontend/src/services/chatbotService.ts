import axios from 'axios';
import { API_BASE_URL } from '../config';

export interface SourceChunk {
  chunk_id: string;
  chunk_text: string;
  chunk_index: number;
  score: number;
  document_id?: string;
  filename?: string;
}

export interface SourceDocument {
  document_id: string;
  filename: string;
  metadata: Record<string, any>;
}

export interface UploadResponse {
  kb_item_id: string;
  chunks_created: number;
  index_id: string;
  timestamp: string;
}

export interface ChatResponse {
  answer: string;
  source_chunks: SourceChunk[];
  source_documents: SourceDocument[];
  session_id?: string;
  timestamp: string;
}

export const uploadKB = async (projectId: string, file: File): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('project_id', projectId);

  const response = await axios.post(`${API_BASE_URL}/chatbot/upload-kb`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
};

export const queryChatbot = async (
  projectId: string,
  query: string,
  sessionId?: string
): Promise<ChatResponse> => {
  const response = await axios.post(`${API_BASE_URL}/chatbot/query`, {
    query,
    project_id: projectId,
    session_id: sessionId,
  });

  return response.data;
};


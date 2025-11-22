import axios from 'axios';

// API base URL - empty string means same origin (proxied through nginx)
const API_BASE_URL = process.env.REACT_APP_API_URL || '';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Knowledge Base API
export const knowledgeBaseAPI = {
  uploadDocument: async (file, productName) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('product_name', productName);

    const response = await api.post('/api/knowledge-base/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  uploadDocumentsBulk: async (files, productName) => {
    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });
    formData.append('product_name', productName);

    const response = await api.post('/api/knowledge-base/upload-bulk', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  listProducts: async () => {
    const response = await api.get('/api/knowledge-base/products');
    return response.data;
  },

  deleteProduct: async (productId) => {
    const response = await api.delete(`/api/knowledge-base/products/${productId}`);
    return response.data;
  },

  getProductInfo: async (productId) => {
    const response = await api.get(`/api/knowledge-base/products/${productId}`);
    return response.data;
  },

  listDocuments: async (productId) => {
    const response = await api.get(`/api/knowledge-base/products/${productId}/documents`);
    return response.data;
  },

  deleteDocument: async (productId, documentId) => {
    const response = await api.delete(`/api/knowledge-base/products/${productId}/documents/${documentId}`);
    return response.data;
  },
};

// Question Answer API
export const qaAPI = {
  askQuestion: async (question, productIds) => {
    const response = await api.post('/api/qa/ask', {
      question,
      product_ids: productIds,
    });
    return response.data;
  },

  checkHealth: async () => {
    const response = await api.get('/api/qa/health');
    return response.data;
  },
};

// Questionnaire API
export const questionnaireAPI = {
  processQuestionnaire: async (file, productIds, customPrompt = null, questionColumn = null, answerColumn = null) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('product_ids', productIds.join(','));
    
    if (customPrompt) {
      formData.append('custom_prompt', customPrompt);
    }
    
    if (questionColumn) {
      formData.append('question_column', questionColumn);
    }
    
    if (answerColumn) {
      formData.append('answer_column', answerColumn);
    }

    const response = await api.post('/api/questionnaire/process', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  previewQuestionnaire: async (filename) => {
    const response = await api.get(`/api/questionnaire/preview/${filename}`);
    return response.data;
  },

  rePromptQuestionnaire: async (filename, rowIndex, question, productIds, customPrompt = null) => {
    const formData = new FormData();
    formData.append('filename', filename);
    formData.append('row_index', rowIndex);
    formData.append('question', question);
    formData.append('product_ids', productIds.join(','));
    
    if (customPrompt) {
      formData.append('custom_prompt', customPrompt);
    }

    const response = await api.post('/api/questionnaire/re-prompt', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  downloadQuestionnaire: (filename) => {
    return `${API_BASE_URL}/api/questionnaire/download/${filename}`;
  },
};

export default api;


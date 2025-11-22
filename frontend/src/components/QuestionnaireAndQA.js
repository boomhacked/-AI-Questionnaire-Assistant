import React, { useState, useEffect } from 'react';
import { knowledgeBaseAPI, qaAPI, questionnaireAPI } from '../services/api';
import './QuestionnaireAndQA.css';

function QuestionnaireAndQA() {
  const [products, setProducts] = useState([]);
  const [selectedProducts, setSelectedProducts] = useState([]);
  const [mode, setMode] = useState('single'); // 'single' or 'batch'
  
  // Single Question State
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState([]);
  const [loadingQuestion, setLoadingQuestion] = useState(false);
  
  // Batch Questionnaire State
  const [file, setFile] = useState(null);
  const [customPrompt, setCustomPrompt] = useState('');
  const [loadingBatch, setLoadingBatch] = useState(false);
  const [batchResult, setBatchResult] = useState(null);
  const [previewData, setPreviewData] = useState(null);
  const [showPreview, setShowPreview] = useState(false);
  const [editingRow, setEditingRow] = useState(null);
  const [rePromptText, setRePromptText] = useState('');
  
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    loadProducts();
  }, []);

  const loadProducts = async () => {
    try {
      const data = await knowledgeBaseAPI.listProducts();
      setProducts(data);
    } catch (err) {
      setError('Failed to load products: ' + err.message);
    }
  };

  const handleProductToggle = (productId) => {
    setSelectedProducts(prev =>
      prev.includes(productId)
        ? prev.filter(id => id !== productId)
        : [...prev, productId]
    );
  };

  // Single Question Handler
  const handleAskQuestion = async (e) => {
    e.preventDefault();
    
    if (!question.trim()) {
      setError('Please enter a question');
      return;
    }

    if (selectedProducts.length === 0) {
      setError('Please select at least one product');
      return;
    }

    setLoadingQuestion(true);
    setError('');
    setAnswer('');
    setSources([]);

    try {
      const result = await qaAPI.askQuestion(question, selectedProducts);
      setAnswer(result.answer);
      setSources(result.sources || []);
    } catch (err) {
      setError('Failed to get answer: ' + err.response?.data?.detail || err.message);
    } finally {
      setLoadingQuestion(false);
    }
  };

  // Batch Questionnaire Handler
  const handleProcessQuestionnaire = async (e) => {
    e.preventDefault();
    
    if (!file) {
      setError('Please select a file');
      return;
    }

    if (selectedProducts.length === 0) {
      setError('Please select at least one product');
      return;
    }

    setLoadingBatch(true);
    setError('');
    setBatchResult(null);

    try {
      const result = await questionnaireAPI.processQuestionnaire(
        file,
        selectedProducts,
        customPrompt || null,
        null,
        null
      );
      
      setBatchResult(result);
      setMessage(`✓ ${result.message}`);
      setFile(null);
      document.getElementById('questionnaire-file-input').value = '';
    } catch (err) {
      setError('Processing failed: ' + err.response?.data?.detail || err.message);
    } finally {
      setLoadingBatch(false);
    }
  };

  const handlePreviewQuestionnaire = async () => {
    if (batchResult) {
      try {
        setLoadingBatch(true);
        const preview = await questionnaireAPI.previewQuestionnaire(batchResult.output_filename);
        setPreviewData(preview);
        setShowPreview(true);
      } catch (err) {
        setError('Failed to load preview: ' + err.response?.data?.detail || err.message);
      } finally {
        setLoadingBatch(false);
      }
    }
  };

  const handleRePrompt = async (rowIndex, question) => {
    try {
      setLoadingBatch(true);
      const result = await questionnaireAPI.rePromptQuestionnaire(
        batchResult.output_filename,
        rowIndex,
        question,
        selectedProducts,
        rePromptText || null
      );
      setMessage(`✓ ${result.message}`);
      // Reload preview
      await handlePreviewQuestionnaire();
      setEditingRow(null);
      setRePromptText('');
    } catch (err) {
      setError('Re-prompt failed: ' + err.response?.data?.detail || err.message);
    } finally {
      setLoadingBatch(false);
    }
  };

  const handleDownloadQuestionnaire = () => {
    if (batchResult) {
      window.location.href = questionnaireAPI.downloadQuestionnaire(batchResult.output_filename);
    }
  };

  return (
    <div className="questionnaire-qa">
      <h2>🤖 AI Question Answering</h2>

      {/* Product Selection */}
      <div className="product-selection card">
        <h3>Select Knowledge Base(s)</h3>
        {products.length === 0 ? (
          <p className="empty-state">No products available. Please upload documents first.</p>
        ) : (
          <div className="product-checkboxes">
            {products.map((product) => (
              <label key={product.product_id} className="checkbox-label">
                <input
                  type="checkbox"
                  checked={selectedProducts.includes(product.product_id)}
                  onChange={() => handleProductToggle(product.product_id)}
                />
                <span>{product.product_name}</span>
                <span className="product-meta">({product.document_count} docs)</span>
              </label>
            ))}
          </div>
        )}
      </div>

      {/* Mode Selector */}
      <div className="mode-selector card">
        <button
          className={`mode-btn ${mode === 'single' ? 'active' : ''}`}
          onClick={() => setMode('single')}
        >
          💬 Single Question
        </button>
        <button
          className={`mode-btn ${mode === 'batch' ? 'active' : ''}`}
          onClick={() => setMode('batch')}
        >
          📋 Batch Questionnaire
        </button>
      </div>

      {/* Single Question Mode */}
      {mode === 'single' && (
        <div className="single-question-section card">
          <h3>Ask a Question</h3>
          <form onSubmit={handleAskQuestion}>
            <div className="form-group">
              <label>Your Question *</label>
              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="e.g., Does the software support SSO?"
                rows="3"
                required
              />
            </div>

            <button type="submit" disabled={loadingQuestion || selectedProducts.length === 0} className="btn-primary">
              {loadingQuestion ? '⏳ Thinking...' : '🔍 Get Answer'}
            </button>
          </form>

          {answer && (
            <div className="answer-section">
              <h4>Answer:</h4>
              <div className="answer-text">{answer}</div>
              
              {sources.length > 0 && (
                <div className="sources">
                  <h5>Sources:</h5>
                  <ul>
                    {sources.map((source, idx) => (
                      <li key={idx}>{source}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Batch Questionnaire Mode */}
      {mode === 'batch' && (
        <div className="batch-questionnaire-section card">
          <h3>Process Questionnaire</h3>
          <form onSubmit={handleProcessQuestionnaire}>
            <div className="form-group">
              <label>Questionnaire File * (CSV, XLSX)</label>
              <input
                id="questionnaire-file-input"
                type="file"
                onChange={(e) => setFile(e.target.files[0])}
                accept=".csv,.xlsx,.xls,.docx,.doc"
                required
              />
              <small>Supported: CSV, Excel (.xlsx, .xls), Word (.docx, .doc). Auto-detects columns.</small>
            </div>

            <div className="form-group">
              <label>Custom Instructions (Optional)</label>
              <textarea
                value={customPrompt}
                onChange={(e) => setCustomPrompt(e.target.value)}
                placeholder="e.g., Keep answers concise and under 100 words. Use bullet points when listing features."
                rows="3"
              />
            </div>

            <button type="submit" disabled={loadingBatch || selectedProducts.length === 0} className="btn-primary">
              {loadingBatch ? '⏳ Processing...' : '🚀 Process Questionnaire'}
            </button>
          </form>

          {batchResult && (
            <div className="batch-result">
              <div className="result-info">
                <p>✓ Processed {batchResult.questions_processed} questions</p>
                {batchResult.detected_columns && (
                  <p className="detected-info">
                    Auto-detected columns: Question="{batchResult.detected_columns.question_column}", 
                    Answer="{batchResult.detected_columns.answer_column}"
                  </p>
                )}
              </div>
              <div style={{display: 'flex', gap: '10px', marginTop: '10px'}}>
                <button onClick={handlePreviewQuestionnaire} className="btn-primary">
                  👁️ Preview & Edit Answers
                </button>
                <button onClick={handleDownloadQuestionnaire} className="btn-success">
                  ⬇️ Download Completed Questionnaire
                </button>
              </div>
            </div>
          )}

          {/* Preview Modal */}
          {showPreview && previewData && (
            <div className="preview-modal">
              <div className="preview-content">
                <div className="preview-header">
                  <h3>📝 Preview: {previewData.filename}</h3>
                  <button onClick={() => setShowPreview(false)} className="btn-close">✕</button>
                </div>
                <div className="preview-body">
                  <p><strong>Total rows:</strong> {previewData.row_count}</p>
                  <div className="preview-table-container">
                    <table className="preview-table">
                      <thead>
                        <tr>
                          {previewData.columns.map((col, idx) => (
                            <th key={idx}>{col}</th>
                          ))}
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {previewData.data.map((row, rowIdx) => (
                          <tr key={rowIdx}>
                            {previewData.columns.map((col, colIdx) => (
                              <td key={colIdx}>{row[col]}</td>
                            ))}
                            <td>
                              {editingRow === rowIdx ? (
                                <div className="edit-row">
                                  <input
                                    type="text"
                                    value={rePromptText}
                                    onChange={(e) => setRePromptText(e.target.value)}
                                    placeholder="Custom instructions (optional)"
                                    style={{marginBottom: '5px', width: '100%'}}
                                  />
                                  <button
                                    onClick={() => {
                                      const questionCol = previewData.columns.find(c => c.toLowerCase().includes('question'));
                                      handleRePrompt(rowIdx, row[questionCol]);
                                    }}
                                    className="btn-small btn-primary"
                                    disabled={loadingBatch}
                                  >
                                    {loadingBatch ? '⏳' : '✓ Apply'}
                                  </button>
                                  <button
                                    onClick={() => {
                                      setEditingRow(null);
                                      setRePromptText('');
                                    }}
                                    className="btn-small"
                                  >
                                    Cancel
                                  </button>
                                </div>
                              ) : (
                                <button
                                  onClick={() => setEditingRow(rowIdx)}
                                  className="btn-small"
                                  title="Re-generate answer with custom prompt"
                                >
                                  🔄 Re-prompt
                                </button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
                <div className="preview-footer">
                  <button onClick={() => setShowPreview(false)} className="btn-secondary">Close Preview</button>
                  <button onClick={handleDownloadQuestionnaire} className="btn-success">
                    ⬇️ Download File
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Messages */}
      {message && <div className="message success">{message}</div>}
      {error && <div className="message error">{error}</div>}
    </div>
  );
}

export default QuestionnaireAndQA;
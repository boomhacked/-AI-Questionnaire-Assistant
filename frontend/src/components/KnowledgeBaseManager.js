import React, { useState, useEffect } from 'react';
import { knowledgeBaseAPI } from '../services/api';
import './KnowledgeBaseManager.css';

function KnowledgeBaseManager() {
  const [products, setProducts] = useState([]);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [files, setFiles] = useState([]);
  const [productName, setProductName] = useState('');
  const [loading, setLoading] = useState(false);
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

  const handleFilesChange = (e) => {
    setFiles(Array.from(e.target.files));
    setError('');
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    
    if (files.length === 0 || !productName) {
      setError('Please fill in all fields');
      return;
    }

    setLoading(true);
    setMessage('');
    setError('');

    try {
      // Use bulk upload for multiple files, single upload for one file
      let result;
      if (files.length === 1) {
        result = await knowledgeBaseAPI.uploadDocument(files[0], productName);
        setMessage(`✓ Successfully uploaded ${result.filename} to ${result.product_name} (${result.chunks_created} chunks created)`);
      } else {
        result = await knowledgeBaseAPI.uploadDocumentsBulk(files, productName);
        let msg = `✓ Successfully uploaded ${result.successful_files} of ${result.total_files} files to ${result.product_name}`;
        if (result.errors.length > 0) {
          msg += `\n⚠️ ${result.failed_files} file(s) failed: ${result.errors.map(e => e.filename).join(', ')}`;
        }
        setMessage(msg);
      }
      setFiles([]);
      setProductName('');
      document.getElementById('files-input').value = '';
      await loadProducts();
    } catch (err) {
      setError('Upload failed: ' + err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteDocument = async (productId, documentId, filename) => {
    if (!window.confirm(`Delete document "${filename}"?`)) {
      return;
    }

    try {
      await knowledgeBaseAPI.deleteDocument(productId, documentId);
      setMessage(`✓ Deleted ${filename}`);
      await loadProducts();
    } catch (err) {
      setError('Delete failed: ' + err.response?.data?.detail || err.message);
    }
  };

  const handleDeleteProduct = async (productId) => {
    const product = products.find(p => p.product_id === productId);
    if (!window.confirm(`Delete entire product "${product?.product_name}" and all its documents?`)) {
      return;
    }

    try {
      await knowledgeBaseAPI.deleteProduct(productId);
      setMessage(`✓ Deleted product ${product?.product_name}`);
      setSelectedProduct(null);
      await loadProducts();
    } catch (err) {
      setError('Delete failed: ' + err.response?.data?.detail || err.message);
    }
  };

  const toggleProductExpand = (productId) => {
    setSelectedProduct(selectedProduct === productId ? null : productId);
  };

  return (
    <div className="knowledge-base-manager">
      <h2>📚 Knowledge Base Management</h2>

      {/* Upload Section */}
      <div className="upload-section card">
        <h3>File Upload (Single or Multiple Files)</h3>
        <form onSubmit={handleUpload}>
          <div className="form-group">
            <label>Product Name *</label>
            <input
              type="text"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="e.g., Product A, Company Directive, Security Policies"
              required
            />
            <small>Enter a product name. All files will be uploaded to the same product.</small>
          </div>

          <div className="form-group">
            <label>Document File(s) *</label>
            <input
              id="files-input"
              type="file"
              onChange={handleFilesChange}
              accept=".pdf,.csv,.xlsx,.xls,.docx,.doc"
              multiple
              required
            />
            <small>Select one or multiple files. Supported formats: PDF, CSV, Excel (.xlsx, .xls), Word (.docx, .doc)</small>
            {files.length > 0 && <small style={{display: 'block', marginTop: '5px', color: '#2196f3'}}>Selected: {files.length} file(s)</small>}
          </div>

          <button type="submit" disabled={loading} className="btn-primary">
            {loading ? '⏳ Uploading...' : '📤 Upload Document(s)'}
          </button>
        </form>
      </div>

      {/* Products List */}
      <div className="products-section card">
        <h3>Existing Products ({products.length})</h3>
        {products.length === 0 ? (
          <p className="empty-state">No products yet. Upload your first document above.</p>
        ) : (
          <div className="products-list">
            {products.map((product) => (
              <div key={product.product_id} className="product-item">
                <div className="product-header" onClick={() => toggleProductExpand(product.product_id)}>
                  <div className="product-info">
                    <span className="product-icon">{selectedProduct === product.product_id ? '📂' : '📁'}</span>
                    <span className="product-name">{product.product_name}</span>
                    <span className="product-meta">
                      {product.document_count} document{product.document_count !== 1 ? 's' : ''} • {product.total_chunks} chunks
                    </span>
                  </div>
                  <div className="product-actions" onClick={(e) => e.stopPropagation()}>
                    <button
                      onClick={() => handleDeleteProduct(product.product_id)}
                      className="btn-delete"
                      title="Delete entire product"
                    >
                      🗑️ Delete Product
                    </button>
                  </div>
                </div>

                {selectedProduct === product.product_id && product.documents && product.documents.length > 0 && (
                  <div className="documents-list">
                    <h4>Documents:</h4>
                    {product.documents.map((doc) => (
                      <div key={doc.document_id} className="document-item">
                        <div className="document-info">
                          <span className="document-name">📄 {doc.filename}</span>
                          <span className="document-meta">
                            {doc.chunk_count} chunks • Uploaded: {new Date(doc.uploaded_at).toLocaleDateString()}
                          </span>
                        </div>
                        <button
                          onClick={() => handleDeleteDocument(product.product_id, doc.document_id, doc.filename)}
                          className="btn-delete-doc"
                          title="Delete this document"
                        >
                          ❌
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Messages */}
      {message && <div className="message success">{message}</div>}
      {error && <div className="message error">{error}</div>}
    </div>
  );
}

export default KnowledgeBaseManager;


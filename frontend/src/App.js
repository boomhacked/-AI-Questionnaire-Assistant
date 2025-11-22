import React, { useState } from 'react';
import KnowledgeBaseManager from './components/KnowledgeBaseManager';
import QuestionnaireAndQA from './components/QuestionnaireAndQA';
import './App.css';

function App() {
  const [activeTab, setActiveTab] = useState('knowledge-base');

  return (
    <div className="App">
      <header className="App-header">
        <h1>🤖 AI Questionnaire Assistant</h1>
        <p>Intelligent document-based question answering system</p>
      </header>

      <nav className="App-nav">
        <button
          className={`nav-btn ${activeTab === 'knowledge-base' ? 'active' : ''}`}
          onClick={() => setActiveTab('knowledge-base')}
        >
          📚 Knowledge Base
        </button>
        <button
          className={`nav-btn ${activeTab === 'qa' ? 'active' : ''}`}
          onClick={() => setActiveTab('qa')}
        >
          💬 Q&A / Questionnaires
        </button>
      </nav>

      <main className="App-main">
        {activeTab === 'knowledge-base' && <KnowledgeBaseManager />}
        {activeTab === 'qa' && <QuestionnaireAndQA />}
      </main>

      <footer className="App-footer">
        <p>Powered by Llama 3 8B • RAG Architecture • ChromaDB</p>
      </footer>
    </div>
  );
}

export default App;


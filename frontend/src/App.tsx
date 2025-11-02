import React, { useState, useRef, useEffect } from 'react';
import './App.css';
import Chatbot from './components/Chatbot';
import FileUpload from './components/FileUpload';
import { API_BASE_URL } from './config';

function App() {
  const [projectId] = useState('default-project');

  return (
    <div className="App">
      <header className="App-header">
        <h1>📚 SRS Creator RAG Chatbot</h1>
        <p>Query your Knowledge Base with full evidence traceability</p>
      </header>
      
      <div className="App-content">
        <FileUpload projectId={projectId} />
        <Chatbot projectId={projectId} />
      </div>
    </div>
  );
}

export default App;


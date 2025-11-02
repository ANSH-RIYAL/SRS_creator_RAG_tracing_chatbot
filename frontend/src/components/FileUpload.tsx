import React, { useState } from 'react';
import './FileUpload.css';
import { uploadKB } from '../services/chatbotService';

interface FileUploadProps {
  projectId: string;
}

const FileUpload: React.FC<FileUploadProps> = ({ projectId }) => {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<string>('');

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setUploadStatus('');
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    setIsUploading(true);
    setUploadStatus('Uploading...');

    try {
      const result = await uploadKB(projectId, file);
      setUploadStatus(`✅ Success! Created ${result.chunks_created} chunks.`);
      setFile(null);
      
      // Reset input
      const input = document.getElementById('file-input') as HTMLInputElement;
      if (input) input.value = '';
    } catch (error) {
      console.error('Upload error:', error);
      setUploadStatus('❌ Upload failed. Please try again.');
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="file-upload-container">
      <div className="file-upload-header">
        <h2>📤 Upload KB</h2>
        <p>Add knowledge base files to the system</p>
      </div>

      <div className="file-upload-content">
        <div className="upload-area">
          <label htmlFor="file-input" className="upload-button">
            {file ? file.name : 'Choose File'}
          </label>
          <input
            id="file-input"
            type="file"
            onChange={handleFileChange}
            accept=".pdf,.txt,.md,.docx"
            style={{ display: 'none' }}
          />
        </div>

        {file && (
          <div className="file-preview">
            <p>
              <strong>File:</strong> {file.name}
            </p>
            <p>
              <strong>Size:</strong> {(file.size / 1024).toFixed(2)} KB
            </p>
          </div>
        )}

        <button
          onClick={handleUpload}
          disabled={!file || isUploading}
          className="upload-submit"
        >
          {isUploading ? 'Uploading...' : 'Upload & Process'}
        </button>

        {uploadStatus && (
          <div className={`upload-status ${uploadStatus.includes('Success') ? 'success' : 'error'}`}>
            {uploadStatus}
          </div>
        )}
      </div>

      <div className="upload-info">
        <h3>Supported Formats</h3>
        <ul>
          <li>📄 PDF (.pdf)</li>
          <li>📝 Text (.txt)</li>
          <li>📋 Markdown (.md)</li>
          <li>📑 Word (.docx)</li>
        </ul>
      </div>
    </div>
  );
};

export default FileUpload;


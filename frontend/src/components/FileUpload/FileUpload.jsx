import React, { useState } from 'react';
import OrchestrationDashboard from '../OrchestrationDashboard/OrchestrationDashboard';

const FileUpload = () => {
    const [uploadStatus, setUploadStatus] = useState('idle'); // idle, uploading, completed, error
    const [uploadResults, setUploadResults] = useState(null);
    const [orchestrationData, setOrchestrationData] = useState(null);
    const [error, setError] = useState(null);

    const handleFileUpload = async (files) => {
        setUploadStatus('uploading');
        setError(null);

        try {
            const formData = new FormData();
            
            // Add files to form data
            for (let i = 0; i < files.length; i++) {
                formData.append('customerLog', files[i]);
            }

            console.log('[FileUpload] Uploading files:', files.length);

            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`Upload failed: ${response.status}`);
            }

            const results = await response.json();
            console.log('[FileUpload] Upload results:', results);

            setUploadResults(results);
            setUploadStatus('completed');

            // Extract orchestration metadata
            const orchestrationMetadata = results.find(
                item => item.key === '_orchestration_metadata'
            );

            if (orchestrationMetadata && orchestrationMetadata.value) {
                console.log('[FileUpload] Found orchestration metadata:', orchestrationMetadata.value);
                setOrchestrationData(orchestrationMetadata.value);
            } else {
                console.warn('[FileUpload] No orchestration metadata found in results');
            }

        } catch (err) {
            console.error('[FileUpload] Upload error:', err);
            setError(err.message);
            setUploadStatus('error');
        }
    };

    const handleFileDrop = (e) => {
        e.preventDefault();
        const files = Array.from(e.dataTransfer.files);
        handleFileUpload(files);
    };

    const handleFileInput = (e) => {
        const files = Array.from(e.target.files);
        handleFileUpload(files);
    };

    const resetUpload = () => {
        setUploadStatus('idle');
        setUploadResults(null);
        setOrchestrationData(null);
        setError(null);
    };

    // Show orchestration dashboard if upload is completed and we have orchestration data
    if (uploadStatus === 'completed' && orchestrationData) {
        return (
            <div className="file-upload-container">
                <div className="upload-header">
                    <h2>File Upload Complete</h2>
                    <button onClick={resetUpload} className="reset-button">
                        Upload New Files
                    </button>
                </div>
                
                <div className="upload-info-summary">
                    <div className="info-item">
                        <span className="info-label">Flight ID:</span>
                        <span className="info-value">{orchestrationData.flight_id}</span>
                    </div>
                    <div className="info-item">
                        <span className="info-label">Orchestration ID:</span>
                        <span className="info-value">{orchestrationData.orchestration_id}</span>
                    </div>
                    <div className="info-item">
                        <span className="info-label">Status:</span>
                        <span className="info-value">{orchestrationData.orchestration_status}</span>
                    </div>
                    <div className="info-item">
                        <span className="info-label">Chat System:</span>
                        <span className="info-value">
                            {orchestrationData.autonomous_agents ? '✅ Unified with AI Context' : '❌ Basic'}
                        </span>
                    </div>
                </div>
                
                <OrchestrationDashboard orchestrationData={orchestrationData} />
            </div>
        );
    }

    return (
        <div className="file-upload-container">
            <div className="upload-area">
                <h2>Upload ULog Files</h2>
                
                {uploadStatus === 'idle' && (
                    <div
                        className="drop-zone"
                        onDrop={handleFileDrop}
                        onDragOver={(e) => e.preventDefault()}
                        onDragEnter={(e) => e.preventDefault()}
                    >
                        <div className="drop-zone-content">
                            <div className="upload-icon">📁</div>
                            <p>Drag and drop ULog files here</p>
                            <p>or</p>
                            <input
                                type="file"
                                multiple
                                accept=".ulg"
                                onChange={handleFileInput}
                                style={{ display: 'none' }}
                                id="file-input"
                            />
                            <label htmlFor="file-input" className="file-input-label">
                                Choose Files
                            </label>
                        </div>
                    </div>
                )}

                {uploadStatus === 'uploading' && (
                    <div className="upload-progress">
                        <div className="progress-indicator">
                            <div className="spinner"></div>
                            <p>Uploading and processing files...</p>
                            <p className="progress-note">
                                The AI agents will start automatically once processing is complete.
                            </p>
                        </div>
                    </div>
                )}

                {uploadStatus === 'error' && (
                    <div className="upload-error">
                        <div className="error-icon">❌</div>
                        <h3>Upload Failed</h3>
                        <p>{error}</p>
                        <button onClick={resetUpload} className="retry-button">
                            Try Again
                        </button>
                    </div>
                )}

                {uploadStatus === 'completed' && !orchestrationData && (
                    <div className="upload-success">
                        <div className="success-icon">✅</div>
                        <h3>Upload Successful</h3>
                        <p>Files processed successfully, but no orchestration data found.</p>
                        <button onClick={resetUpload} className="reset-button">
                            Upload More Files
                        </button>
                    </div>
                )}
            </div>

            <div className="upload-info">
                <h3>How it works:</h3>
                <ol>
                    <li>Upload your ULog files</li>
                    <li>Files are processed automatically</li>
                    <li>AI agents start working autonomously</li>
                    <li>Get real-time updates as agents work</li>
                    <li>Chat with AI about your flight data</li>
                </ol>
            </div>
        </div>
    );
};

export default FileUpload; 
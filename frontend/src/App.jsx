import React, { useState, useRef, useEffect } from 'react';
import './index.css';

function App() {
  const [files, setFiles] = useState([]);
  const [progress, setProgress] = useState(0);
  const [statusText, setStatusText] = useState('');
  const [results, setResults] = useState([]);
  const [error, setError] = useState('');
  const wsRef = useRef(null);

  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host || 'localhost:8000';

    // Read the session_id cookie (set by server on page load)
    const getCookie = (name) => {
      const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
      return match ? match[2] : null;
    };

    const sessionId = getCookie('session_id');
    // Pass session_id as query param — most reliable cross-browser WS auth
    const wsUrl = `${protocol}//${host}/ws/upload${sessionId ? `?session_id=${sessionId}` : ''}`;
    
    const connect = () => {
      console.log("Connecting to WebSocket...");
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log("WebSocket Connected");
        setError('');
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.error) {
          setError(data.error);
          setProgress(0);
          setStatusText('');
        } else if (data.status === 'ready') {
          // This is triggered by our metadata send
          console.log("Server ready, sending files...");
        } else if (data.progress) {
          const pct = (data.current / data.total) * 100;
          setProgress(pct);
          setStatusText(data.message);
        } else if (data.complete) {
          setResults(data.results);
          setProgress(100);
          setStatusText('Processing Complete!');
        }
      };

      ws.onclose = () => {
        console.log("WebSocket Closed");
        // Attempt to reconnect after 3 seconds if not unmounted
        setTimeout(() => connect(), 3000);
      };

      ws.onerror = (err) => {
        console.error("WebSocket Error:", err);
        setError("Connection failed. Retrying...");
      };
    };

    connect();
    return () => {
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  }, []);

  const sendFiles = async (fileList) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      setError("Waiting for connection...");
      return;
    }

    const totalSize = fileList.reduce((acc, f) => acc + f.size, 0);
    
    // 1. Send Metadata
    wsRef.current.send(JSON.stringify({
      file_count: fileList.length,
      total_size: totalSize
    }));

    // 2. We don't wait for 'ready' message in this simplified flow 
    // but the server expects binaries immediately after the metadata string
    for (let i = 0; i < fileList.length; i++) {
      const arrayBuffer = await fileList[i].arrayBuffer();
      wsRef.current.send(arrayBuffer);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const droppedFiles = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'));
    startUpload(droppedFiles);
  };

  const handleFileSelect = (e) => {
    const selectedFiles = Array.from(e.target.files).filter(f => f.type.startsWith('image/'));
    startUpload(selectedFiles);
  };

  const startUpload = (selectedFiles) => {
    if (selectedFiles.length === 0) return;
    setError('');
    setResults([]);
    setProgress(0);
    setStatusText('Processing...');
    setFiles(selectedFiles);
    sendFiles(selectedFiles);
  };

  return (
    <div className="container">
      <h1>Screenshot Extractor Pro</h1>
      
      {error && <div className="error-text">{error}</div>}

      <div 
        className="dropzone" 
        onDragOver={(e) => e.preventDefault()} 
        onDrop={handleDrop}
        onClick={() => document.getElementById('file-upload').click()}
      >
        <p>Drag & Drop Images Here</p>
        <p style={{fontSize: '0.8rem', opacity: 0.7}}>(Up to 50MB total per session)</p>
        <input 
          id="file-upload" 
          type="file" 
          multiple 
          accept="image/*" 
          onChange={handleFileSelect} 
          style={{display: 'none'}} 
        />
      </div>

      {(progress > 0 || statusText) && (
        <div style={{marginBottom: '2rem'}}>
          <div className="progress-container">
            <div className="progress-bar" style={{width: `${progress}%`}}></div>
            <div className="progress-text">{Math.round(progress)}%</div>
          </div>
          <div style={{textAlign: 'center', fontSize: '0.9rem', color: '#94a3b8'}}>{statusText}</div>
        </div>
      )}

      <div>
        {results.map((res, i) => (
          <div key={i} className="result-card">
            <div style={{display: 'flex', justifyContent: 'space-between'}}>
              <h3 style={{margin: 0}}>Image {res.id + 1}</h3>
              <span style={{color: '#818cf8', fontSize: '0.8rem'}}>Language: {res.language || 'N/A'}</span>
            </div>
            
            {res.error ? (
              <div className="error-text">Error: {res.error}</div>
            ) : (
              <div className="image-preview">
                <div style={{flex: 1}}>
                  <div style={{fontSize: '0.8rem', marginBottom: '0.5rem', color: '#94a3b8'}}>Pre-processed (OpenCV)</div>
                  <img src={res.debug_image} alt="Pre-processed" />
                </div>
                <div style={{flex: 1, display: 'flex', flexDirection: 'column'}}>
                  <div style={{fontSize: '0.8rem', marginBottom: '0.5rem', color: '#94a3b8'}}>Extracted JSON / Text</div>
                  <div className="text-output" style={{flex: 1}}>{res.text || 'No text found.'}</div>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;

import React, { useState, useEffect, useCallback } from 'react';
import Chat from './Chat';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [health, setHealth] = useState({ status: 'checking', models: [] });
  const [selectedModel, setSelectedModel] = useState('phi3:mini');

  const checkHealth = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      const data = await response.json();
      setHealth(data);
      if (data.models.length > 0 && !data.models.includes(selectedModel)) {
        setSelectedModel(data.models[0]);
      }
    } catch (error) {
      console.error('Health check failed:', error);
      setHealth({ status: 'unhealthy', models: [] });
    }
  }, [selectedModel]);

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 30000); // Check every 30s
    return () => clearInterval(interval);
  }, [checkHealth]);

  return (
    <div className="app">
      <header className="app-header">
        <h1>LocalMind</h1>
        <p className="tagline">API-key-free local AI platform optimized for low-RAM laptops</p>
        <div className="health-status">
          <span className={`status-indicator ${health.status}`}>
            {health.status === 'healthy' ? '●' : '○'}
          </span>
          <span>Status: {health.status}</span>
          {health.memory_usage_mb && (
            <span className="memory-usage">
              Memory: {health.memory_usage_mb.toFixed(1)}MB
            </span>
          )}
        </div>
      </header>
      <main className="app-main">
        <Chat 
          apiUrl={API_BASE_URL}
          models={health.models}
          selectedModel={selectedModel}
          onModelChange={setSelectedModel}
        />
      </main>
    </div>
  );
}

export default App;



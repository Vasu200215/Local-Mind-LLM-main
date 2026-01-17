import React, { useState, useRef, useEffect } from 'react';

function Chat({ apiUrl, models, selectedModel, onModelChange }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const messagesEndRef = useRef(null);
  const [activeTab, setActiveTab] = useState('chat');
  const [fileUploading, setFileUploading] = useState(false);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingContent]);

  const sendMessage = async (stream = false) => {
    if (!input.trim() || loading) return;

    const userMessage = { role: 'user', content: input };
    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    setInput('');
    setLoading(true);
    setStreaming(stream);
    setStreamingContent('');

    try {
      if (stream) {
        // Streaming response
        const response = await fetch(`${apiUrl}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            messages: newMessages,
            model: selectedModel,
            stream: true
          })
        });

        if (!response.ok) throw new Error('Request failed');

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        let accumulatedContent = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                if (data.error) {
                  throw new Error(data.error);
                }
                if (data.content) {
                  accumulatedContent += data.content;
                  setStreamingContent(accumulatedContent);
                }
                if (data.done) {
                  setMessages(prev => [...prev, {
                    role: 'assistant',
                    content: accumulatedContent
                  }]);
                  setStreamingContent('');
                  setStreaming(false);
                  break;
                }
              } catch (e) {
                console.error('Parse error:', e);
              }
            }
          }
        }
      } else {
        // Non-streaming response
        const response = await fetch(`${apiUrl}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            messages: newMessages,
            model: selectedModel,
            stream: false
          })
        });

        if (!response.ok) throw new Error('Request failed');

        const data = await response.json();
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: data.message.content
        }]);
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `Error: ${error.message}`
      }]);
    } finally {
      setLoading(false);
      setStreaming(false);
      setStreamingContent('');
    }
  };

    const handleRAG = async () => {
      if (!input.trim() || loading) return;

      const query = input;
      setInput('');
      setLoading(true);
      setStreaming(false);
      setStreamingContent('');

      try {
        const response = await fetch(`${apiUrl}/rag`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            query: query,
            model: selectedModel,
            stream: false,
            top_k: 3
          })
        });

        if (!response.ok) throw new Error('RAG request failed');

        const data = await response.json();
        setMessages(prev => [...prev, 
          { role: 'user', content: `[RAG Query] ${query}` },
          { 
            role: 'assistant', 
            content: data.answer,
            sources: data.sources
          }
        ]);
      } catch (error) {
        console.error('RAG error:', error);
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: `Error: ${error.message}`
        }]);
      } finally {
        setLoading(false);
      }
    };

    const handleFileUpload = async (event) => {
      const file = event.target.files[0];
      if (!file) return;

      setFileUploading(true);
      const formData = new FormData();
      formData.append('file', file);

      try {
        const response = await fetch(`${apiUrl}/ingest`, {
          method: 'POST',
          body: formData
        });

        if (!response.ok) throw new Error('Upload failed');

        const data = await response.json();
        alert(`File ingested successfully! ${data.chunks} chunks created.`);
      } catch (error) {
        console.error('Upload error:', error);
        alert(`Upload failed: ${error.message}`);
      } finally {
        setFileUploading(false);
        event.target.value = ''; // Reset input
      }
    };

    return (
      <div className="chat-container">
        <div className="chat-tabs">
          <button 
            className={activeTab === 'chat' ? 'active' : ''}
            onClick={() => setActiveTab('chat')}
          >
            Chat
          </button>
          <button 
            className={activeTab === 'rag' ? 'active' : ''}
            onClick={() => setActiveTab('rag')}
          >
            RAG
          </button>
        </div>

        <div className="chat-controls">
          <select 
            value={selectedModel} 
            onChange={(e) => onModelChange(e.target.value)}
            className="model-select"
          >
            {models.length > 0 ? (
              models.map(model => (
                <option key={model} value={model}>{model}</option>
              ))
            ) : (
              <option value="phi3:mini">phi3:mini (default)</option>
            )}
          </select>
          <label className="file-upload-label">
            <input
              type="file"
              accept=".pdf,.txt"
              onChange={handleFileUpload}
              disabled={fileUploading}
              style={{ display: 'none' }}
            />
            {fileUploading ? 'Uploading...' : 'Upload PDF/TXT'}
          </label>
        </div>

        <div className="messages-container">
          {messages.length === 0 && (
            <div className="welcome-message">
              <h2>Welcome to LocalMind</h2>
              <p>Start a conversation or upload a document for RAG queries.</p>
            </div>
          )}
          {messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <div className="message-content">
                {msg.content}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="sources">
                    <strong>Sources:</strong>
                    {msg.sources.map((source, i) => (
                      <div key={i} className="source-item">
                        <span className="source-filename">{source.filename}</span>
                        <span className="source-score">Score: {source.score.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {streaming && streamingContent && (
            <div className="message assistant streaming">
              <div className="message-content">
                {streamingContent}
                <span className="cursor">▋</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <div className="input-container">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (activeTab === 'chat') {
                  sendMessage(true); // Default to streaming
                } else {
                  handleRAG();
                }
              }
            }}
            placeholder={activeTab === 'chat' ? "Type a message..." : "Ask a question about your documents..."}
            disabled={loading}
            className="chat-input"
          />
          <button
            onClick={() => activeTab === 'chat' ? sendMessage(true) : handleRAG()}
            disabled={loading || !input.trim()}
            className="send-button"
          >
            {loading ? '...' : 'Send'}
          </button>
        </div>
      </div>
    );
  }

  export default Chat;


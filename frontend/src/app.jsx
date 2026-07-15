import React, { useState, useEffect, useRef } from 'react';
import { 
  Database, 
  Send, 
  Bot, 
  User, 
  Sparkles, 
  BarChart3, 
  HelpCircle, 
  ChevronDown, 
  ChevronUp, 
  Terminal, 
  CheckCircle2, 
  AlertTriangle,
  ArrowRight,
  RefreshCw
} from 'lucide-react';
import { Bar, Line, Pie } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  Title,
  Tooltip,
  Legend,
  ArcElement
} from 'chart.js';
import mermaid from 'mermaid';

// Initialize Chart.js
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  Title,
  Tooltip,
  Legend,
  ArcElement
);

// Initialize Mermaid.js
mermaid.initialize({
  startOnLoad: false,
  theme: 'dark',
  securityLevel: 'loose',
  flowchart: {
    useMaxWidth: true,
    htmlLabels: true
  }
});

// Mermaid component for dynamic flowchart rendering
const MermaidChart = ({ chartCode }) => {
  const ref = useRef(null);
  const chartId = useRef(`mermaid-${Math.random().toString(36).substr(2, 9)}`);

  useEffect(() => {
    if (ref.current && chartCode) {
      ref.current.innerHTML = ""; // Clear previous chart
      try {
        mermaid.render(chartId.current, chartCode).then(({ svg }) => {
          if (ref.current) {
            ref.current.innerHTML = svg;
          }
        });
      } catch (err) {
        console.error("Mermaid Render Error:", err);
        if (ref.current) {
          ref.current.innerHTML = `<div style="color: #ef4444; font-size: 0.8rem;">Failed to render funnel flowchart.</div>`;
        }
      }
    }
  }, [chartCode]);

  return <div className="mermaid-svg" ref={ref} />;
};

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [backendStatus, setBackendStatus] = useState({
    connected: false,
    database_connected: false,
    mode: 'Checking backend...',
    gemini_api_key_configured: false,
    openai_api_key_configured: false
  });
  
  // Track open/close state of agent thought details for each bubble
  const [expandedDetails, setExpandedDetails] = useState({});

  const chatEndRef = useRef(null);
  const backendUrl = "http://localhost:8000";

  // Check health and status of backend API
  const checkBackendHealth = async () => {
    try {
      const response = await fetch(`${backendUrl}/api/health`);
      if (response.ok) {
        const data = await response.json();
        setBackendStatus({
          connected: true,
          database_connected: data.database_connected,
          mode: data.mode,
          gemini_api_key_configured: data.gemini_api_key_configured,
          openai_api_key_configured: data.openai_api_key_configured
        });
      } else {
        setBackendStatus(prev => ({ ...prev, connected: false, mode: 'Offline' }));
      }
    } catch (error) {
      setBackendStatus(prev => ({ ...prev, connected: false, mode: 'Offline' }));
    }
  };

  useEffect(() => {
    checkBackendHealth();
    // Auto-scroll chat history
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  const toggleDetails = (index) => {
    setExpandedDetails(prev => ({
      ...prev,
      [index]: !prev[index]
    }));
  };

  const handleSend = async (textToSend) => {
    const queryText = textToSend || input;
    if (!queryText.trim()) return;

    // Add user message to history
    const newMessages = [...messages, { role: 'user', content: queryText }];
    setMessages(newMessages);
    setInput('');
    setIsThinking(true);

    try {
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: queryText })
      });

      if (response.ok) {
        const agentResponse = await response.json();
        setMessages(prev => [
          ...prev,
          {
            role: 'assistant',
            content: agentResponse.explanation,
            thought: agentResponse.thought,
            sql: agentResponse.sql,
            visualization: agentResponse.visualization
          }
        ]);
      } else {
        const errData = await response.json();
        setMessages(prev => [
          ...prev,
          {
            role: 'assistant',
            content: `Error: ${errData.detail || 'Failed to fetch response from agent.'}`,
            visualization: { type: 'none' }
          }
        ]);
      }
    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: "Failed to connect to the backend server. Make sure FastAPI server is running on port 8000.",
          visualization: { type: 'none' }
        }
      ]);
    } finally {
      setIsThinking(false);
    }
  };

  // Build configuration structures for ChartJS
  const renderChart = (viz) => {
    if (!viz || !viz.data || viz.data.length === 0) return null;
    const { type, data, indexKey, keys } = viz;

    // Chart customization options
    const options = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { color: '#f3f4f6', font: { family: 'Inter', size: 11 } }
        },
        tooltip: {
          padding: 10,
          backgroundColor: 'rgba(17, 24, 39, 0.95)',
          titleColor: '#fff',
          bodyColor: '#e5e7eb',
          borderColor: 'rgba(255,255,255,0.08)',
          borderWidth: 1
        }
      },
      scales: type !== 'pie' ? {
        x: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af', font: { family: 'Inter', size: 10 } }
        },
        y: {
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#9ca3af', font: { family: 'Inter', size: 10 } }
        }
      } : {}
    };

    if (type === 'line') {
      const lineData = {
        labels: data.map(item => item[indexKey]),
        datasets: keys.map((key, i) => ({
          label: key.replace(/_/g, ' ').toUpperCase(),
          data: data.map(item => item[key]),
          borderColor: i === 0 ? '#6366f1' : '#06b6d4',
          backgroundColor: i === 0 ? 'rgba(99, 102, 241, 0.2)' : 'rgba(6, 182, 212, 0.2)',
          borderWidth: 2.5,
          tension: 0.35,
          fill: true
        }))
      };
      return <Line data={lineData} options={options} height={260} />;
    }

    if (type === 'bar') {
      const barData = {
        labels: data.map(item => item[indexKey]),
        datasets: keys.map((key, i) => ({
          label: key.replace(/_/g, ' ').toUpperCase(),
          data: data.map(item => item[key]),
          backgroundColor: i === 0 ? 'rgba(99, 102, 241, 0.75)' : 'rgba(6, 182, 212, 0.75)',
          borderColor: i === 0 ? '#6366f1' : '#06b6d4',
          borderWidth: 1,
          borderRadius: 4
        }))
      };
      return <Bar data={barData} options={options} height={260} />;
    }

    if (type === 'pie') {
      const pieData = {
        labels: data.map(item => item[indexKey]),
        datasets: [{
          data: data.map(item => item[keys[0]]),
          backgroundColor: [
            'rgba(99, 102, 241, 0.7)',
            'rgba(6, 182, 212, 0.7)',
            'rgba(245, 158, 11, 0.7)',
            'rgba(16, 185, 129, 0.7)',
            'rgba(239, 68, 68, 0.7)',
          ],
          borderColor: [
            '#6366f1',
            '#06b6d4',
            '#f59e0b',
            '#10b981',
            '#ef4444',
          ],
          borderWidth: 1
        }]
      };
      return <Pie data={pieData} options={options} height={260} />;
    }

    return null;
  };

  const renderTable = (data) => {
    if (!data || data.length === 0) return null;
    const headers = Object.keys(data[0]);

    return (
      <div className="table-container">
        <table className="viz-table">
          <thead>
            <tr>
              {headers.map(h => <th key={h}>{h.replace(/_/g, ' ').toUpperCase()}</th>)}
            </tr>
          </thead>
          <tbody>
            {data.map((row, index) => (
              <tr key={index}>
                {headers.map(h => <td key={h}>{String(row[h])}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  const presetQueries = [
    { text: "Show me quarterly revenue growth", label: "📊 Revenue Growth" },
    { text: "Map out our user onboarding funnel as a flowchart", label: "⛓️ Onboarding Funnel" },
    { text: "What is the distribution of our user plans?", label: "🍕 User Plan Split" },
    { text: "List the active users in our system", label: "👤 Active Users List" }
  ];

  return (
    <div className="app-container">
      {/* Sidebar Panel */}
      <aside className="sidebar">
        <div>
          <div className="logo-container">
            <div className="logo-icon">
              <Sparkles size={20} />
            </div>
            <div className="logo-text">
              <h1>InsightFlow</h1>
              <div className="logo-tagline">LLM Data Intelligence Agent</div>
            </div>
          </div>

          <div className="sidebar-section">
            <div className="sidebar-section-title">Database Insights</div>
            <div className="preset-queries">
              {presetQueries.map((pq, idx) => (
                <button 
                  key={idx} 
                  className="preset-btn"
                  id={`preset-btn-${idx}`}
                  onClick={() => handleSend(pq.text)}
                  disabled={isThinking}
                >
                  <ArrowRight size={14} />
                  {pq.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Database Connection Card */}
        <div className="connection-card">
          <div className="connection-status">
            <div className={`status-indicator ${backendStatus.connected ? 'online' : 'offline'}`}></div>
            <span>Backend API: {backendStatus.connected ? 'Connected' : 'Offline'}</span>
            <button 
              onClick={checkBackendHealth} 
              style={{ background: 'none', border: 'none', color: '#9ca3af', cursor: 'pointer', marginLeft: 'auto', display: 'flex', alignItems: 'center' }}
              title="Refresh connection"
            >
              <RefreshCw size={12} />
            </button>
          </div>
          
          <div className="connection-details">
            <div><strong>Engine:</strong> {backendStatus.mode}</div>
            <div><strong>Database:</strong> {backendStatus.database_connected ? 'SQLite Connected' : 'Disconnected'}</div>
            {backendStatus.connected && !backendStatus.gemini_api_key_configured && !backendStatus.openai_api_key_configured && (
              <div style={{ color: '#f59e0b', marginTop: '6px', fontSize: '0.7rem' }}>
                ⚠️ Running in Mock Agent Mode. Set API keys in .env for custom prompt reasoning.
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Main Panel */}
      <main className="main-content">
        <header className="top-bar">
          <div className="top-bar-title" id="main-header-title">Data Agent Workspace</div>
          <div className="api-mode-badge" id="api-badge">
            {backendStatus.connected ? backendStatus.mode : "API Offline"}
          </div>
        </header>

        {/* Conversation Streams */}
        <div className="chat-history">
          {messages.length === 0 ? (
            <div className="chat-history-empty">
              <div className="empty-icon">
                <Bot size={32} />
              </div>
              <h2 className="empty-title">Ask your Database anything</h2>
              <p className="empty-subtitle">
                Submit natural language queries to fetch data, generate customized charts, or map funnels and flowcharts.
              </p>
            </div>
          ) : (
            messages.map((msg, index) => (
              <div key={index} className={`message-row ${msg.role}`} id={`msg-row-${index}`}>
                <div className={`avatar ${msg.role}`}>
                  {msg.role === 'user' ? <User size={18} /> : <Bot size={18} />}
                </div>
                
                <div className="message-content">
                  <div className="message-bubble">
                    {/* Render plain text response (supports minor custom markdown) */}
                    <div>
                      {msg.content.split('\n\n').map((para, pIdx) => {
                        // Handle bullet lists
                        if (para.startsWith('* ') || para.startsWith('- ')) {
                          return (
                            <ul key={pIdx}>
                              {para.split('\n').map((li, lIdx) => (
                                <li key={lIdx}>{li.replace(/^[\*\-\s]+/, '')}</li>
                              ))}
                            </ul>
                          );
                        }
                        
                        // Handle formatting for bold markers
                        const formattedText = para.split('**').map((chunk, cIdx) => 
                          cIdx % 2 === 1 ? <strong key={cIdx}>{chunk}</strong> : chunk
                        );
                        
                        return <p key={pIdx}>{formattedText}</p>;
                      })}
                    </div>

                    {/* Collapsible reasoning details for assistant */}
                    {msg.role === 'assistant' && (msg.thought || msg.sql) && (
                      <div className="agent-metadata">
                        <div 
                          className="collapsible-header"
                          onClick={() => toggleDetails(index)}
                        >
                          {expandedDetails[index] ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                          <span>{expandedDetails[index] ? 'Hide' : 'Show'} Query Execution steps</span>
                        </div>

                        {expandedDetails[index] && (
                          <div className="collapsible-content">
                            {msg.thought && (
                              <div className="thought-panel">
                                <strong>Agent Logic:</strong> {msg.thought}
                              </div>
                            )}
                            {msg.sql && (
                              <div className="sql-panel">
                                <span className="sql-label">SQLite Query</span>
                                <code>{msg.sql}</code>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Render Visualizations if available */}
                  {msg.role === 'assistant' && msg.visualization && msg.visualization.type !== 'none' && (
                    <div className="viz-panel">
                      <div className="viz-title">
                        <BarChart3 size={16} style={{ color: '#6366f1' }} />
                        <span>Interactive Insights Viz ({msg.visualization.type.replace('_', ' ')})</span>
                      </div>
                      
                      <div className="viz-container">
                        {/* Flowchart rendering */}
                        {msg.visualization.type === 'funnel_flowchart' && (
                          <MermaidChart chartCode={msg.visualization.mermaid_code} />
                        )}
                        
                        {/* Table rendering */}
                        {msg.visualization.type === 'table' && (
                          renderTable(msg.visualization.data)
                        )}
                        
                        {/* Line / Bar / Pie charts */}
                        {['line', 'bar', 'pie'].includes(msg.visualization.type) && (
                          renderChart(msg.visualization)
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))
          )}

          {/* Assistant Thinking Bubbles */}
          {isThinking && (
            <div className="message-row assistant">
              <div className="avatar assistant">
                <Bot size={18} />
              </div>
              <div className="message-content">
                <div className="message-bubble">
                  <div className="thinking-bubble">
                    <span className="dot"></span>
                    <span className="dot"></span>
                    <span className="dot"></span>
                  </div>
                </div>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Footer Input panel */}
        <footer className="input-panel">
          <form 
            onSubmit={(e) => { e.preventDefault(); handleSend(); }} 
            className="input-container"
          >
            <input 
              type="text" 
              className="input-field"
              id="chat-input-field"
              placeholder={backendStatus.connected ? "Query database (e.g. 'Show me our revenue growth' or 'Map onboarding funnel')..." : "Connecting to server..."}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={isThinking || !backendStatus.connected}
            />
            <button 
              type="submit" 
              className="send-btn" 
              id="chat-send-btn"
              disabled={isThinking || !input.trim() || !backendStatus.connected}
            >
              <Send size={18} />
            </button>
          </form>
        </footer>
      </main>
    </div>
  );
}

export default App;
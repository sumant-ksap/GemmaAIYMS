import { useState, KeyboardEvent } from 'react';
import './App.css';

type FitnessItem = {
  camera_angle: string;
  image_path: string;
  ai_analysis: string;
};

type YardData = {
  Location?: string;
  Cargo_Type?: string;
  Priority?: string;
  Company?: string;
};

type YardItem = {
  image_path: string;
  is_match: string;
  ai_raw_output: string;
  database_info?: YardData;
  final_answer?: string;
};

type FitnessResponse = {
  trailer_id?: string;
  overall_fitness_audit?: FitnessItem[];
  status?: string;
  message?: string;
};

type YardResponse = {
  requested_id?: string;
  total_images_scanned?: number;
  report?: YardItem[];
  status?: string;
  message?: string;
};

type ChatMessage = {
  role: 'user' | 'bot';
  text: string;
};

type ChatResponse = {
  chat_response?: string;
  context?: Record<string, any>;
  status?: string;
  message?: string;
};

const FITNESS_URL = 'http://localhost:8001/v1/truck/full-fitness-report';
const YARD_URL = 'http://localhost:8000/v1/yard/full-scan-report';
const CHAT_URL = 'http://localhost:8000/v1/chat';

function App() {
  const [trailerId, setTrailerId] = useState('');
  const [message, setMessage] = useState('What is the status and location of this truck?');
  const [fitnessResult, setFitnessResult] = useState<FitnessResponse | null>(null);
  const [yardResult, setYardResult] = useState<YardResponse | null>(null);
  const [loadingFitness, setLoadingFitness] = useState(false);
  const [loadingYard, setLoadingYard] = useState(false);
  const [error, setError] = useState('');
  const [chatOpen, setChatOpen] = useState(false);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatQuery, setChatQuery] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState('');

  const handleFitnessAudit = async () => {
    if (!trailerId.trim()) {
      setError('Please enter a Trailer ID.');
      return;
    }

    setError('');
    setLoadingFitness(true);
    setFitnessResult(null);

    try {
      const response = await fetch(FITNESS_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trailer_id: trailerId.trim() })
      });
      const data = (await response.json()) as FitnessResponse;

      if (!response.ok) {
        setError(data.message || 'Fitness audit request failed.');
      } else {
        setFitnessResult(data);
      }
    } catch (err) {
      setError('Unable to connect to fitness API.');
    } finally {
      setLoadingFitness(false);
    }
  };

  const handleYardScan = async () => {
    if (!trailerId.trim()) {
      setError('Please enter a Trailer ID.');
      return;
    }

    setError('');
    setLoadingYard(true);
    setYardResult(null);

    try {
      const response = await fetch(YARD_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trailer_id: trailerId.trim(), message })
      });
      const data = (await response.json()) as YardResponse;

      if (!response.ok) {
        setError(data.message || 'Yard scan request failed.');
      } else {
        setYardResult(data);
      }
    } catch (err) {
      setError('Unable to connect to yard scan API.');
    } finally {
      setLoadingYard(false);
    }
  };

  const handleSendChat = async () => {
    if (!chatQuery.trim()) {
      setChatError('Please enter a chat message.');
      return;
    }

    setChatError('');
    const userText = chatQuery.trim();
    setChatMessages((prev) => [...prev, { role: 'user', text: userText }]);
    setChatQuery('');
    setChatLoading(true);

    try {
      const response = await fetch(CHAT_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ trailer_id: trailerId.trim(), message: userText })
      });
      const data = (await response.json()) as ChatResponse;

      if (!response.ok) {
        const errorMessage = data.message || 'Chat request failed.';
        setChatError(errorMessage);
        setChatMessages((prev) => [...prev, { role: 'bot', text: errorMessage }]);
      } else {
        setChatMessages((prev) => [
          ...prev,
          { role: 'bot', text: data.chat_response || 'No answer returned from the AI.' }
        ]);
      }
    } catch (err) {
      setChatError('Unable to connect to chat API.');
      setChatMessages((prev) => [...prev, { role: 'bot', text: 'Unable to connect to chat API.' }]);
    } finally {
      setChatLoading(false);
    }
  };

  const handleChatKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSendChat();
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Gemma AI Logistics</p>
          <h1>Smart Yard & Truck Fitness Portal</h1>
          <p className="subtitle">
            Professional React UI for inspection, yard scanning, AI-powered trailer intelligence, and real-time chat.
          </p>
        </div>
      </header>

      <main className="layout-grid">
        <section className="panel panel-form">
          <h2>Request Setup</h2>
          <label>
            Trailer ID
            <input
              value={trailerId}
              onChange={(event) => setTrailerId(event.target.value)}
              placeholder="e.g. 23BH3043L"
            />
          </label>

          <label>
            Question for Yard Scan
            <textarea
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              rows={4}
            />
          </label>

          <div className="button-row">
            <button className="primary" onClick={handleFitnessAudit} disabled={loadingFitness || loadingYard}>
              {loadingFitness ? 'Running Fitness Audit…' : 'Run Fitness Audit'}
            </button>
            <button className="secondary" onClick={handleYardScan} disabled={loadingYard || loadingFitness}>
              {loadingYard ? 'Scanning Yard…' : 'Run Yard Scan'}
            </button>
          </div>

          {error && <div className="toast error">{error}</div>}
          <div className="note">
            Note: the app expects the backend services to be running at <code>localhost:8001</code> and <code>localhost:8000</code>.
          </div>
        </section>

        <section className="panel panel-result">
          <h2>Fitness Audit Result</h2>
          {loadingFitness && <div className="loader">Waiting for fitness response…</div>}
          {!loadingFitness && fitnessResult && fitnessResult.overall_fitness_audit && (
            <div className="card-grid">
              {fitnessResult.overall_fitness_audit.map((item) => (
                <article key={item.camera_angle} className="report-card">
                  <h3>{item.camera_angle.replace('_', ' ')}</h3>
                  <p className="field-label">Image Path</p>
                  <p className="field-value">{item.image_path || 'Unavailable'}</p>
                  <p className="field-label">AI Analysis</p>
                  <pre>{item.ai_analysis || 'No response'}</pre>
                </article>
              ))}
            </div>
          )}

          {!loadingFitness && fitnessResult && fitnessResult.message && (
            <div className="toast info">{fitnessResult.message}</div>
          )}
        </section>

        <section className="panel panel-result">
          <h2>Yard Scan Result</h2>
          {loadingYard && <div className="loader">Waiting for yard scan response…</div>}
          {!loadingYard && yardResult && yardResult.report && (
            <div className="card-grid">
              {yardResult.report.map((item, index) => (
                <article key={`${item.image_path}-${index}`} className="report-card">
                  <h3>{item.is_match === 'Yes' ? 'Match Found' : 'No Match'}</h3>
                  <p className="field-label">Image Path</p>
                  <p className="field-value">{item.image_path}</p>
                  <p className="field-label">AI Raw Output</p>
                  <pre>{item.ai_raw_output || 'No response'}</pre>
                  {item.final_answer && (
                    <>
                      <p className="field-label">Final Answer</p>
                      <p>{item.final_answer}</p>
                    </>
                  )}
                  {item.database_info && (
                    <div className="db-card">
                      <p><strong>Location:</strong> {item.database_info.Location || 'N/A'}</p>
                      <p><strong>Cargo:</strong> {item.database_info.Cargo_Type || 'N/A'}</p>
                      <p><strong>Priority:</strong> {item.database_info.Priority || 'N/A'}</p>
                      <p><strong>Company:</strong> {item.database_info.Company || 'N/A'}</p>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}

          {!loadingYard && yardResult && yardResult.message && (
            <div className="toast info">{yardResult.message}</div>
          )}
        </section>
      </main>

      <div className={`chat-widget ${chatOpen ? 'open' : ''}`}>
        <button className="chat-toggle" onClick={() => setChatOpen((open) => !open)}>
          {chatOpen ? 'Close Chat' : 'Chat with Gemma'}
        </button>

        {chatOpen && (
          <div className="chat-panel">
            <div className="chat-header">
              <div>
                <strong>Gemma4 Chat Bot</strong>
                <p>Ask about trailers, yard status, and asset context.</p>
              </div>
              <button className="chat-close" onClick={() => setChatOpen(false)} type="button">
                ×
              </button>
            </div>

            <div className="chat-body">
              {chatMessages.length === 0 ? (
                <div className="chat-empty">Start the conversation with a question or ask about the current trailer.</div>
              ) : (
                chatMessages.map((message, index) => (
                  <div key={`${message.role}-${index}`} className={`chat-bubble ${message.role}`}>
                    {message.text}
                  </div>
                ))
              )}
            </div>

            <div className="chat-footer">
              <input
                value={chatQuery}
                onChange={(event) => setChatQuery(event.target.value)}
                onKeyDown={handleChatKeyDown}
                placeholder="Type your question here..."
              />
              <button className="primary" onClick={handleSendChat} disabled={chatLoading} type="button">
                {chatLoading ? 'Sending…' : 'Send'}
              </button>
            </div>

            {chatError && <div className="toast error">{chatError}</div>}
          </div>
        )}
      </div>
    </div>
  );
}

export default App;

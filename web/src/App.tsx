import { useCallback, useEffect, useRef, useState } from "react";
import "./App.css";

interface Account {
  id: "clerk" | "manager";
  name: string;
  role: string;
  permissions: string[];
}

interface TransferDraft {
  transfer_id: number;
  product_id: string;
  source: string;
  destination: string;
  quantity: number;
  status: string;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  route?: string;
  timestamp: string;
  drafts?: TransferDraft[];
}

interface SuggestionGroup {
  category: string;
  icon: string;
  queries: string[];
}

const SUGGESTIONS: SuggestionGroup[] = [
  {
    category: "Stock Queries",
    icon: "📦",
    queries: ["How many laptops are available?", "What is the stock of P-200?"]
  },
  {
    category: "Customer Orders",
    icon: "📋",
    queries: ["Can we fulfill order O-1002?", "What are the details of order O-1001?"]
  },
  {
    category: "Inventory Transfers",
    icon: "🔄",
    queries: ["Move 5 laptops from Tunis to Sfax", "Draft a transfer of 2 units of P-200 from Tunis to Sfax"]
  },
  {
    category: "HR",
    icon: "👥",
    queries: ["How much annual leave do employees receive?", "What is the new employee onboarding process?"]
  },
  {
    category: "Finance",
    icon: "💳",
    queries: ["When are supplier invoices due?", "What approvals are needed for a large purchase?"]
  },
  {
    category: "Policies & SOPs",
    icon: "📖",
    queries: ["How many days do customers have to return a product?", "Who can execute a stock transfer?"]
  }
];

async function responseJson<T>(response: Response): Promise<T> {
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || `Backend returned ${response.status}`);
  }
  return data as T;
}

export default function App() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [account, setAccount] = useState<Account | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [accountError, setAccountError] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [commitLoading, setCommitLoading] = useState<number | null>(null);
  const [pendingTransfers, setPendingTransfers] = useState<TransferDraft[]>([]);
  const [pendingError, setPendingError] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/api/accounts")
      .then(responseJson<{ accounts: Account[] }>)
      .then((data) => setAccounts(data.accounts))
      .catch((error: unknown) => {
        setAccountError(error instanceof Error ? error.message : "Could not load demo accounts.");
      });
  }, []);

  const loadPendingTransfers = useCallback(async (token: string) => {
    setPendingError("");
    try {
      const response = await fetch("/api/transfers/pending", {
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await responseJson<{ transfers: TransferDraft[] }>(response);
      setPendingTransfers(data.transfers);
    } catch (error) {
      setPendingError(error instanceof Error ? error.message : "Could not load pending transfers.");
    }
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    if (sessionId) void loadPendingTransfers(sessionId);
  }, [sessionId, loadPendingTransfers]);

  const signIn = async (accountId: Account["id"]) => {
    setLoading(true);
    setAccountError("");
    try {
      const response = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ account_id: accountId })
      });
      const data = await responseJson<{ session_id: string; account: Account }>(response);
      setSessionId(data.session_id);
      setAccount(data.account);
      setMessages([]);
      setPendingTransfers([]);
      setInput("");
    } catch (error) {
      setAccountError(error instanceof Error ? error.message : "Could not sign in.");
    } finally {
      setLoading(false);
    }
  };

  const signOut = async () => {
    if (sessionId) {
      try {
        await fetch("/api/logout", {
          method: "POST",
          headers: { Authorization: `Bearer ${sessionId}` }
        });
      } catch {
        setAccountError("Could not notify the server that this demo session ended.");
      } finally {
        setSessionId(null);
        setAccount(null);
        setMessages([]);
        setPendingTransfers([]);
      }
    }
  };

  const sendMessage = async (textToSend?: string) => {
    const text = (textToSend || input).trim();
    if (!text || loading || !sessionId) return;

    setMessages((previous) => [...previous, {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    }]);
    if (!textToSend) setInput("");
    setLoading(true);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${sessionId}`
        },
        body: JSON.stringify({ message: text })
      });
      const data = await responseJson<{ answer: string; route: string; drafts: TransferDraft[] }>(response);
      setMessages((previous) => [...previous, {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        route: data.route,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        drafts: data.drafts
      }]);
      if (data.drafts.length > 0) await loadPendingTransfers(sessionId);
    } catch (error) {
      setMessages((previous) => [...previous, {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `Backend error: ${error instanceof Error ? error.message : "Unable to reach the ERP backend."}`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      }]);
    } finally {
      setLoading(false);
    }
  };

  const commitTransfer = async (transferId: number) => {
    if (!sessionId) return;
    setCommitLoading(transferId);
    setPendingError("");
    try {
      const response = await fetch(`/api/transfers/${transferId}/commit`, {
        method: "POST",
        headers: { Authorization: `Bearer ${sessionId}` }
      });
      await responseJson<{ transfer_id: number; status: string }>(response);
      setPendingTransfers((previous) => previous.filter((draft) => draft.transfer_id !== transferId));
      setMessages((previous) => [...previous, {
        id: crypto.randomUUID(),
        role: "assistant",
        content: `Transfer ${transferId} committed successfully.`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      }]);
    } catch (error) {
      setPendingError(error instanceof Error ? error.message : "Could not commit transfer.");
    } finally {
      setCommitLoading(null);
    }
  };

  const resetChat = () => setMessages([]);

  if (!account || !sessionId) {
    return (
      <div className="account-screen">
        <section className="account-panel">
          <div className="app-logo">ERP</div>
          <h1>Choose a demo account</h1>
          <p>Sign in as different roles to see how permissions affect stock transfers.</p>
          {accountError && <p className="error-message" role="alert">{accountError}</p>}
          <div className="account-options">
            {accounts.map((demoAccount) => (
              <button
                className="account-option"
                key={demoAccount.id}
                onClick={() => signIn(demoAccount.id)}
                disabled={loading}
              >
                <strong>{demoAccount.name}</strong>
                <span>{demoAccount.role}</span>
                <small>{demoAccount.permissions.join(" · ")}</small>
              </button>
            ))}
          </div>
          <p className="demo-notice">Local demo accounts only — this sign-in is not production authentication.</p>
        </section>
      </div>
    );
  }

  return (
    <div className="erp-app">
      <header className="erp-header">
        <div className="header-left">
          <div className="app-logo">ERP</div>
          <div className="header-titles">
            <h1>ERP Assistant</h1>
            <p>Stock · Orders · HR · Finance · Policies</p>
          </div>
        </div>
        <div className="header-right">
          <div className="account-badge">
            <strong>{account.name}</strong>
            <span>{account.role}</span>
          </div>
          <button className="reset-button" onClick={resetChat}>New Chat</button>
          <button className="reset-button" onClick={signOut}>Switch account</button>
        </div>
      </header>

      <main className="erp-main">
        <section className="permissions-panel">
          <strong>{account.name} permissions</strong>
          <span>{account.permissions.join(" · ")}</span>
        </section>

        <section className="pending-panel">
          <div className="pending-heading">
            <div>
              <h2>Pending stock transfers</h2>
              <p>Clerks can draft; only managers can execute.</p>
            </div>
            <button
              className="reset-button"
              onClick={() => void loadPendingTransfers(sessionId)}
            >
              Refresh
            </button>
          </div>
          {pendingError && <p className="error-message" role="alert">{pendingError}</p>}
          {pendingTransfers.length === 0 ? (
            <p className="empty-pending">No transfers are waiting for approval.</p>
          ) : (
            <div className="pending-list">
              {pendingTransfers.map((draft) => (
                <div className="pending-transfer" key={draft.transfer_id}>
                  <span>
                    Draft {draft.transfer_id}: {draft.quantity} × {draft.product_id},
                    {" "}{draft.source} → {draft.destination}
                  </span>
                  {account.role === "manager" ? (
                    <button
                      className="confirm-btn"
                      onClick={() => void commitTransfer(draft.transfer_id)}
                      disabled={commitLoading !== null}
                    >
                      {commitLoading === draft.transfer_id ? "Executing..." : "Approve & execute"}
                    </button>
                  ) : (
                    <span className="permission-note">Manager approval required</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>

        {messages.length === 0 ? (
          <div className="welcome-container">
            <div className="welcome-badge">Multi-Agent Protocol Orchestrator</div>
            <h2>Enterprise Copilot Ready</h2>
            <p className="welcome-subtext">
              The router selects a specialist agent for stock, orders, HR, finance, and company policies.
            </p>
            <div className="suggestions-grid">
              {SUGGESTIONS.map((group) => (
                <div key={group.category} className="suggestion-card">
                  <div className="card-header">
                    <span className="card-icon">{group.icon}</span>
                    <span className="card-title">{group.category}</span>
                  </div>
                  <div className="chip-list">
                    {group.queries.map((query) => (
                      <button
                        key={query}
                        className="suggestion-chip"
                        onClick={() => void sendMessage(query)}
                      >
                        {query}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="chat-stream">
            {messages.map((message) => (
              <div key={message.id} className={`message-row ${message.role}`}>
                <div className="avatar-box">{message.role === "user" ? "You" : "AI"}</div>
                <div className="bubble-wrapper">
                  <div className="message-bubble">
                    <div className="bubble-header">
                      <span className="sender-tag">{message.role === "user" ? account.name : "ERP Assistant"}</span>
                      {message.route && <span className="route-badge">{message.route}</span>}
                      <span className="timestamp">{message.timestamp}</span>
                    </div>
                    <div className="bubble-content">{message.content}</div>
                    {message.drafts?.map((draft) => (
                      <div className="draft-card" key={draft.transfer_id}>
                        <strong>Stock transfer draft {draft.transfer_id}</strong>
                        <p>{draft.quantity} × {draft.product_id}: {draft.source} → {draft.destination}</p>
                        <small>Drafted only. Stock changes after manager approval.</small>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ))}
            {loading && <p className="thinking">Assistant is thinking…</p>}
            <div ref={messagesEndRef} />
          </div>
        )}
      </main>

      <footer className="erp-footer">
        <form
          className="composer-form"
          onSubmit={(event) => {
            event.preventDefault();
            void sendMessage();
          }}
        >
          <input
            type="text"
            className="composer-input"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ask about stock, orders, HR, finance, or policies..."
          />
          <button type="submit" className="send-btn" disabled={loading || !input.trim()}>
            Send
          </button>
        </form>
      </footer>
    </div>
  );
}

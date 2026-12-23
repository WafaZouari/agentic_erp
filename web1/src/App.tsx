import { useState, type FormEvent } from "react";
import "./App.css";

type Draft = { transfer_id: number; product_id: string; source: string; destination: string; quantity: number };
type Message = { role: "user" | "assistant"; text: string; drafts?: Draft[] };

const sessionId = crypto.randomUUID();

async function post<T>(url: string, body?: unknown): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail ?? response.statusText);
  return data as T;
}

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const add = (message: Message) => setMessages((all) => [...all, message]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      add({ role: "assistant", text: `Error: ${(error as Error).message}` });
    } finally {
      setBusy(false);
    }
  }

  function send(event: FormEvent) {
    event.preventDefault();
    const text = input.trim();
    if (!text) return;
    setInput("");
    add({ role: "user", text });
    run(async () => {
      const data = await post<{ answer: string; drafts: Draft[] }>("/api/chat", {
        session_id: sessionId,
        message: text,
      });
      add({ role: "assistant", text: data.answer, drafts: data.drafts });
    });
  }

  function confirm(id: number) {
    run(async () => {
      await post(`/api/transfers/${id}/commit`);
      add({ role: "assistant", text: `Transfer ${id} executed.` });
    });
  }

  return (
    <main className="chat">
      <h1>ERP Assistant</h1>
      <div className="messages">
        {messages.map((m, i) => (
          <div key={i} className={`message message-${m.role}`}>
            <p>{m.text}</p>
            {m.drafts?.map((d) => (
              <button key={d.transfer_id} className="confirm" disabled={busy} onClick={() => confirm(d.transfer_id)}>
                Execute: {d.quantity} × {d.product_id}, {d.source} → {d.destination}
              </button>
            ))}
          </div>
        ))}
        {busy && <p className="thinking">Thinking…</p>}
      </div>
      <form className="composer" onSubmit={send}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask about stock, orders, policies" />
        <button disabled={busy}>Send</button>
      </form>
    </main>
  );
}

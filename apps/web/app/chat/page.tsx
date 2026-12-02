"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import AdminShell from "../../components/admin-shell";

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
type Citation = { doc_id: string; title: string; version_tag: string; section: string; snippet: string; score: number };

export default function ChatPage() {
  const [message, setMessage] = useState("");
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [selected, setSelected] = useState<Citation | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [insufficient, setInsufficient] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true); setError(""); setAnswer(""); setCitations([]); setSelected(null);
    const token = window.localStorage.getItem("resolveops_access_token");
    if (!token) { setError("Sign in before using the troubleshooting copilot."); setLoading(false); return; }
    try {
      const response = await fetch(`${apiBase}/chat/turn`, {
        method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ message })
      });
      if (!response.ok) throw new Error("Request failed");
      const result: { answer: string; insufficient_evidence: boolean; citations: Citation[] } = await response.json();
      setAnswer(result.answer); setCitations(result.citations); setInsufficient(result.insufficient_evidence);
    } catch { setError("Could not reach the ResolveOps API. Try again shortly."); }
    finally { setLoading(false); }
  }

  return (
    <AdminShell title="Troubleshooting copilot">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <section className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <p className="text-slate-600">Ask about an IT issue. Replies are limited to active SOP evidence from your organization.</p>
          <form className="mt-6" onSubmit={submit}>
            <textarea className="min-h-32 w-full rounded-lg border border-slate-300 p-3" onChange={(event) => setMessage(event.target.value)} placeholder="Example: How do I reset a locked account?" required value={message} />
            <button className="mt-3 rounded-lg bg-brand px-5 py-3 font-semibold text-white disabled:opacity-60" disabled={loading} type="submit">{loading ? "Drafting..." : "Draft grounded reply"}</button>
          </form>
          {error && <p className="mt-5 rounded-lg bg-red-50 p-4 text-red-800" role="alert">{error}</p>}
          {answer && <div className={`mt-6 rounded-lg p-5 ${insufficient ? "bg-amber-50 text-amber-950" : "bg-lavender text-slate-900"}`}><p className="whitespace-pre-wrap">{answer}</p>{insufficient && <p className="mt-3 text-sm">Try a more specific question about an approved procedure.</p>}</div>}
          {!answer && !error && <p className="mt-8 text-center text-sm text-slate-500">Your grounded draft will appear here.</p>}
        </section>
        <aside className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200" aria-label="SOP citations">
          <h2 className="font-semibold">SOP citations</h2>
          <p className="mt-1 text-sm text-slate-600">Click a badge to inspect the supporting excerpt.</p>
          <div className="mt-4 space-y-3">{citations.map((citation) => <button className="block w-full rounded-lg border border-purple-200 bg-purple-50 p-3 text-left text-sm hover:bg-purple-100" key={`${citation.doc_id}-${citation.section}`} onClick={() => setSelected(citation)} type="button"><span className="font-semibold text-brand">{citation.title}</span><span className="ml-2 rounded-full bg-white px-2 py-0.5 text-xs">{citation.score.toFixed(2)}</span><span className="mt-1 block text-slate-600">{citation.section} · {citation.version_tag}</span></button>)}</div>
          {selected && <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4"><div className="flex items-start justify-between gap-3"><h3 className="font-semibold">{selected.title}</h3><button className="text-sm underline" onClick={() => setSelected(null)} type="button">Close</button></div><p className="mt-2 text-sm text-slate-600">{selected.section} · {selected.version_tag}</p><p className="mt-3 text-sm leading-6">{selected.snippet}</p><Link className="mt-3 inline-block text-sm font-semibold text-brand underline" href="/admin/kb">View knowledge base</Link></div>}
        </aside>
      </div>
    </AdminShell>
  );
}

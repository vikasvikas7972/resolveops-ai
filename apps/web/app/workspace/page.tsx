"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import AdminShell from "../../components/admin-shell";

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function WorkspacePage() {
  const [count, setCount] = useState<number | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const token = window.localStorage.getItem("resolveops_access_token");
    if (!token) return;
    fetch(`${apiBase}/admin/knowledge`, { headers: { Authorization: `Bearer ${token}` } })
      .then(async (response) => {
        if (!response.ok) throw new Error("Unable to load workspace");
        setCount((await response.json()).length);
      })
      .catch(() => setError("Could not load your approved SOP workspace."));
  }, []);

  return (
    <AdminShell title="Support workspace">
      <section className="grid gap-5 md:grid-cols-2">
        <div className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <p className="text-sm font-semibold uppercase tracking-wide text-brand">Approved knowledge</p>
          <p className="mt-3 text-4xl font-bold">{count ?? "—"}</p>
          <p className="mt-2 text-slate-600">Active SOPs available to your organization.</p>
          <Link className="mt-5 inline-block rounded-lg bg-brand px-4 py-2 font-semibold text-white" href="/admin/kb">Browse SOPs</Link>
        </div>
        <div className="rounded-xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <p className="text-sm font-semibold uppercase tracking-wide text-brand">Troubleshooting copilot</p>
          <h2 className="mt-3 text-xl font-semibold">Draft a grounded reply</h2>
          <p className="mt-2 text-slate-600">Ask a question and receive an answer backed by clickable SOP citations.</p>
          <Link className="mt-5 inline-block rounded-lg bg-slate-900 px-4 py-2 font-semibold text-white" href="/chat">Open chat</Link>
        </div>
      </section>
      {error && <p className="mt-5 rounded-lg bg-amber-50 p-4 text-amber-900" role="alert">{error}</p>}
    </AdminShell>
  );
}

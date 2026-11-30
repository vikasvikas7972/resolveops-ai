"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import AdminShell from "../../../components/admin-shell";

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

type KnowledgeDocument = {
  id: string;
  title: string;
  version_tag: string;
  status: string;
  created_at: string;
};

type ViewState =
  | { kind: "loading" }
  | { kind: "empty" }
  | { kind: "ready"; documents: KnowledgeDocument[] }
  | { kind: "error"; message: string }
  | { kind: "denied"; message: string };

export default function KnowledgeBasePage() {
  const [view, setView] = useState<ViewState>({ kind: "loading" });

  useEffect(() => {
    const token = window.localStorage.getItem("resolveops_access_token");
    if (!token) {
      setView({ kind: "error", message: "Sign in to view your organization’s knowledge." });
      return;
    }
    fetch(`${apiBase}/admin/knowledge`, {
      headers: { Authorization: `Bearer ${token}` }
    })
      .then(async (response) => {
        if (response.status === 403) {
          setView({ kind: "denied", message: "Your role cannot access this knowledge base." });
          return;
        }
        if (!response.ok) {
          setView({ kind: "error", message: "Could not load knowledge. Try again shortly." });
          return;
        }
        const documents: KnowledgeDocument[] = await response.json();
        setView(documents.length ? { kind: "ready", documents } : { kind: "empty" });
      })
      .catch(() => setView({ kind: "error", message: "Could not reach the ResolveOps API." }));
  }, []);

  return (
    <AdminShell title="Approved knowledge">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        {view.kind === "loading" && <p role="status">Loading approved SOPs...</p>}
        {view.kind === "empty" && (
          <div>
            <h2 className="text-lg font-semibold">No approved SOPs yet</h2>
            <p className="mt-2 text-slate-600">Upload an approved PDF or DOCX to start your knowledge base.</p>
            <Link className="mt-5 inline-block rounded-lg bg-brand px-4 py-2 font-semibold text-white" href="/admin/ingest">
              Upload an SOP
            </Link>
          </div>
        )}
        {view.kind === "error" && (
          <div className="rounded-lg bg-amber-50 p-4 text-amber-900" role="alert">
            {view.message} <Link className="font-semibold underline" href="/login">Sign in</Link>
          </div>
        )}
        {view.kind === "denied" && (
          <p className="rounded-lg bg-red-50 p-4 text-red-800" role="alert">{view.message}</p>
        )}
        {view.kind === "ready" && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-slate-600">
                <tr><th className="py-3 pr-4">Document</th><th className="py-3 pr-4">Version</th><th className="py-3 pr-4">Status</th><th className="py-3">Added</th></tr>
              </thead>
              <tbody>
                {view.documents.map((document) => (
                  <tr className="border-b border-slate-100" key={document.id}>
                    <td className="py-4 pr-4 font-medium">{document.title}</td>
                    <td className="py-4 pr-4">{document.version_tag}</td>
                    <td className="py-4 pr-4"><span className="rounded-full bg-green-100 px-3 py-1 text-green-800">{document.status}</span></td>
                    <td className="py-4">{new Date(document.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </AdminShell>
  );
}

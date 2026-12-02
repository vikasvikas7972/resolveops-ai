"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import AdminShell from "../../../components/admin-shell";

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
type UploadState = "idle" | "loading" | "success" | "error" | "denied";

export default function IngestPage() {
  const [file, setFile] = useState<File | null>(null);
  const [versionTag, setVersionTag] = useState("");
  const [state, setState] = useState<UploadState>("idle");
  const [message, setMessage] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    const token = window.localStorage.getItem("resolveops_access_token");
    if (!token) {
      setState("error");
      setMessage("Sign in before uploading an approved SOP.");
      return;
    }
    if (!file) {
      setState("error");
      setMessage("Choose a PDF, DOCX, or text file.");
      return;
    }
    const body = new FormData();
    body.append("file", file);
    body.append("version_tag", versionTag);
    setState("loading");
    try {
      const response = await fetch(`${apiBase}/admin/knowledge`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body
      });
      if (response.status === 403) {
        setState("denied");
        setMessage("Only ROLE_IT_LEAD can upload approved SOPs.");
        return;
      }
      if (response.status === 409) {
        setState("error");
        setMessage("This file’s contents already exist in your organization.");
        return;
      }
      if (!response.ok) {
        setState("error");
        setMessage("Upload failed. Check the file type, size, and version tag.");
        return;
      }
      setState("success");
      setMessage("SOP uploaded and validated successfully.");
      setFile(null);
      setVersionTag("");
    } catch {
      setState("error");
      setMessage("Could not reach the ResolveOps API.");
    }
  }

  return (
    <AdminShell title="Upload approved SOP">
      <section className="max-w-2xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-sm text-slate-600">PDF, DOCX, or text files only. Maximum size: 25 MB. Identical content is deduplicated per organization.</p>
        <form className="mt-6 space-y-5" onSubmit={submit}>
          <label className="block text-sm font-medium">
            SOP document
            <input
              accept=".pdf,.docx,.txt,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              className="mt-2 block w-full rounded-lg border border-slate-300 p-3"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              required
              type="file"
            />
          </label>
          <label className="block text-sm font-medium">
            Version tag
            <input
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
              onChange={(event) => setVersionTag(event.target.value)}
              placeholder="e.g. 2026.1"
              required
              value={versionTag}
            />
          </label>
          {message && (
            <p
              className={`rounded-lg p-3 text-sm ${state === "success" ? "bg-green-50 text-green-800" : state === "denied" ? "bg-red-50 text-red-800" : "bg-amber-50 text-amber-900"}`}
              role={state === "error" || state === "denied" ? "alert" : "status"}
            >
              {message}
              {state === "success" && <Link className="ml-2 font-semibold underline" href="/admin/kb">View knowledge base</Link>}
            </p>
          )}
          <button
            className="rounded-lg bg-brand px-5 py-3 font-semibold text-white disabled:opacity-60"
            disabled={state === "loading"}
            type="submit"
          >
            {state === "loading" ? "Uploading..." : "Upload SOP"}
          </button>
        </form>
      </section>
    </AdminShell>
  );
}

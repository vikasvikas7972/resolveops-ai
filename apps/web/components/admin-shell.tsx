"use client";

import Link from "next/link";

export default function AdminShell({
  children,
  title
}: Readonly<{
  children: React.ReactNode;
  title: string;
}>) {
  function signOut() {
    window.localStorage.removeItem("resolveops_access_token");
    window.location.href = "/login";
  }

  return (
    <div className="min-h-screen md:flex">
      <aside className="bg-sidebar px-6 py-7 text-white md:min-h-screen md:w-64">
        <Link className="text-lg font-bold" href="/admin/kb">ResolveOps AI</Link>
        <nav className="mt-9 flex gap-5 text-sm md:flex-col">
          <Link className="rounded-lg px-3 py-2 hover:bg-white/10" href="/admin/kb">Knowledge base</Link>
          <Link className="rounded-lg px-3 py-2 hover:bg-white/10" href="/admin/ingest">Upload SOP</Link>
          <Link className="rounded-lg px-3 py-2 hover:bg-white/10" href="/workspace">Workspace</Link>
          <Link className="rounded-lg px-3 py-2 hover:bg-white/10" href="/chat">Troubleshoot</Link>
          <button className="text-left rounded-lg px-3 py-2 hover:bg-white/10" onClick={signOut} type="button">
            Sign out
          </button>
        </nav>
      </aside>
      <main className="min-w-0 flex-1 px-5 py-8 md:px-10">
        <div className="mx-auto max-w-5xl">
          <p className="text-sm font-semibold uppercase tracking-wider text-brand">Knowledge governance</p>
          <h1 className="mt-2 text-3xl font-bold">{title}</h1>
          <div className="mt-8">{children}</div>
        </div>
      </main>
    </div>
  );
}

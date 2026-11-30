import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ResolveOps AI",
  description: "Knowledge and governance co-pilot for L1 IT support"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

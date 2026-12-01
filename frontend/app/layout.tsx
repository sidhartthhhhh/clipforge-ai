import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
export const metadata: Metadata = {
  title: "ClipForge AI",
  description: "Local content automation foundation",
};
export default function Layout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <a href="#main" className="skip">
          Skip to content
        </a>
        <header>
          <Link href="/" className="brand">
            ◈ ClipForge <span>AI</span>
          </Link>
          <span className="badge">PHASE 0 · LOCAL FOUNDATION</span>
        </header>
        <div className="shell">
          <aside>
            <p className="label">WORKSPACE</p>
            <nav aria-label="Main navigation">
              <Link href="/">Overview</Link>
              <Link href="/system">System status</Link>
            </nav>
            <p className="label">COMING LATER</p>
            <ul className="future">
              <li>Source library</li>
              <li>Highlight studio</li>
              <li>Publishing</li>
              <li>Analytics</li>
            </ul>
            <p className="aside-note">
              Your footage. Your infrastructure.
              <br />
              Automation under your control.
            </p>
          </aside>
          <main id="main">{children}</main>
        </div>
      </body>
    </html>
  );
}

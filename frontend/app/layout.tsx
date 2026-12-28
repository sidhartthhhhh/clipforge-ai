import type { Metadata } from "next";
import Link from "next/link";
import Account from "./account";
import "./globals.css";
export const metadata: Metadata = {
  title: "ClipForge AI",
  description: "Turn authorized gameplay footage into vertical clips",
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
          <Account />
        </header>
        <div className="shell">
          <aside>
            <p className="label">WORKSPACE</p>
            <nav aria-label="Main navigation">
              <Link href="/">Overview</Link>
              <Link href="/library">Source library</Link>
              <Link href="/studio">Clip studio</Link>
              <Link href="/system">System status</Link>
            </nav>
            <p className="label">COMING LATER</p>
            <ul className="future">
              <li>Automatic highlights</li>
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

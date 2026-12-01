import Link from "next/link";
import Status from "./status";
export default function Home() {
  return (
    <>
      <p className="label">ENGINEERING FOUNDATION</p>
      <h1>Ready for the next frame.</h1>
      <p className="intro">
        A local-first workspace for authorized gaming content. Start with a
        healthy system, then build the pipeline.
      </p>
      <Status />
      <section className="panel">
        <span className="badge">PIPELINE · NOT IMPLEMENTED</span>
        <h2>A clean starting point</h2>
        <p>
          No sources, clips or publishing jobs yet. Content discovery and
          automated uploads are planned for later phases.
        </p>
        <Link className="button" href="/system">
          Inspect system →
        </Link>
      </section>
      <p className="footnote">
        Publishing is unavailable. No platform accounts are connected.
      </p>
    </>
  );
}

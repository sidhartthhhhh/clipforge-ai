import Link from "next/link";
import Status from "./status";
export default function Home() {
  return (
    <>
      <p className="label">OVERVIEW</p>
      <h1>Ready for the next frame.</h1>
      <p className="intro">
        Turn gameplay footage you have permission to use into vertical clips.
      </p>
      <section className="panel">
        <h2>How it works</h2>
        <ol>
          <li>Record the creator and their permission.</li>
          <li>Upload the video.</li>
          <li>Choose a moment and download the finished clip.</li>
        </ol>
        <Link className="button" href="/library">
          Open the source library →
        </Link>
      </section>
      <p className="footnote">
        Clips are not published automatically. No platform accounts are
        connected.
      </p>
      <Status />
    </>
  );
}

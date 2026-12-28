import Studio from "./studio";

export default function StudioPage() {
  return (
    <>
      <p className="label">CLIPS</p>
      <h1>Clip studio</h1>
      <p className="intro">
        Pick a moment, choose how it fits a vertical screen, and download the
        finished clip.
      </p>
      <Studio />
    </>
  );
}

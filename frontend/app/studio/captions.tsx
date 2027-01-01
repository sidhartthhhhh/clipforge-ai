"use client";
import { useState } from "react";
import { explain, send, type Clip } from "../../lib/api";
import { clock } from "../../lib/selection";

type Props = {
  clip: Clip;
  busy: boolean;
  run: (work: () => Promise<unknown>) => Promise<boolean>;
  /** The finished video is about to be replaced. */
  onRender: () => void;
};

/** Draft captions from speech, correct them, and put them on the clip. */
export default function CaptionEditor({ clip, busy, run, onRender }: Props) {
  // Null shows the saved text; an edit in progress survives the page's refreshes.
  const [edits, setEdits] = useState<string[] | null>(null);
  const path = `/api/v1/clips/${clip.id}/captions/`;
  const track = clip.captions;
  const rendering = clip.status === "QUEUED" || clip.status === "RENDERING";

  if (!track || track.status === "FAILED")
    return (
      <div className="captions">
        {track && <p className="error">{explain(track.failure_reason)}</p>}
        {clip.status === "READY" && (
          <button onClick={() => run(() => send("POST", path))} disabled={busy}>
            {track ? "Try captions again" : "Add captions"}
          </button>
        )}
      </div>
    );
  if (track.status !== "READY")
    return (
      <p className="captions" role="status">
        Listening for speech. This can take a minute.
      </p>
    );

  const texts = edits ?? track.cues.map((cue) => cue.text);
  const cues = track.cues
    .map((cue, index) => ({ ...cue, text: texts[index].trim() }))
    .filter((cue) => cue.text);
  const apply = async () => {
    if (await run(() => send("PUT", path, { cues }))) {
      setEdits(null);
      onRender();
    }
  };
  const remove = async () => {
    if (!window.confirm("Remove the captions from this clip?")) return;
    if (await run(() => send("DELETE", path))) onRender();
  };

  return (
    <details className="captions" open={!clip.captioned}>
      <summary>
        {clip.captioned ? "Captions are on this clip" : "Check the captions"}
      </summary>
      <p>Correct any mistakes. Empty a line to leave it out.</p>
      <ol>
        {track.cues.map((cue, index) => (
          <li key={cue.start}>
            <span>{clock(cue.start)}</span>
            <input
              aria-label={`Caption at ${clock(cue.start)}`}
              value={texts[index]}
              maxLength={120}
              disabled={rendering}
              onChange={(e) =>
                setEdits(
                  texts.map((t, i) => (i === index ? e.target.value : t)),
                )
              }
            />
          </li>
        ))}
      </ol>
      <div className="actions">
        <button
          className="primary"
          onClick={apply}
          disabled={busy || rendering || cues.length === 0}
        >
          {clip.captioned ? "Update captions" : "Put captions on clip"}
        </button>
        <button onClick={remove} disabled={busy || rendering}>
          Remove captions
        </button>
      </div>
    </details>
  );
}

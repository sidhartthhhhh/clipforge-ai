"use client";
import { useEffect, useState, type FormEvent } from "react";
import {
  apiBase,
  explain,
  getBlob,
  send,
  type Clip,
  type Source,
} from "../../lib/api";
import { useAction } from "../../lib/use-action";
import { useResource } from "../../lib/use-resource";
import type { Selection } from "../../lib/selection";
import Notice from "../notice";
import CaptionEditor from "./captions";
import Picker from "./picker";

export default function Studio() {
  const sources = useResource<Source>("/api/v1/sources/", 15000);
  const clips = useResource<Clip>("/api/v1/clips/", 3000);
  const create = useAction(clips.refresh);
  const change = useAction(clips.refresh);
  const [preview, setPreview] = useState<{ id: string; url: string } | null>(
    null,
  );
  const [sourceId, setSourceId] = useState("");
  const [selection, setSelection] = useState<Selection>({
    start: 0,
    duration: 30,
  });
  // Release the previous video's memory when the preview changes or closes.
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url);
    },
    [preview],
  );
  const usable =
    sources.items?.filter((s) => s.status === "READY" && !s.denial_reason) ??
    [];

  const selected = usable.find((s) => s.id === sourceId);
  const choose = (id: string) => {
    const total = usable.find((s) => s.id === id)?.duration ?? 30;
    setSourceId(id);
    setSelection({
      start: 0,
      duration: Math.min(30, Math.floor(total * 100) / 100),
    });
  };

  const addClip = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const body = {
      ...Object.fromEntries(data),
      start: Number(data.get("start")),
      duration: Number(data.get("duration")),
    };
    await create.run(() => send("POST", "/api/v1/clips/", body));
  };
  const show = (clip: Clip) =>
    change.run(async () => {
      const blob = await getBlob(`/api/v1/clips/${clip.id}/video/`);
      setPreview({ id: clip.id, url: URL.createObjectURL(blob) });
    });
  const remove = (clip: Clip) => {
    if (window.confirm(`Permanently delete "${clip.title}"?`))
      change.run(async () => {
        await send("DELETE", `/api/v1/clips/${clip.id}/`);
        if (preview?.id === clip.id) setPreview(null);
      });
  };

  return (
    <>
      <Notice error={sources.error || clips.error} />
      <form className="panel form" onSubmit={addClip}>
        <h2>New clip</h2>
        <div className="columns">
          <label>
            Video
            <select
              name="source"
              required
              value={selected ? sourceId : ""}
              onChange={(e) => choose(e.target.value)}
            >
              <option value="" disabled>
                Choose a video
              </option>
              {usable.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title} ({item.duration?.toFixed(1)} s)
                </option>
              ))}
            </select>
          </label>
          <label>
            Clip title
            <input name="title" required maxLength={200} />
          </label>
          <label>
            Layout
            <select name="layout" defaultValue="crop">
              <option value="crop">Vertical, fill the screen</option>
              <option value="pad">Vertical, whole picture with bars</option>
              <option value="original">Original shape</option>
            </select>
          </label>
          <label>
            Start (seconds)
            <input
              name="start"
              type="number"
              min={0}
              step="any"
              value={Number.isNaN(selection.start) ? "" : selection.start}
              onChange={(e) =>
                setSelection({ ...selection, start: e.target.valueAsNumber })
              }
              required
            />
          </label>
          <label>
            Length (1 to 60 seconds)
            <input
              name="duration"
              type="number"
              min={1}
              max={60}
              step="any"
              value={Number.isNaN(selection.duration) ? "" : selection.duration}
              onChange={(e) =>
                setSelection({ ...selection, duration: e.target.valueAsNumber })
              }
              required
            />
          </label>
        </div>
        {selected && (
          <Picker
            key={selected.id}
            source={selected}
            value={{
              start: selection.start || 0,
              duration: selection.duration || 0,
            }}
            onChange={setSelection}
          />
        )}
        <Notice error={create.error} />
        <button className="primary" disabled={create.busy}>
          Create clip
        </button>
      </form>

      <Notice error={change.error} />
      <section className="panel" aria-live="polite">
        <h2>Clips</h2>
        {clips.items?.length === 0 && <p>No clips yet.</p>}
        <ul className="rows">
          {clips.items?.map((clip) => (
            <li key={clip.id}>
              <div>
                <strong>{clip.title}</strong>
                <p>
                  {clip.source_title} · from {clip.start} s for {clip.duration}{" "}
                  s · {clip.layout}
                </p>
                {clip.attribution && <p>Credit: {clip.attribution}</p>}
                {(clip.failure_reason || clip.denial_reason) && (
                  <p className="error">
                    {explain(clip.failure_reason || clip.denial_reason)}
                  </p>
                )}
                {preview?.id === clip.id && (
                  <video src={preview.url} controls autoPlay playsInline />
                )}
                {!clip.denial_reason && (
                  <CaptionEditor
                    clip={clip}
                    busy={change.busy}
                    run={change.run}
                    onRender={() => preview?.id === clip.id && setPreview(null)}
                  />
                )}
              </div>
              <span className="badge">{clip.status}</span>
              <div className="actions">
                {clip.status === "READY" && !clip.denial_reason && (
                  <>
                    <button onClick={() => show(clip)} disabled={change.busy}>
                      Preview
                    </button>
                    <a
                      className="download"
                      href={`${apiBase}/api/v1/clips/${clip.id}/video/`}
                    >
                      Download
                    </a>
                  </>
                )}
                {clip.status === "FAILED" && !clip.denial_reason && (
                  <button
                    onClick={() =>
                      change.run(() =>
                        send("POST", `/api/v1/clips/${clip.id}/retry/`),
                      )
                    }
                    disabled={change.busy}
                  >
                    Retry
                  </button>
                )}
                <button onClick={() => remove(clip)} disabled={change.busy}>
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

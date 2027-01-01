"use client";
import { useRef, useState } from "react";
import { apiBase, type Source } from "../../lib/api";
import { clock, endAt, startAt, type Selection } from "../../lib/selection";
import Notice from "../notice";

type Props = {
  source: Source;
  value: Selection;
  onChange: (value: Selection) => void;
};

/** Watch a source video and mark where the clip starts and ends. */
export default function Picker({ source, value, onChange }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const stopAt = useRef<number | null>(null);
  const [error, setError] = useState("");
  const [unplayable, setUnplayable] = useState(false);
  const total = source.duration ?? 0;
  const end = value.start + value.duration;

  const setStart = () => {
    setError("");
    onChange(startAt(value, video.current?.currentTime ?? 0, total));
  };
  const setEnd = () => {
    const next = endAt(value, video.current?.currentTime ?? 0, total);
    if (typeof next === "string") return setError(next);
    setError("");
    onChange(next);
  };
  const playSelection = () => {
    const player = video.current;
    if (!player) return;
    player.currentTime = value.start;
    stopAt.current = end;
    // Another action can interrupt playback before it begins; that is not a failure.
    player.play().catch(() => undefined);
  };
  const stopAtEnd = () => {
    const player = video.current;
    if (!player || stopAt.current === null) return;
    if (player.currentTime >= stopAt.current) {
      stopAt.current = null;
      player.pause();
    }
  };

  if (unplayable)
    return (
      <p className="picker" role="status">
        This video can&apos;t be played here. You can still type the start and
        length below.
      </p>
    );
  return (
    <div className="picker">
      <video
        ref={video}
        src={`${apiBase}/api/v1/sources/${source.id}/video/`}
        aria-label={`Source video: ${source.title}`}
        controls
        playsInline
        preload="metadata"
        onTimeUpdate={stopAtEnd}
        onPause={() => (stopAt.current = null)}
        onError={() => setUnplayable(true)}
      />
      <div className="actions">
        <button type="button" onClick={setStart}>
          Start here
        </button>
        <button type="button" onClick={setEnd}>
          End here
        </button>
        <button type="button" onClick={playSelection}>
          Play selection
        </button>
        <span aria-live="polite">
          {clock(value.start)} to {clock(end)} ({value.duration} s)
        </span>
      </div>
      <Notice error={error} />
    </div>
  );
}

"use client";
import { useCallback, useEffect, useState } from "react";
import { get, type Page } from "./api";

/** Load a list and keep it fresh while the page is open. */
export function useResource<T>(path: string, intervalMs = 5000) {
  const [items, setItems] = useState<T[] | null>(null);
  const [error, setError] = useState("");
  const refresh = useCallback(
    () =>
      get<Page<T>>(`${path}?limit=100`)
        .then((page) => {
          setItems(page.results);
          setError("");
        })
        .catch((e: Error) => setError(e.message)),
    [path],
  );
  useEffect(() => {
    const first = setTimeout(refresh, 0);
    const timer = setInterval(refresh, intervalMs);
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [refresh, intervalMs]);
  return { items, error, refresh };
}

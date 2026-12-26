import { useEffect, useState } from "react";

export type Loaded<T> = { state: "loading" } | { state: "failed" } | { state: "ready"; value: T };

/** Runs `load` once per key and reports where it stands. */
export function useLoad<T>(load: () => Promise<T>, key: string): Loaded<T> {
  const [result, setResult] = useState<{ key: string; loaded: Loaded<T> }>({
    key,
    loaded: { state: "loading" },
  });
  useEffect(() => {
    let current = true;
    load().then(
      (value) => current && setResult({ key, loaded: { state: "ready", value } }),
      () => current && setResult({ key, loaded: { state: "failed" } }),
    );
    return () => {
      current = false;
    };
    // `load` is a new function on every render; the key says when to run again.
    // oxlint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return result.key === key ? result.loaded : { state: "loading" };
}

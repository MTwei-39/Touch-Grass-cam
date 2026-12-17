"use client";

import { useEffect, useRef, useState } from "react";

export default function WebcamPreview({ boardUrl = "" }) {
  const [enabled, setEnabled] = useState(false);
  const [key, setKey] = useState("");
  const [src, setSrc] = useState("");
  const [status, setStatus] = useState("");
  const last = useRef("");
  useEffect(() => {
    if (!enabled || !key.trim()) return;
    let stopped = false, timer;
    const controller = new AbortController();
    async function refresh() {
      try {
        const response = await fetch(boardUrl + "/api/frame", {
          headers: { Authorization: "Bearer " + key.trim() },
          cache: "no-store",
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(2000)]),
        });
        if (response.status === 404) throw new Error("Waiting for PC image.py…");
        if (response.status === 403) throw new Error("Wrong pairing key");
        if (!response.ok) throw new Error("Preview HTTP " + response.status);
        const blob = await response.blob();
        if (stopped) return;
        const url = URL.createObjectURL(blob);
        if (last.current) URL.revokeObjectURL(last.current);
        last.current = url;
        setSrc(url);
        setStatus("Live");
      } catch (error) {
        if (!stopped) {
          if (last.current) URL.revokeObjectURL(last.current);
          last.current = "";
          setSrc("");
          setStatus(error.message);
        }
      } finally {
        if (!stopped) timer = setTimeout(refresh, 500);
      }
    }
    refresh();
    return () => {
      stopped = true;
      clearTimeout(timer);
      controller.abort();
      if (last.current) URL.revokeObjectURL(last.current);
      last.current = "";
      setSrc("");
      setStatus("");
    };
  }, [enabled, key, boardUrl]);

  return (
    <section>
      <label>
        <input type="checkbox" checked={enabled}
          onChange={event => setEnabled(event.target.checked)} /> Camera preview
      </label>
      {enabled && (
        <>
          <input type="password" value={key} onChange={event => setKey(event.target.value)}
            placeholder="PC pairing key" aria-label="PC pairing key" autoComplete="off" />
          <p>{key.trim() ? status : "Enter pairing key"}</p>
          {src && <img src={src} alt="Live webcam" className="w-full max-w-sm rounded-lg" />}
        </>
      )}
    </section>
  );
}
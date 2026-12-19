import { useCallback, useEffect, useRef, useState } from "react";

const MIME_CANDIDATES = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
const MAX_SECONDS = 60;
const SILENT_WAV =
  "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=";

export function voiceSupported(): boolean {
  return (
    typeof window !== "undefined" &&
    window.isSecureContext &&
    typeof MediaRecorder !== "undefined" &&
    !!navigator.mediaDevices?.getUserMedia
  );
}

function pickMime(): string | undefined {
  return MIME_CANDIDATES.find((type) => MediaRecorder.isTypeSupported(type));
}

function micError(error: unknown): string {
  const name = error instanceof DOMException ? error.name : "";
  switch (name) {
    case "NotAllowedError":
    case "SecurityError":
      return "No tengo permiso para usar el micrófono. Actívalo en los ajustes del navegador para este sitio.";
    case "NotFoundError":
      return "No encuentro ningún micrófono.";
    case "NotReadableError":
      return "El micrófono está siendo usado por otra aplicación.";
    default:
      return "No pude abrir el micrófono.";
  }
}

export type RecorderState = "idle" | "recording";

export function useRecorder(onError: (message: string) => void) {
  const [state, setState] = useState<RecorderState>("idle");
  const [seconds, setSeconds] = useState(0);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const chunks = useRef<Blob[]>([]);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const resolver = useRef<((blob: Blob | null) => void) | null>(null);

  const release = useCallback(() => {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    recorder.current = null;
    setSeconds(0);
    setState("idle");
  }, []);

  useEffect(
    () => () => {
      if (recorder.current && recorder.current.state !== "inactive") {
        recorder.current.onstop = null;
        recorder.current.stop();
      }
      release();
    },
    [release],
  );

  const start = useCallback(async () => {
    if (recorder.current) return false;
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
      });
    } catch (error) {
      onError(micError(error));
      return false;
    }
    const mimeType = pickMime();
    const media = new MediaRecorder(stream.current, mimeType ? { mimeType } : undefined);
    chunks.current = [];
    media.ondataavailable = (event) => {
      if (event.data.size > 0) chunks.current.push(event.data);
    };
    media.onstop = () => {
      const blob = chunks.current.length ? new Blob(chunks.current, { type: media.mimeType }) : null;
      release();
      resolver.current?.(blob);
      resolver.current = null;
    };
    recorder.current = media;
    media.start();
    setState("recording");
    timer.current = setInterval(() => {
      setSeconds((value) => {
        if (value + 1 >= MAX_SECONDS && media.state === "recording") media.stop();
        return value + 1;
      });
    }, 1000);
    return true;
  }, [onError, release]);

  const stop = useCallback(
    () =>
      new Promise<Blob | null>((resolve) => {
        const media = recorder.current;
        if (!media || media.state === "inactive") {
          resolve(null);
          return;
        }
        resolver.current = resolve;
        media.stop();
      }),
    [],
  );

  const cancel = useCallback(() => {
    const media = recorder.current;
    if (!media) return;
    media.onstop = null;
    if (media.state !== "inactive") media.stop();
    release();
  }, [release]);

  return { state, seconds, start, stop, cancel };
}

let element: HTMLAudioElement | null = null;
let currentUrl: string | null = null;
let onEnd: (() => void) | null = null;

function audio(): HTMLAudioElement {
  if (!element) {
    element = new Audio();
    element.addEventListener("ended", () => finish());
    element.addEventListener("error", () => finish());
  }
  return element;
}

function finish() {
  if (currentUrl) URL.revokeObjectURL(currentUrl);
  currentUrl = null;
  const callback = onEnd;
  onEnd = null;
  callback?.();
}

export function unlockAudio() {
  const player = audio();
  if (!player.paused) return;
  player.src = SILENT_WAV;
  void player.play().catch(() => {});
}

export function stopAudio() {
  if (!element) return;
  element.pause();
  element.removeAttribute("src");
  finish();
}

export async function playAudio(blob: Blob, ended: () => void): Promise<boolean> {
  stopAudio();
  const player = audio();
  currentUrl = URL.createObjectURL(blob);
  onEnd = ended;
  player.src = currentUrl;
  try {
    await player.play();
    return true;
  } catch {
    finish();
    return false;
  }
}

import { useEffect, useRef, useState } from "react";

export default function AudioJournalRecorder({ onSubmit }) {
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const [recording, setRecording] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => () => recorderRef.current?.stream?.getTracks().forEach((track) => track.stop()), []);

  async function start() {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => chunksRef.current.push(event.data);
      recorder.onstop = async () => {
        setSubmitting(true);
        try {
          await onSubmit(new Blob(chunksRef.current, { type: recorder.mimeType }));
        } catch (requestError) {
          setError(requestError.message || "Unable to save your journal entry.");
        } finally {
          stream.getTracks().forEach((track) => track.stop());
          setSubmitting(false);
        }
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch {
      setError("Microphone access is required to record a journal entry.");
    }
  }

  function stop() {
    recorderRef.current?.stop();
    setRecording(false);
  }

  return <section className="mb-7 rounded-2xl border border-white/10 bg-white/5 p-5"><h2 className="font-semibold">Record a reflection</h2><p className="mt-1 text-sm text-gray-300">Record a short voice journal and Alma will process it securely.</p><button className="mt-4 rounded-xl bg-sky-400 px-4 py-2 text-sm font-semibold text-slate-950 disabled:opacity-60" disabled={submitting} onClick={recording ? stop : start}>{submitting ? "Processing…" : recording ? "Stop recording" : "Start recording"}</button>{error && <p className="mt-3 text-sm text-rose-200">{error}</p>}</section>;
}

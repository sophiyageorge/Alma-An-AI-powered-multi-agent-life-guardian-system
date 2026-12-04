import { useState } from "react";
import AudioJournalRecorder from "../../components/common/AudioJournalRecorder";
import PageState from "../../components/common/PageState";
import SectionTitle from "../../components/common/SectionTitle";
import { useMentalHealth } from "../../hooks/useMentalHealth";
import { submitTextJournal, transcribeJournal } from "../../services/mentalHealthApi";

export default function MentalHealthPage() {
  const { data, loading, error, isRefreshing, reload } = useMentalHealth();
  const [recordingMessage, setRecordingMessage] = useState(null);
  const [mood, setMood] = useState(null);
  const [reflection, setReflection] = useState("");
  const [checkInMessage, setCheckInMessage] = useState(null);
  const [submittingCheckIn, setSubmittingCheckIn] = useState(false);
  const [submittedResponse, setSubmittedResponse] = useState(null);
  const [checkInError, setCheckInError] = useState(false);

  async function submitJournal(audioBlob) {
    const result = await transcribeJournal(audioBlob);
    let moodData = result.llm_response;
    if (typeof moodData === "string") {
      try { moodData = JSON.parse(moodData); } catch { moodData = {}; }
    }
    setSubmittedResponse({
      journal_text: result.journal_text,
      mood: moodData?.analysis?.detected_mood,
      mood_score: moodData?.analysis?.mood_score,
      stress_level: moodData?.analysis?.stress_level,
      acknowledgment: moodData?.response?.acknowledgment,
      suggestions: moodData?.response?.suggestions || [],
      closing_encouragement: moodData?.response?.closing_encouragement,
    });
    setRecordingMessage(result.journal_text ? "Your reflection was saved." : "Your reflection was processed.");
    await reload();
  }

  async function submitCheckIn() {
    setSubmittingCheckIn(true);
    setCheckInMessage(null);
    try {
      const journalText = reflection.trim() || `I am feeling ${mood.toLowerCase()} today.`;
      const result = await submitTextJournal(journalText, mood);
      setSubmittedResponse(result);
      setCheckInMessage("Alma’s response is ready below.");
      setCheckInError(false);
      setReflection("");
      setMood(null);
      await reload();
    } catch (requestError) {
      setCheckInMessage(requestError.message || "Alma could not process this check-in. Please try again.");
      setCheckInError(true);
    } finally {
      setSubmittingCheckIn(false);
    }
  }
  const displayData = submittedResponse || data;
  return (
    <>
      <SectionTitle title="Mental health" description="Today’s reflection and supportive suggestions." />
      <AudioJournalRecorder onSubmit={submitJournal} />
      {recordingMessage && <p className="mb-4 rounded-xl bg-emerald-500/10 p-3 text-sm text-emerald-100">{recordingMessage}</p>}
      <PageState loading={loading} error={error} hasData={true} isRefreshing={isRefreshing} onRetry={reload} empty={false}>
        {!data && <div className="mb-5 rounded-xl border border-sky-400/30 bg-sky-400/10 p-4 text-sm text-sky-100">Your AI reflection is being prepared. In the meantime, use the private daily check-in below or record a voice reflection.</div>}
        <section className="mb-5 rounded-2xl border border-fuchsia-400/20 bg-gradient-to-br from-fuchsia-500/10 to-sky-500/10 p-6">
          <h2 className="text-xl font-bold">Daily check-in</h2><p className="mt-1 text-sm text-gray-300">How are you feeling right now?</p>
          <div className="mt-4 flex flex-wrap gap-2">{[["😔", "Low"], ["😕", "Uneasy"], ["😐", "Okay"], ["🙂", "Good"], ["😄", "Great"]].map(([icon, label]) => <button key={label} type="button" onClick={() => setMood(label)} className={`rounded-xl border px-4 py-3 text-sm transition ${mood === label ? "border-fuchsia-300 bg-fuchsia-400/20 text-white" : "border-white/10 bg-white/5 text-gray-200 hover:bg-white/10"}`}><span className="mr-2 text-lg">{icon}</span>{label}</button>)}</div>
          <label className="mt-5 block text-sm font-medium text-sky-100" htmlFor="reflection">A short reflection</label>
          <textarea id="reflection" value={reflection} onChange={(event) => setReflection(event.target.value)} placeholder="What is on your mind today?" className="mt-2 min-h-28 w-full rounded-xl border border-white/10 bg-slate-950/50 p-3 text-sm text-white placeholder:text-gray-500 focus:border-sky-300 focus:outline-none" />
          <button type="button" disabled={submittingCheckIn || (!mood && !reflection.trim())} onClick={submitCheckIn} className="mt-3 rounded-xl bg-sky-300 px-4 py-2 text-sm font-semibold text-slate-950 disabled:cursor-not-allowed disabled:opacity-50">{submittingCheckIn ? "Getting response…" : "Get supportive response"}</button>
          {checkInMessage && <p className={`mt-3 text-sm ${checkInError ? "text-rose-200" : "text-emerald-100"}`} role="status">{checkInMessage}</p>}
        </section>
        <section className="mb-5 rounded-2xl border border-emerald-400/20 bg-emerald-500/10 p-5"><h2 className="font-semibold text-emerald-100">One-minute reset</h2><ol className="mt-3 space-y-2 text-sm text-gray-200"><li>1. Inhale slowly for four counts.</li><li>2. Exhale slowly for six counts.</li><li>3. Repeat five times, noticing your shoulders relax.</li></ol></section>
        <section className="rounded-2xl border border-sky-400/20 bg-gradient-to-br from-sky-500/10 to-indigo-500/10 p-6">
          <div className="mb-5 flex flex-wrap items-center gap-3"><span className="rounded-full bg-sky-400/20 px-3 py-1 text-sm capitalize text-sky-100">{displayData?.mood || "Unspecified mood"}</span>{displayData?.mood_score != null && <span className="text-sm text-gray-300">Mood score: {displayData.mood_score}</span>}{displayData?.stress_level != null && <span className="text-sm text-gray-300">Stress: {displayData.stress_level}</span>}</div>
          <p className="whitespace-pre-wrap leading-7 text-gray-100">{displayData?.journal_text}</p>
          {displayData?.acknowledgment && <p className="mt-5 rounded-xl bg-white/10 p-4 text-sm text-sky-50">{displayData.acknowledgment}</p>}
          {displayData?.suggestions?.length > 0 && <div className="mt-5"><h2 className="mb-2 font-semibold">Suggestions</h2><ul className="space-y-2 text-sm text-gray-200">{displayData.suggestions.map((suggestion, index) => <li key={`${suggestion.title || "suggestion"}-${index}`} className="rounded-lg bg-black/15 p-3"><p className="font-semibold text-white">{suggestion.title || suggestion.text || "Suggestion"}</p>{suggestion.description && <p className="mt-1 text-gray-300">{suggestion.description}</p>}</li>)}</ul></div>}
          {displayData?.closing_encouragement && <p className="mt-5 text-sm italic text-sky-100">{displayData.closing_encouragement}</p>}
        </section>
        <p className="mt-5 rounded-xl border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-100">Alma provides wellbeing support, not emergency or medical care. If you may harm yourself or someone else, contact local emergency services or a crisis helpline now.</p>
      </PageState>
    </>
  );
}

import { useState } from "react";
import PageState from "../../components/common/PageState";
import SectionTitle from "../../components/common/SectionTitle";
import { useExercise } from "../../hooks/useExercise";

export default function ExercisePage() {
  const { data, loading, error, isRefreshing, reload } = useExercise();
  const [completed, setCompleted] = useState({});
  const [waterGlasses, setWaterGlasses] = useState(0);
  const workouts = data?.workouts?.length ? data.workouts : [
    { id: "starter-walk", activity: "Easy walk", duration: "20 minutes", notes: "Choose a comfortable pace and stop if you feel unwell." },
    { id: "starter-mobility", activity: "Gentle mobility", duration: "5 minutes", notes: "Slow shoulder, hip, and ankle movements." },
    { id: "starter-breathing", activity: "Cool-down breathing", duration: "3 minutes", notes: "Breathe slowly and recover before continuing your day." },
  ];
  return (
    <>
      <SectionTitle title="Your exercise plan" description="Daily movement steps and hydration progress." />
      <PageState loading={loading} error={error} hasData={true} isRefreshing={isRefreshing} onRetry={reload} empty={false}>
        {!data && <div className="mb-5 rounded-xl border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-100">Starter routine — this is a general guide, not a personalized exercise prescription. Alma will replace it when your saved plan is ready.</div>}
        <div className="rounded-2xl border border-violet-500/20 bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 p-6">
          <div className="mb-5 flex items-center justify-between gap-4"><h3 className="text-xl font-bold">Today’s movement steps</h3><span className="rounded-full bg-violet-500/20 px-3 py-1 text-sm capitalize text-violet-200">{data?.intensity || "starter"}</span></div>
          {data?.warnings?.length > 0 && <div className="mb-5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-amber-100">{data.warnings.join(" ")}</div>}
          <div className="space-y-3">{workouts.map((workout, index) => <button key={workout.id} type="button" onClick={() => setCompleted((current) => ({ ...current, [workout.id]: !current[workout.id] }))} className={`flex w-full items-start gap-3 rounded-xl border p-4 text-left transition ${completed[workout.id] ? "border-emerald-400/40 bg-emerald-500/10" : "border-white/10 bg-white/5 hover:bg-white/10"}`}><span className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${completed[workout.id] ? "bg-emerald-400 text-slate-950" : "bg-violet-500/30 text-violet-100"}`}>{completed[workout.id] ? "✓" : index + 1}</span><span><span className="block font-semibold">{workout.activity}</span>{workout.duration && <span className="block text-sm text-violet-200">{workout.duration}</span>}{workout.notes && <span className="mt-1 block text-sm text-gray-300">{workout.notes}</span>}</span></button>)}</div>
          {data?.recovery_advice && <p className="mt-5 rounded-xl bg-emerald-500/10 p-4 text-sm text-emerald-100">{data.recovery_advice}</p>}
        </div>
        <section className="mt-5 rounded-2xl border border-cyan-400/20 bg-gradient-to-br from-cyan-500/10 to-blue-500/10 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="text-xl font-bold">Water intake</h2><p className="mt-1 text-sm text-cyan-100">Track eight glasses today. Adjust this goal to your clinician’s guidance, activity, and climate.</p></div><span className="rounded-full bg-cyan-400/20 px-3 py-1 text-sm text-cyan-100">{waterGlasses} / 8 glasses</span></div>
          <div className="mt-5 flex flex-wrap gap-2">{Array.from({ length: 8 }, (_, index) => <button key={index} type="button" onClick={() => setWaterGlasses(index + 1 === waterGlasses ? index : index + 1)} aria-label={`Set water intake to ${index + 1} glasses`} className={`h-11 w-11 rounded-xl text-xl transition ${index < waterGlasses ? "bg-cyan-300 text-slate-950" : "bg-white/10 text-cyan-100 hover:bg-white/20"}`}>💧</button>)}</div>
        </section>
      </PageState>
    </>
  );
}

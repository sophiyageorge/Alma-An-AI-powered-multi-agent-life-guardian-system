import { useState } from "react";
import MetricCard from "../../components/cards/MetricCard";
import PageState from "../../components/common/PageState";
import SectionTitle from "../../components/common/SectionTitle";
import HealthDailyUpdateForm from "../../components/dashboard/HealthDailyUpdateForm";
import { useHealth } from "../../hooks/useHealth";

const labels = {
  heart_rate: "Heart rate",
  spo2: "Blood oxygen",
  bp_systolic: "Systolic blood pressure",
  bp_diastolic: "Diastolic blood pressure",
};

export default function HealthPage() {
  const { data, loading, error, isRefreshing, reload } = useHealth({ limit: 30 });
  const [showForm, setShowForm] = useState(false);
  const latest = data?.items?.[0];

  return (
    <>
      <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <SectionTitle title="Health data" description="Your recent health readings, kept separate from other wellness data." />
        <button className="rounded-xl bg-white px-4 py-2 text-sm font-semibold text-gray-950" onClick={() => setShowForm((visible) => !visible)}>
          {showForm ? "Close update" : "Add reading"}
        </button>
      </div>
      {showForm && <div className="mb-8"><HealthDailyUpdateForm onSuccess={reload} /></div>}
      <PageState loading={loading} error={error} hasData={true} isRefreshing={isRefreshing} onRetry={reload} empty={false}>
        {!data?.items?.length && <div className="mb-5 rounded-xl border border-cyan-400/30 bg-cyan-400/10 p-4 text-sm text-cyan-100">No health readings are saved yet. Add a reading to begin your personal trend history—Alma will not estimate or invent vital signs.</div>}
        <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Object.entries(labels).map(([key, label]) => <MetricCard key={key} label={label} value={latest?.[key] ?? "--"} detail={latest?.recorded_at ? new Date(latest.recorded_at).toLocaleString() : "No reading yet"} />)}
        </div>
        <section className="rounded-2xl border border-white/10 bg-white/5 p-5">
          <h2 className="mb-4 text-lg font-semibold">Recent readings</h2>
          <div className="space-y-3">
            {data?.items?.length ? data.items.map((reading) => <article key={reading.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-black/15 p-4 text-sm"><span className="text-gray-300">{new Date(reading.recorded_at).toLocaleString()}</span><span>♥ {reading.heart_rate ?? "--"} bpm</span><span>◎ {reading.spo2 ?? "--"}%</span><span>BP {reading.bp_systolic ?? "--"}/{reading.bp_diastolic ?? "--"}</span></article>) : <p className="rounded-xl border border-dashed border-white/15 bg-black/10 p-4 text-sm text-gray-300">Your saved readings will appear here in time order after you use “Add reading.”</p>}
          </div>
        </section>
        <p className="mt-5 rounded-xl border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-100">Alma can help you record trends but does not diagnose conditions. Seek urgent medical care for severe symptoms or concerning readings.</p>
      </PageState>
    </>
  );
}

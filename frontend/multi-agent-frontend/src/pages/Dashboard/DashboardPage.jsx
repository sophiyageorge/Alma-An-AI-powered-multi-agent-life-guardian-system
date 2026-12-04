import { Link } from "react-router-dom";
import MetricCard from "../../components/cards/MetricCard";
import SectionTitle from "../../components/common/SectionTitle";

const domains = [
  ["Nutrition", "View today’s meals and plan history.", "/nutrition", "🥗"],
  ["Exercise", "Review your current workout plan.", "/exercise", "🏃"],
  ["Health", "Track vital readings and trends.", "/health", "🫀"],
  ["Mental Health", "Reflect and record today’s journal.", "/mental-health", "🧠"],
  ["Grocery", "See your current shopping list.", "/grocery", "🛒"],
];

export default function DashboardPage() {
  return (
    <>
      <SectionTitle title="Wellness dashboard" description="A focused overview—open a domain when you want its detailed data." />
      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard label="Nutrition" value="Plan" unit="ready" tone="amber" />
        <MetricCard label="Wellness" value="5" unit="areas" tone="violet" />
        <MetricCard label="Health readings" value="Track" unit="daily" tone="cyan" />
      </div>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {domains.map(([title, description, to, icon]) => (
          <Link key={to} to={to} className="rounded-2xl border border-white/10 bg-white/5 p-6 transition hover:-translate-y-1 hover:border-cyan-400/40 hover:bg-white/10">
            <span className="text-3xl">{icon}</span>
            <h3 className="mt-4 text-lg font-semibold text-white">{title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-gray-300">{description}</p>
            <span className="mt-5 inline-block text-sm text-cyan-300">Open {title} →</span>
          </Link>
        ))}
      </div>
    </>
  );
}

export default function MetricCard({ label, value, unit, detail, tone = "cyan" }) {
  const tones = {
    cyan: "from-cyan-500/10 to-blue-500/10 border-cyan-500/20",
    rose: "from-rose-500/10 to-pink-500/10 border-rose-500/20",
    violet: "from-violet-500/10 to-fuchsia-500/10 border-violet-500/20",
    amber: "from-amber-500/10 to-orange-500/10 border-amber-500/20",
  };
  return (
    <div className={`rounded-2xl border bg-gradient-to-br p-5 backdrop-blur-xl ${tones[tone] || tones.cyan}`}>
      <p className="text-sm text-gray-300">{label}</p>
      <p className="mt-2 text-3xl font-bold text-white">{value ?? "--"} <span className="text-base font-normal text-gray-300">{unit}</span></p>
      {detail && <p className="mt-2 text-xs text-gray-400">{detail}</p>}
    </div>
  );
}

export default function SectionTitle({ title, description, action }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h2 className="text-2xl font-bold text-white">{title}</h2>
        {description && <p className="mt-1 text-sm text-cyan-100/70">{description}</p>}
      </div>
      {action}
    </div>
  );
}

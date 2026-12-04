export function LoadingState() {
  return <div className="animate-pulse space-y-4" aria-live="polite"><div className="h-28 rounded-2xl bg-white/10" /><div className="h-20 rounded-2xl bg-white/5" /><p className="text-sm text-gray-300">Loading your saved wellness data…</p></div>;
}

export function ErrorState({ message, onRetry, compact = false }) {
  return <div className={`rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-100 ${compact ? "p-3 text-sm" : "p-5"}`} role="alert"><p>{message}</p>{onRetry && <button className="mt-3 rounded-lg border border-rose-300/40 px-3 py-1.5 text-sm font-semibold" onClick={onRetry}>Retry</button>}</div>;
}

export function EmptyState({ title = "Preparing your plan", description = "Alma is collecting the information needed for this area." }) {
  return <div className="rounded-2xl border border-cyan-300/20 bg-cyan-400/5 p-6 text-gray-200" role="status"><p className="font-semibold">{title}</p><p className="mt-1 text-sm text-gray-300">{description}</p><p className="mt-4 text-xs leading-relaxed text-cyan-100">Your current-week plan is being prepared. This page will show only saved, relevant results when the workflow finishes — it is not a network error.</p></div>;
}

export default function PageState({ loading, error, empty, hasData, onRetry, isRefreshing, children, emptyTitle, emptyDescription }) {
  if (loading) return <LoadingState />;
  if (error && !hasData) return <ErrorState message={error} onRetry={onRetry} />;
  if (empty) return <EmptyState title={emptyTitle} description={emptyDescription} />;
  return <>{error && <div className="mb-4"><ErrorState message={`${error} Showing your previously saved data.`} onRetry={onRetry} compact /></div>}{isRefreshing && <p className="mb-3 text-xs text-cyan-200">Refreshing saved data…</p>}{children}</>;
}

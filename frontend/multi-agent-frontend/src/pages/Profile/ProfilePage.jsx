import { useEffect, useState } from "react";
import PageState from "../../components/common/PageState";
import SectionTitle from "../../components/common/SectionTitle";
import { useProfile } from "../../hooks/useProfile";
import { requestNutritionRefresh, updateProfile } from "../../services/profileApi";
import toast from "react-hot-toast";

const fields = [
  ["diet", "Diet", "e.g. vegetarian"],
  ["goal", "Goal", "e.g. maintain weight"],
  ["region", "Region", "e.g. Kerala"],
  ["calories", "Daily calorie target", "e.g. 1800"],
  ["meal_type", "Meal preference", "e.g. home food"],
];

const inputClass = "mt-1 w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-slate-900 placeholder:text-slate-500 shadow-sm transition focus:border-cyan-500 focus:bg-white focus:outline-none focus:ring-4 focus:ring-cyan-400/20";
const inputStyle = { colorScheme: "light", backgroundColor: "#f8fafc", color: "#0f172a", WebkitTextFillColor: "#0f172a" };

function profileDraft(profile) {
  return {
    diet: profile?.diet ?? "",
    goal: profile?.goal ?? "",
    region: profile?.region ?? "",
    calories: profile?.calories ?? "",
    meal_type: profile?.meal_type ?? "",
    restrictions: profile?.restrictions?.join(", ") ?? "",
    preparation_instructions: profile?.preparation_instructions ?? "",
  };
}

export default function ProfilePage() {
  const { data, loading, error, isRefreshing, reload } = useProfile();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(() => profileDraft(data));
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saved, setSaved] = useState(false);

  const handleRefreshPlan = async () => {
    try {
      await requestNutritionRefresh();
    } catch (requestError) {
      toast.error(requestError.message || "Could not start the meal plan refresh.");
    }
  };

  useEffect(() => {
    if (data && !editing) setDraft(profileDraft(data));
  }, [data, editing]);

  const setField = (field, value) => {
    setDraft((current) => ({ ...current, [field]: value }));
    setSaveError("");
    setSaved(false);
  };

  const handleSave = async (event) => {
    event.preventDefault();
    setSaving(true);
    setSaveError("");
    setSaved(false);
    try {
      const nextProfile = {
        diet: draft.diet.trim(),
        goal: draft.goal.trim(),
        region: draft.region.trim(),
        calories: Number(draft.calories),
        meal_type: draft.meal_type.trim(),
        restrictions: draft.restrictions.split(",").map((item) => item.trim()).filter(Boolean),
        preparation_instructions: draft.preparation_instructions.trim(),
      };
      await updateProfile(nextProfile);
      setEditing(false);
      setSaved(true);
      await reload();
    } catch (requestError) {
      setSaveError(requestError.message || "Could not save your profile. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <SectionTitle title="Profile" description="Preferences that guide your wellness plans." />
      <PageState loading={loading} error={error} hasData={Boolean(data)} isRefreshing={isRefreshing} onRetry={reload} empty={!data} emptyTitle="No profile preferences saved" emptyDescription="Your profile preferences will appear here after setup.">
        <section className="max-w-2xl rounded-2xl border border-white/10 bg-white/5 p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-semibold text-white">Nutrition preferences</h2>
            {!editing && <div className="flex flex-wrap gap-2">
              <button type="button" onClick={handleRefreshPlan} className="rounded-lg border border-cyan-300/40 bg-cyan-900 px-4 py-2 text-sm font-semibold text-white hover:bg-cyan-800 focus:outline-none focus:ring-2 focus:ring-cyan-200">Refresh meal plan</button>
              <button type="button" onClick={() => { setDraft(profileDraft(data)); setSaveError(""); setSaved(false); setEditing(true); }} className="rounded-lg border border-blue-300/40 bg-blue-800 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-200">Edit preferences</button>
            </div>}
          </div>

          {editing ? (
            <form onSubmit={handleSave} className="space-y-4">
              {fields.map(([field, label, placeholder]) => (
                <label key={field} className="block text-sm text-gray-300">
                  {label}
                  <input
                    className={inputClass}
                    style={inputStyle}
                    type={field === "calories" ? "number" : "text"}
                    min={field === "calories" ? "1" : undefined}
                    autoComplete="off"
                    required
                    value={draft[field]}
                    placeholder={placeholder}
                    onChange={(event) => setField(field, event.target.value)}
                  />
                </label>
              ))}
              <label className="block text-sm text-gray-300">
                Dietary restrictions <span className="text-gray-400">(comma-separated)</span>
                <input className={inputClass} style={inputStyle} type="text" autoComplete="off" value={draft.restrictions} placeholder="e.g. peanuts, lactose" onChange={(event) => setField("restrictions", event.target.value)} />
              </label>
              <label className="block text-sm text-gray-300">
                Extra preparation instructions <span className="text-gray-400">(optional)</span>
                <textarea
                  className={`${inputClass} min-h-28 resize-y`}
                  style={inputStyle}
                  maxLength={2000}
                  value={draft.preparation_instructions}
                  placeholder="e.g. keep recipes mild, use simple ingredients, and give 2 clear cooking steps for each meal."
                  onChange={(event) => setField("preparation_instructions", event.target.value)}
                />
                <span className="mt-1 block text-xs text-gray-400">You can specify cooking style, ingredients to favor, or how many preparation steps each meal should include.</span>
              </label>
              {saveError && <p className="text-sm text-rose-300" role="alert">{saveError}</p>}
              <div className="flex flex-wrap gap-3 pt-2">
                <button type="submit" disabled={saving} className="rounded-lg border border-blue-300/40 bg-blue-800 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-200 disabled:cursor-wait disabled:opacity-60">{saving ? "Saving preferences…" : "Save preferences"}</button>
                <button type="button" disabled={saving} onClick={() => { setDraft(profileDraft(data)); setEditing(false); setSaveError(""); }} className="rounded-lg border border-white/20 px-4 py-2 text-sm text-white hover:bg-white/10 disabled:opacity-60">Cancel</button>
              </div>
            </form>
          ) : (
            <>
              {saved && <p className="mb-4 text-sm text-emerald-300" role="status">Preferences saved. The meal plan refresh runs in the background; if the AI service is unavailable, your existing plan will remain.</p>}
              <dl className="grid grid-cols-1 gap-5 sm:grid-cols-2">
                {fields.map(([field, label]) => <div key={field}><dt className="text-sm text-gray-400">{label}</dt><dd className="mt-1 font-medium capitalize text-white">{data?.[field] || "Not set"}</dd></div>)}
                <div className="sm:col-span-2"><dt className="text-sm text-gray-400">Dietary restrictions</dt><dd className="mt-1 text-white">{data?.restrictions?.length ? data.restrictions.join(", ") : "None recorded"}</dd></div>
                <div className="sm:col-span-2"><dt className="text-sm text-gray-400">Extra preparation instructions</dt><dd className="mt-1 whitespace-pre-wrap text-white">{data?.preparation_instructions || "None recorded"}</dd></div>
              </dl>
            </>
          )}
        </section>
      </PageState>
    </>
  );
}

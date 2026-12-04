import { useState } from "react";
import PageState from "../../components/common/PageState";
import SectionTitle from "../../components/common/SectionTitle";
import { useGrocery } from "../../hooks/useGrocery";
import "./GroceryPage.css";

const categoryOrder = ["Produce", "Meat & Seafood", "Dairy & Eggs", "Grains & Bakery", "Pantry", "Other"];

function getCategory(item) {
  if (item.category) return item.category;
  const name = item.item.toLowerCase();
  if (/apple|banana|berry|berries|fruit|vegetable|tomato|onion|potato|spinach|carrot|pepper|lettuce|cucumber|garlic|ginger|lemon|lime|herb|cilantro|coriander leaves/.test(name)) return "Produce";
  if (/chicken|beef|pork|fish|salmon|tuna|shrimp|prawn|mutton|lamb|turkey/.test(name)) return "Meat & Seafood";
  if (/milk|cheese|yogurt|yoghurt|butter|cream|paneer|egg/.test(name)) return "Dairy & Eggs";
  if (/rice|bread|flour|oat|pasta|noodle|cereal|quinoa|atta|roti|wrap/.test(name)) return "Grains & Bakery";
  if (/lentil|dal|bean|chickpea|oil|salt|sugar|spice|cumin|turmeric|chili|chilli|cinnamon|curry powder|sauce|vinegar|nut|seed|honey/.test(name)) return "Pantry";
  return "Other";
}

export default function GroceryPage() {
  const { data, loading, error, isRefreshing, reload } = useGrocery();
  const [checked, setChecked] = useState({});
  const items = data?.items?.length ? data.items : [
    { id: "starter-oats", item: "Oats", quantity: "500 g", category: "Grains" },
    { id: "starter-fruit", item: "Seasonal fruit", quantity: "6 pieces", category: "Produce" },
    { id: "starter-vegetables", item: "Mixed vegetables", quantity: "1 kg", category: "Produce" },
    { id: "starter-lentils", item: "Lentils", quantity: "500 g", category: "Pantry" },
    { id: "starter-nuts", item: "Mixed nuts", quantity: "200 g", category: "Pantry" },
  ];
  const completedCount = items.filter((item) => checked[item.id] || item.checked).length;
  const groupedItems = items.reduce((groups, item) => {
    const category = getCategory(item);
    (groups[category] ||= []).push(item);
    return groups;
  }, {});
  const categories = [...categoryOrder.filter((category) => groupedItems[category]), ...Object.keys(groupedItems).filter((category) => !categoryOrder.includes(category)).sort()];

  function downloadList() {
    const escapeCsv = (value) => {
      let text = String(value ?? "");
      if (/^[=+@-]/.test(text)) text = `'${text}`;
      return `"${text.replaceAll('"', '""')}"`;
    };
    const rows = [
      ["Item", "Quantity", "Category", "Checked"],
      ...items.map((item) => [item.item, item.quantity, getCategory(item), checked[item.id] || item.checked ? "Yes" : "No"]),
    ];
    const csv = rows.map((row) => row.map(escapeCsv).join(",")).join("\r\n");
    const url = URL.createObjectURL(new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "alma-grocery-list.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <>
      <SectionTitle title="Grocery list" description="Shopping items for your current nutrition plan." />
      <div id="grocery-print-area">
      <div className="grocery-print-heading"><h1>Alma Grocery List</h1><p>Shopping list for your current nutrition plan</p></div>
      <PageState loading={loading} error={error} hasData={true} isRefreshing={isRefreshing} onRetry={reload} empty={false}>
        {!data?.items?.length && <div className="mb-5 rounded-xl border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-100">Starter list — Alma will replace these general items when your generated plan is ready.</div>}
        <section className="rounded-2xl border border-emerald-400/20 bg-gradient-to-br from-emerald-500/10 to-teal-500/10 p-6">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 grocery-screen-only"><div><h2 className="text-xl font-bold">Current list</h2><p className="mt-1 text-sm text-emerald-100">{completedCount} of {items.length} items checked</p></div><div className="flex items-center gap-3">{data?.shop_number && <span className="text-sm text-emerald-100">Shop #{data.shop_number}</span>}<button type="button" onClick={() => window.print()} disabled={!data?.items?.length} className="rounded-lg border border-emerald-200/40 bg-emerald-900/70 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50">Print / Save as PDF</button><button type="button" onClick={downloadList} disabled={!data?.items?.length} className="rounded-lg border border-emerald-200/40 bg-emerald-900/70 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50">Download CSV</button></div></div>
          <div className="mb-5 h-2 overflow-hidden rounded-full bg-black/20"><div className="h-full rounded-full bg-emerald-300 transition-all" style={{ width: `${items.length ? (completedCount / items.length) * 100 : 0}%` }} /></div>
          <div className="space-y-6">{categories.map((category) => <div key={category} className="grocery-category"><h3 className="mb-2 border-b border-white/10 pb-2 text-sm font-bold uppercase tracking-wider text-emerald-100">{category}</h3><ul className="space-y-2">{groupedItems[category].map((item) => { const isChecked = Boolean(checked[item.id] || item.checked); return <li key={item.id}><button type="button" onClick={() => setChecked((current) => ({ ...current, [item.id]: !isChecked }))} className="grocery-item flex w-full items-center justify-between gap-4 rounded-xl bg-black/15 px-4 py-3 text-left transition hover:bg-white/10"><span className="flex items-center gap-3"><span className={`grocery-checkbox flex h-6 w-6 shrink-0 items-center justify-center rounded-md border ${isChecked ? "border-emerald-300 bg-emerald-300 text-slate-950" : "border-white/30"}`}>{isChecked ? "✓" : ""}</span><span className={isChecked ? "text-gray-500 line-through" : "text-white"}>{item.item}</span></span><span className="text-right text-sm text-emerald-100">{item.quantity || "As needed"}</span></button></li>; })}</ul></div>)}</div>
        </section>
      </PageState>
      </div>
    </>
  );
}

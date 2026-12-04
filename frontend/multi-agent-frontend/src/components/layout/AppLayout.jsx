import { NavLink, Outlet } from "react-router-dom";
import AlmaHeader from "../AlmaHeader";

const navigation = [
  ["Dashboard", "/home"], ["Nutrition", "/nutrition"], ["Exercise", "/exercise"],
  ["Health", "/health"], ["Mental Health", "/mental-health"], ["Grocery", "/grocery"], ["Profile", "/profile"],
];

export default function AppLayout() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 text-white">
      <AlmaHeader />
      <nav className="sticky top-0 z-20 border-y border-white/10 bg-slate-950/65 px-4 py-3 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl gap-2 overflow-x-auto">
          {navigation.map(([label, to]) => (
            <NavLink key={to} to={to} className={({ isActive }) => `whitespace-nowrap rounded-full px-4 py-2 text-sm transition ${isActive ? "bg-cyan-500/20 text-cyan-200" : "text-gray-300 hover:bg-white/10"}`}>
              {label}
            </NavLink>
          ))}
        </div>
      </nav>
      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8"><Outlet /></main>
    </div>
  );
}

import { useState } from "react";
import { Activity, Brain, Dumbbell, Utensils } from "lucide-react";
import AuthModel from "./components/auth/AuthModel";
import almaLogo from "./assets/alma.jpg";
import "./LandingPage.css";

const features = [
  { icon: Activity, title: "Health", description: "Keep your readings and trends together." },
  { icon: Utensils, title: "Nutrition", description: "Explore meals shaped around your preferences." },
  { icon: Dumbbell, title: "Movement", description: "Review exercise ideas at your own pace." },
  { icon: Brain, title: "Reflection", description: "Record a private daily journal entry." },
];

export default function LandingPage() {
  const [isAuthOpen, setIsAuthOpen] = useState(false);

  return (
    <main className="landing-page">
      <div className="landing-glow landing-glow-one" aria-hidden="true" />
      <div className="landing-glow landing-glow-two" aria-hidden="true" />

      <header className="landing-header">
        <a className="landing-brand" href="/" aria-label="Alma home">
          <img className="landing-brand-logo" src={almaLogo} alt="" />
          <span>Alma</span>
        </a>
      </header>

      <section className="landing-hero" aria-labelledby="landing-title">
        <div className="landing-copy">
          <p className="landing-eyebrow">Everyday wellness, made personal</p>
          <h1 id="landing-title">
            A little more clarity
            <span>for your wellbeing.</span>
          </h1>
          <p className="landing-description">
            Keep health readings, meal plans, movement, and daily reflections in one calm,
            personal space.
          </p>
          <button className="landing-primary" onClick={() => setIsAuthOpen(true)}>
            Sign in or create an account
            <span aria-hidden="true">→</span>
          </button>
          <p className="landing-note">Your wellness companion, on your terms.</p>
        </div>

        <aside className="landing-feature-panel" aria-label="Alma features">
          <div className="landing-panel-heading">
            <span className="landing-panel-dot" aria-hidden="true" />
            <div>
              <p className="landing-panel-label">Your wellness space</p>
              <h2>What matters to you, together.</h2>
            </div>
          </div>
          <ul className="landing-feature-list">
            {features.map(({ icon: Icon, title, description }) => (
              <li className="landing-feature" key={title}>
                <span className="landing-feature-icon"><Icon size={18} strokeWidth={1.8} /></span>
                <span className="landing-feature-copy">
                  <strong>{title}</strong>
                  <span>{description}</span>
                </span>
              </li>
            ))}
          </ul>
        </aside>
      </section>

      <footer className="landing-footer">
        Alma supports everyday wellbeing; it does not replace professional medical care.
      </footer>

      <AuthModel
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        setIsAuthenticated={() => {}}
      />
    </main>
  );
}

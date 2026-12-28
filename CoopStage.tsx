import React from "react";
import "./coop-flagship.css";

export interface DeptTerminal {
  id: string;
  name: string;
  route: string;
  accent: string;
  summary: string;
}

interface CoopStageProps {
  departments: DeptTerminal[];
  preservedLinks: { label: string; route: string }[];
  onOpenInternalBuddy?: () => void;
  children?: React.ReactNode;
}

export const CoopStage: React.FC<CoopStageProps> = ({
  departments,
  preservedLinks,
  onOpenInternalBuddy,
  children,
}) => {
  return (
    <div className="coop-stage">
      <header className="coop-hero-band">
        <div>
          <p className="text-xs uppercase tracking-[0.28em] text-sky-300">COOP Global Platform</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-tight md:text-6xl">
            Every department. Full-bleed. Built to enter.
          </h1>
          <p className="mt-4 max-w-2xl text-slate-300">
            Unified access to studios, streaming, live TV, travel boards, games, phone services,
            business tools, and preserved learning modules.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {preservedLinks.slice(0, 4).map((item) => (
            <a
              key={item.route}
              href={item.route}
              className="rounded-2xl border border-slate-700/70 bg-slate-900/70 p-4 hover:border-sky-400"
            >
              <span className="block text-sm font-medium text-white">{item.label}</span>
              <span className="mt-1 block text-xs text-slate-400">Preserve &amp; Launch →</span>
            </a>
          ))}
        </div>
      </header>

      <div className="coop-grid-shell">
        <aside className="coop-rail" aria-label="Left Platform Index">
          <div className="text-xs font-semibold uppercase tracking-widest text-slate-400">
            Terminals
          </div>
          {departments.map((d) => (
            <a key={d.id} href={d.route} className="text-sm text-slate-200 hover:text-white">
              {d.name}
            </a>
          ))}
        </aside>

        <main className="min-w-0">
          {children}
          <section className="coop-dept-wall" aria-label="Department Terminals">
            {departments.map((d) => (
              <a
                key={d.id}
                href={d.route}
                className="coop-dept-card"
                style={{ "--coop-dept-accent": d.accent } as React.CSSProperties}
              >
                <h2 className="text-lg font-semibold text-white">{d.name}</h2>
                <p className="mt-2 text-sm text-slate-300">{d.summary}</p>
              </a>
            ))}
          </section>
        </main>

        <aside className="coop-rail" aria-label="Right Learning & Ops Rail">
          <div className="text-xs font-semibold uppercase tracking-widest text-slate-400">
            Learning &amp; Tools
          </div>
          {preservedLinks.map((item) => (
            <a key={item.route} href={item.route} className="text-sm text-slate-200 hover:text-white">
              {item.label}
            </a>
          ))}
          {onOpenInternalBuddy && (
            <button
              type="button"
              onClick={onOpenInternalBuddy}
              className="mt-2 rounded-xl border border-slate-600 px-3 py-2 text-xs text-slate-200 hover:border-sky-400"
            >
              Internal Coord: Super Buddy 71
            </button>
          )}
        </aside>
      </div>
    </div>
  );
};

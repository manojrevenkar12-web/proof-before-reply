import { motion } from "motion/react";
import { useState } from "react";
import type { Results } from "../../shared/data";
import { weekOf } from "../../shared/data";
import { num, pct } from "../../shared/format";
import { Section, Segmented } from "../../shared/ui";
import "./weeks.css";

const SHOWN = [
  { id: "platform", label: "Platform" },
  { id: "platform_with_shadow", label: "Platform with a shadow period" },
  { id: "tenant_aware_bot", label: "Tenant-aware bot" },
  { id: "people_only", label: "Support team only" },
];

export function Weeks({ r }: { r: Results }) {
  const [design, setDesign] = useState(r.lead);
  const second = Object.entries(r.clients).find(([, c]) => c.from > 0);
  return (
    <Section id="weeks" title="Week by week, and the second client"
      lede={second ? `Lohnwerk joins in week ${second[1].from + 1}. On the shared platform its tickets are answered from the first day; a shadow period holds each task type back until enough drafts have been checked.` : undefined}>
      <Segmented label="Design" value={design} options={SHOWN.filter((s) => r.weekly[0]?.[s.id]).map((s) => ({ id: s.id, label: s.label }))} onChange={setDesign} />
      <div className="weeks" role="list" aria-label="Share answered by the agent and wrong replies, per week">
        {r.weekly.map((row) => {
          const w = weekOf(row, design);
          const joins = second && row.week === second[1].from;
          return (
            <div key={row.week} role="listitem" className={`week${joins ? " joins" : ""}`}
              aria-label={`Week ${row.week + 1}: ${pct(w.auto, 0)} answered by the agent, ${w.wrong} wrong replies, ${num(w.staff_min, 2)} staff minutes per ticket`}>
              <div className="week-col" title={`${pct(w.auto, 0)} answered by the agent`}>
                <motion.span className="week-fill" initial={false} animate={{ height: `${100 * w.auto}%` }} transition={{ duration: 0.26, ease: [0.4, 0, 0.2, 1] }} />
              </div>
              <span className="week-auto">{pct(w.auto, 0)}</span>
              <span className={`week-wrong${w.wrong > 0 ? " some" : ""}`}>{w.wrong} wrong</span>
              <span className="week-n">week {row.week + 1}{joins ? ", Lohnwerk joins" : ""}</span>
            </div>
          );
        })}
      </div>
      <p className="weeks-key">Column height: share of tickets answered by the agent. Below it: wrong replies sent that week.</p>
    </Section>
  );
}

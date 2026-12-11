import { motion } from "motion/react";
import { useState } from "react";
import type { Design, Results } from "../../shared/data";
import { eur, num, pct } from "../../shared/format";
import { Section, Segmented } from "../../shared/ui";
import "./designs.css";

type Measure = "wrong" | "staff" | "cost" | "correct";
const MEASURES: { id: Measure; label: string; value: (d: Design) => number; fmt: (v: number) => string; note: string }[] = [
  { id: "wrong", label: "Wrong replies sent", value: (d) => d.wrong_sent, fmt: (v) => num(v), note: "answers that reached a customer and were wrong for their installation" },
  { id: "staff", label: "Staff minutes per ticket", value: (d) => d.staff_min, fmt: (v) => num(v, 2), note: "time a support agent spent, including hand-offs and engineering escalations" },
  { id: "cost", label: "Cost per ticket", value: (d) => d.cost.total, fmt: (v) => eur(v), note: "staff at €48 an hour, model tokens, and €60 per wrong reply (€150 for e-invoicing, DATEV, payroll or ELSTER)" },
  { id: "correct", label: "Correct", value: (d) => d.correct, fmt: (v) => pct(v), note: "the reply replays to the right outcome on the real tenant, or a person handled it" },
];

const tone = (d: Design, lead: string) => (d.id === lead ? "lead" : d.id === "people_only" ? "people" : "other");

export function Designs({ r }: { r: Results }) {
  const [measure, setMeasure] = useState<Measure>("wrong");
  const [open, setOpen] = useState<string>(r.lead);
  const m = MEASURES.find((x) => x.id === measure)!;
  const max = Math.max(...r.designs.map(m.value)) * 1.08 || 1;
  const sel = r.designs.find((d) => d.id === open);
  return (
    <Section id="designs" title="Nine designs, the same tickets"
      lede="Every design meets the same tickets, the same tenants and the same model slips. The ablations remove one part of the platform at a time.">
      <Segmented label="Measure" value={measure} options={MEASURES.map((x) => ({ id: x.id, label: x.label }))} onChange={setMeasure} />
      <p className="measure-note">{m.label}: {m.note}.</p>
      <ul className="bars" aria-label={`${m.label} by design`}>
        {r.designs.map((d) => {
          const v = m.value(d);
          return (
            <li key={d.id}>
              <button className={`bar-row ${tone(d, r.lead)}`} aria-pressed={open === d.id} onClick={() => setOpen(d.id)}>
                <span className="bar-label">{d.label}</span>
                <span className="bar-track">
                  <motion.span className="bar-fill" initial={false} animate={{ width: `${(100 * v) / max}%` }} transition={{ duration: 0.26, ease: [0.4, 0, 0.2, 1] }} />
                </span>
                <span className="bar-value">{m.fmt(v)}</span>
              </button>
            </li>
          );
        })}
      </ul>
      {sel && (
        <div className="design-note" aria-live="polite">
          <p><strong>{sel.label}</strong>: {sel.note}</p>
          <dl>
            <div><dt>Answered by the agent</dt><dd>{pct(sel.auto_share)}</dd></div>
            <div><dt>Handed to a person</dt><dd>{num(sel.handoffs)}</dd></div>
            <div><dt>Wrong replies on e-invoicing, DATEV, payroll or ELSTER</dt><dd>{num(sel.wrong_legal)}</dd></div>
            <div><dt>Sent only after a repair</dt><dd>{num(sel.repaired)}</dd></div>
            <div><dt>Cost per ticket: staff, model, wrong replies</dt><dd>{eur(sel.cost.staff)}, {eur(sel.cost.model, 4)}, {eur(sel.cost.wrong)}</dd></div>
          </dl>
        </div>
      )}
    </Section>
  );
}

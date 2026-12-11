import { motion, useReducedMotion } from "motion/react";
import type { Run, Step, TraceStep } from "../../shared/data";
import "./proof.css";

type Entry = { key: string; tone: "read" | "draft" | "pass" | "fail" | "sent" | "handoff"; title: string; detail?: string; steps?: Step[] };

const actionLabel: Record<string, string> = { procedure: "a how-to", route: "a hand-over", statement: "a question of fact", known_issue: "a known issue" };

export function stepText(s: Step): { verb: string; what: string } {
  if (s.op === "open") return { verb: "Open", what: s.path };
  if (s.op === "set") return { verb: "Set", what: `${s.record ? `${s.record}: ` : ""}${s.field} = ${s.value}` };
  return { verb: "Run", what: s.action };
}

export function entries(run: Run, tenant: string): Entry[] {
  const out: Entry[] = [];
  let drafts = 0;
  run.trace.forEach((t: TraceStep, i) => {
    const o = (t.out ?? {}) as Record<string, unknown>;
    if (t.step === "triage") out.push({ key: `${i}`, tone: "read", title: `Read as ${actionLabel[String(o.kind)] ?? String(o.kind)}`, detail: `task type ${String(o.family)}` });
    else if (t.step === "draft" && Array.isArray(o.needs)) out.push({ key: `${i}`, tone: "read", title: "Looked up in the help centre", detail: (o.needs as string[]).join(", ") });
    else if (t.step === "draft" || t.step === "repair") {
      drafts += 1;
      const kind = String(o.kind);
      const title = drafts === 1 ? "Drafted" : `Repaired from the replay (round ${drafts - 1})`;
      if (kind === "procedure") out.push({ key: `${i}`, tone: "draft", title, steps: o.steps as Step[] });
      else if (kind === "route") out.push({ key: `${i}`, tone: "draft", title, detail: `Hand to ${String(o.queue)}: ${String(o.reply ?? "")}` });
      else out.push({ key: `${i}`, tone: "draft", title, detail: String(o.reply ?? "") });
    } else if (t.step === "check") {
      if (t.unchecked && t.ok && hasSteps(run, i)) out.push({ key: `${i}`, tone: "read", title: "Not replayed", detail: "this design sends what it drafts" });
      else if (t.unchecked && t.ok) out.push({ key: `${i}`, tone: "read", title: "Nothing to replay", detail: "a hand-over is sent as drafted" });
      else if (t.ok && t.code === "CHECK") out.push({ key: `${i}`, tone: "pass", title: "Checked by a tool", detail: "the statement matches the tenant, the capability table or the known-issue list" });
      else if (t.ok) out.push({ key: `${i}`, tone: "pass", title: `Replayed in a copy of ${tenant}: it works` });
      else out.push({ key: `${i}`, tone: "fail", title: `Replay stopped: ${t.code}`, detail: t.error?.replace(/^[A-Z]+-[A-Z0-9]+: /, "") });
    }
  });
  if (run.status === "replied") out.push({ key: "end", tone: "sent", title: "Reply sent to the customer", detail: run.answer.reply });
  else out.push({ key: "end", tone: "handoff", title: "Handed to a person", detail: "with the draft and the failed replay attached" });
  return out;
}

function hasSteps(run: Run, checkIndex: number) {
  const prev = run.trace[checkIndex - 1];
  return Boolean(prev && Array.isArray((prev.out as Record<string, unknown> | undefined)?.steps));
}

export function ProofLog({ run, tenant, play = false, label }: { run: Run; tenant: string; play?: boolean; label: string }) {
  const reduce = useReducedMotion();
  const animate = play && !reduce;
  const list = entries(run, tenant);
  return (
    <motion.ol className="proof" aria-label={label} initial={animate ? "hidden" : false} animate="shown"
      variants={{ shown: { transition: { staggerChildren: 0.42, delayChildren: 0.3 } } }}>
      {list.map((e) => (
        <motion.li key={e.key} className={`proof-entry tone-${e.tone}`}
          variants={{ hidden: { opacity: 0, x: -12 }, shown: { opacity: 1, x: 0, transition: { duration: 0.32, ease: [0.2, 0, 0, 1] } } }}>
          <p className="proof-title">{e.title}</p>
          {e.detail && <p className="proof-detail">{e.detail}</p>}
          {e.steps && (
            <ul className="proof-steps">
              {e.steps.map((s, k) => {
                const { verb, what } = stepText(s);
                return <li key={k}><span className="verb">{verb}</span> <span className="mono">{what}</span></li>;
              })}
            </ul>
          )}
        </motion.li>
      ))}
    </motion.ol>
  );
}

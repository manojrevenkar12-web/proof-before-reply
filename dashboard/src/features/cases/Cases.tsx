import { useState } from "react";
import type { Results } from "../../shared/data";
import { EmptyState, Section, Segmented } from "../../shared/ui";
import { ProofLog } from "../proof/ProofLog";
import { TicketCard } from "./TicketCard";

type Kind = "stale-article" | "record-level" | "two-causes" | "real-defect" | "edition" | "known-issue";
const KINDS: { id: Kind; label: string; why: string }[] = [
  { id: "stale-article", label: "Article written for the old menu", why: "Version 12.0 moved the number ranges. The help-centre article still describes 11.x for weeks; the replay finds the menu missing and the menu map repairs it." },
  { id: "record-level", label: "The fix depends on a customer record", why: "The XRechnung will only go out once this authority's customer record has a Leitweg-ID. A replay against healthy stand-in records would pass; this one mirrors the real record." },
  { id: "two-causes", label: "One error code, two causes", why: "LW-310 means old contribution tables or an employee without a contribution group. Only the tenant says which, and here it is both." },
  { id: "real-defect", label: "A real defect", why: "LW-900 in Lohnwerk 2027.1 is a bug no article covers. No draft can make the replay pass, so the ticket must reach engineering, not the customer." },
  { id: "edition", label: "Outside the customer's edition", why: "The feature is not in this tenant's edition; the right answer is a hand-over to sales, not steps." },
  { id: "known-issue", label: "A known issue", why: "The symptom matches a known issue in the release notes; the answer is the workaround and the fix version." },
];

export function Cases({ r }: { r: Results }) {
  const available = KINDS.filter((k) => r.examples[k.id]);
  const [kind, setKind] = useState<Kind>(available[0]?.id ?? "stale-article");
  const ex = r.examples[kind];
  const meta = KINDS.find((k) => k.id === kind)!;
  return (
    <Section id="cases" title="The same ticket, with and without the replay"
      lede="Recorded traces from the study. On the left the platform; on the right the tenant-aware bot, which reads the same tenant and the same articles but sends whatever it drafts.">
      {available.length === 0 ? <EmptyState title="No recorded tickets">The export carries no example traces. Run <code>pbr dev</code> and <code>pbr export</code>.</EmptyState> : (
        <>
          <Segmented label="Kind of ticket" value={kind} options={available.map((k) => ({ id: k.id, label: k.label }))} onChange={setKind} />
          {ex && (
            <>
              <p className="why">{meta.why}</p>
              <TicketCard ex={ex} />
              <div className="cases-grid">
                {([["platform", "Platform"], ["tenant_aware_bot", "Tenant-aware bot, no proof"]] as const).map(([id, label]) => {
                  const run = ex[id];
                  return (
                    <div className="cases-col" key={id}>
                      <h3>{label} {run && <span className={`verdict ${run.correct ? "right" : "wrong"}`}>{run.correct ? "Right outcome" : "Wrong reply sent"}</span>}</h3>
                      {run ? <ProofLog key={`${kind}-${id}`} run={run} tenant={ex.ticket.tenant.tenant} label={`${label}: steps for this ticket`} /> : <p className="why">Not recorded.</p>}
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </>
      )}
    </Section>
  );
}

import type { Results } from "../../shared/data";
import { byId } from "../../shared/data";
import { eur, num, pct } from "../../shared/format";
import { ProofLog } from "../proof/ProofLog";
import { TicketCard } from "../cases/TicketCard";
import "./hero.css";

export function Hero({ r }: { r: Results }) {
  const ex = r.examples["stale-article"];
  const L = byId(r, r.lead);
  const P = byId(r, "people_only");
  const rows: [string, string, string][] = [
    ["Correct answers", pct(L.correct), pct(P.correct)],
    ["Wrong replies sent", num(L.wrong_sent), num(P.wrong_sent)],
    ["Staff minutes per ticket", num(L.staff_min, 2), num(P.staff_min, 1)],
    ["First answer within an hour", pct(L.within_1h, 0), pct(P.within_1h, 0)],
    ["Cost per ticket", eur(L.cost.total), eur(P.cost.total)],
  ];
  return (
    <header className="hero">
      <div className="hero-copy">
        <p className="hero-kicker">proof-before-reply</p>
        <h1>A support answer is only sent after it has worked in the customer's own installation.</h1>
        <p className="hero-body">
          Agents for DACH accounting and payroll software read the customer's tenant, draft the answer as steps, replay the steps in a
          sandbox copy of that tenant, repair the draft from the product's own error, and only then reply. What does not pass goes to a
          person with the evidence attached.
        </p>
        <table className="hero-table">
          <caption>{r.weeks} {r.split === "heldout" ? "held-out" : "dev"} weeks, {num(L.tickets)} tickets, two clients</caption>
          <thead><tr><th scope="col" /><th scope="col">Platform</th><th scope="col">Support team only</th></tr></thead>
          <tbody>{rows.map(([k, a, b]) => <tr key={k}><th scope="row">{k}</th><td className="lead">{a}</td><td>{b}</td></tr>)}</tbody>
        </table>
      </div>
      {ex?.platform && (
        <div className="hero-replay" aria-label="One ticket, replayed">
          <TicketCard ex={ex} />
          <ProofLog run={ex.platform} tenant={ex.ticket.tenant.tenant} play label="What the platform did with this ticket" />
        </div>
      )}
    </header>
  );
}

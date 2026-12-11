import type { Results } from "../../shared/data";
import { eur, num, pct } from "../../shared/format";
import { EmptyState, Section } from "../../shared/ui";
import "./gate.css";

export function Gate({ r }: { r: Results }) {
  const d = r.derived;
  return (
    <Section id="gate" title="A cheaper model, judged in euros"
      lede={`A cheaper model arrives halfway through. Switched on everywhere it saves ${eur(d.saving_ungated_model_eur, 4)} a ticket and sends ${num(d.extra_wrong_ungated_model)} more wrong replies. The gate replays each task type's resolved tickets with both models and takes the cheaper one only where the saving covers the worst plausible extra wrong replies. It accepted ${d.gate_accepted} of ${d.gate_task_types}.`}>
      {r.gate.length === 0 ? <EmptyState title="No gate decisions">This run had no model change.</EmptyState> : (
        <div className="gate-wrap">
          <table className="gate">
            <thead><tr><th scope="col">Task type</th><th scope="col">Eval cases</th><th scope="col">Wrong rate, now → cheaper</th><th scope="col">Saving per ticket</th><th scope="col">Risk per ticket</th><th scope="col">Decision</th></tr></thead>
            <tbody>
              {r.gate.map((g) => (
                <tr key={g.slice}>
                  <th scope="row" className="mono">{g.slice}</th>
                  <td>{g.n}</td>
                  <td>{pct(g.incumbent.wrong, 0)} → <span className={g.candidate.wrong > g.incumbent.wrong ? "worse" : ""}>{pct(g.candidate.wrong, 0)}</span></td>
                  <td>{eur(g.saving_eur, 4)}</td>
                  <td>{eur(g.risk_eur)}</td>
                  <td className={g.accept ? "take" : "keep"}>{g.accept ? "Take the cheaper model" : "Keep the current model"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Section>
  );
}

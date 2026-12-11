import type { Results } from "../../shared/data";
import { Section } from "../../shared/ui";
import "./claims.css";

export function Claims({ r }: { r: Results }) {
  return (
    <Section id="claims" title={`Claims written before the ${r.split === "heldout" ? "held-out run" : "held-out run (not run yet)"}: ${r.held} of ${r.total} hold`}
      lede="Each claim was locked by hash before the held-out weeks were run once. A claim that fails stays here as failed.">
      <ul className="claims">
        {r.claims.map((c) => (
          <li key={c.id} className={c.holds ? "holds" : "fails"}>
            <span className="claim-mark">{c.holds ? "Holds" : "Fails"}</span>
            <span><span className="mono claim-id">{c.id}</span> {c.text}</span>
          </li>
        ))}
      </ul>
    </Section>
  );
}

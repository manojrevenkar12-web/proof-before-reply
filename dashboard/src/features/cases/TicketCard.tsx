import type { Example } from "../../shared/data";
import "./cases.css";

const product: Record<string, string> = { kontora: "Kontora (accounting)", lohnwerk: "Lohnwerk (payroll)" };

export function TicketCard({ ex }: { ex: Example }) {
  const t = ex.ticket.tenant;
  return (
    <figure className="ticket">
      <blockquote lang={ex.ticket.lang}>{ex.ticket.text}</blockquote>
      <figcaption>
        <span>{t.company}</span>
        <span>{product[t.product] ?? t.product} {t.version}, {t.edition}</span>
        <span>modules: {t.modules.join(", ") || "none"}</span>
      </figcaption>
    </figure>
  );
}

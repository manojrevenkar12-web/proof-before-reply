import type { Results } from "./shared/data";
import { useJson } from "./shared/data";
import { EmptyState, ErrorState, Skeleton } from "./shared/ui";
import { Hero } from "./features/hero/Hero";
import { Designs } from "./features/designs/Designs";
import { Cases } from "./features/cases/Cases";
import { Weeks } from "./features/weeks/Weeks";
import { Gate } from "./features/gate/Gate";
import { Claims } from "./features/claims/Claims";
import "./app.css";

export function App() {
  const load = useJson<Results>("./data/results.json", (d) => !d.designs?.length);
  if (load.state === "loading") return <Skeleton label="Loading the study results" />;
  if (load.state === "error") return <ErrorState message={load.message} onRetry={load.retry} />;
  if (load.state === "empty") return <EmptyState title="No results yet">Run <code>pbr dev</code> and <code>pbr export</code> to write the study results, then reload.</EmptyState>;
  const r = load.data;
  return (
    <main>
      <Hero r={r} />
      <Designs r={r} />
      <Cases r={r} />
      <Weeks r={r} />
      <Gate r={r} />
      <Claims r={r} />
      <footer className="foot">
        Simulated products, tenants, tickets, people and models; real retrieval, replay, repair, gates and pipeline code.
        Numbers come from <code>results/{r.split}.json</code> through <code>pbr export</code>.
      </footer>
    </main>
  );
}

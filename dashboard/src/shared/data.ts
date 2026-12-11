import { useCallback, useEffect, useState } from "react";

/* Shapes of public/data/results.json as `pbr export` writes it. Only the fields the dashboard reads. */
export interface Design {
  id: string; label: string; note: string; tickets: number; correct: number; wrong_sent: number; wrong_legal: number; wrong_by_agent: number;
  auto_share: number; handoffs: number; staff_min: number; staff_hours: number; within_1h: number; model_eur: number; cached_share: number;
  repaired: number; proof_caught: number; client2_first4_auto: number; cost: { staff: number; model: number; wrong: number; total: number };
}
export interface WeekStats { n: number; auto: number; correct: number; wrong: number; staff_min: number }
export interface WeekRow { week: number; [design: string]: number | WeekStats }
export interface Family { family: string; n: number; auto: number; correct: number; wrong: number }
export interface GateRow { slice: string; n: number; incumbent: { wrong: number; reply: number }; candidate: { wrong: number; reply: number }; saving_eur: number; risk_eur: number; accept: boolean }
export type Step = { op: "open"; path: string } | { op: "set"; field: string; value: string; record?: string } | { op: "run"; action: string; args?: Record<string, unknown> };
export interface Answer { kind: string; reply?: string; steps?: Step[]; queue?: string; issue?: string }
export interface TraceStep { step: string; model?: string; prompt?: string; out?: Record<string, unknown>; ok?: boolean; code?: string; error?: string; unchecked?: boolean }
export interface Run { status: "replied" | "handed_off"; correct: boolean; repairs: number; why: string; eur: number; answer: Answer; trace: TraceStep[] }
export interface Tenant { tenant: string; company: string; product: string; version: string; edition: string; modules: string[]; settings: Record<string, unknown> }
export interface Example { id: string; ticket: { product: string; family: string; week: number; lang: string; text: string; kind: string; tenant: Tenant }; platform?: Run; tenant_aware_bot?: Run }
export interface Claim { id: string; text: string; holds: boolean }
export interface Results {
  split: string; weeks: number; lead: string; clients: Record<string, { from: number; perWeek: number }>;
  designs: Design[]; weekly: WeekRow[]; families: Family[]; gate: GateRow[]; examples: Record<string, Example>;
  claims: Claim[]; held: number; total: number;
  derived: { staff_cut_vs_people: number; cost_cut_vs_people: number; wrong_ratio_without_proof: number; wrong_ratio_without_records: number;
    handoff_ratio_without_repair: number; extra_wrong_ungated_model: number; saving_ungated_model_eur: number; gate_accepted: number; gate_task_types: number };
}

export type Load<T> = { state: "loading" } | { state: "error"; message: string } | { state: "empty" } | { state: "ready"; data: T };

export function useJson<T>(path: string, isEmpty: (d: T) => boolean = () => false): Load<T> & { retry: () => void } {
  const [load, setLoad] = useState<Load<T>>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);
  const retry = useCallback(() => setAttempt((a) => a + 1), []);
  useEffect(() => {
    let live = true;
    setLoad({ state: "loading" });
    fetch(path)
      .then(async (r) => {
        if (r.status === 404) { if (live) setLoad({ state: "empty" }); return; }
        if (!r.ok) throw new Error(`${path} answered HTTP ${r.status}`);
        const data = (await r.json()) as T;
        if (live) setLoad(isEmpty(data) ? { state: "empty" } : { state: "ready", data });
      })
      .catch((e: Error) => { if (live) setLoad({ state: "error", message: e.message }); });
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, attempt]);
  return { ...load, retry } as Load<T> & { retry: () => void };
}

export const weekOf = (row: WeekRow, design: string) => row[design] as WeekStats;
export const byId = (r: Results, id: string) => r.designs.find((d) => d.id === id)!;

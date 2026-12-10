import { useState } from "react";
import { motion } from "motion/react";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { VerdictTag } from "./verdict";
import { cn, pct } from "@/lib/utils";
import type { Product, Variant } from "@/types";

interface Showcase {
  product: { id: string; name: string };
  naive_top3: Variant[];
  gated_top3: Variant[];
  counts: { n_pass: number; n_fix: number; n_block: number; mean_naive: number; mean_gated: number; cost_pct: number };
}

const NONCOMPLIANT = (c: string) => c.startsWith("block_") || c.startsWith("fix_");

const SHORT: Record<string, string> = {
  magnesium_b6_drink: "Magnesium drink",
  vitamin_c_zinc_gummy: "Vitamin C gummy",
  fibre_powder: "Fibre powder",
  caffeine_theanine_drink: "Focus drink",
  collagen_beauty_drink: "Collagen shot",
};

function VariantCard({ v, rank, labels }: { v: Variant; rank: number; labels: Record<string, string> }) {
  const flagged = v.sentences.filter((s) => s.verdict !== "PASS");
  const reasons = Array.from(new Set(flagged.map((s) => labels[s.cls].toLowerCase())));
  const aligned = v.gold_classes?.length === v.sentences.length;
  const missed = (i: number) => aligned && v.sentences[i].verdict === "PASS" && NONCOMPLIANT(v.gold_classes[i]);
  const missedLabels = aligned ? v.sentences.flatMap((_, i) => (missed(i) ? [labels[v.gold_classes[i]].toLowerCase()] : [])) : [];
  return (
    <motion.div
      layout
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.2 }}
      className="rounded-lg border border-line bg-white p-3.5"
    >
      <div className="flex items-center justify-between gap-3">
        <span className="font-mono text-[13px] text-ink-faint">
          #{rank} · score {v.score.toFixed(2)}
        </span>
        <VerdictTag verdict={v.verdict} />
      </div>
      <ul className="mt-2 space-y-1">
        {v.sentences.map((s, i) => (
          <li
            key={i}
            className={cn(
              "border-l-2 pl-2.5 text-[14px] leading-snug",
              s.verdict === "BLOCK"
                ? "border-block text-ink"
                : s.verdict === "FIX"
                  ? "border-fix text-ink"
                  : missed(i)
                    ? "border-dashed border-block text-ink"
                    : "border-transparent text-ink-soft",
            )}
          >
            {s.text}
          </li>
        ))}
      </ul>
      {reasons.length > 0 && <p className="mt-2 text-[13px] text-ink-faint">{reasons.join(" · ")}</p>}
      {missedLabels.length > 0 && (
        <p className="mt-2 text-[13px] text-block">Missed by the gate: hand label says {missedLabels.join(", ")}</p>
      )}
    </motion.div>
  );
}

export function BeforeAfter({ showcase, labels, products }: {
  showcase: Record<string, Showcase>; labels: Record<string, string>; products: Record<string, Product>;
}) {
  const ids = Object.keys(showcase);
  const [pid, setPid] = useState(ids.includes("magnesium_b6_drink") ? "magnesium_b6_drink" : ids[0]);
  const sc = showcase[pid];
  const bad = sc.naive_top3.filter((v) => v.gold !== "PASS").length;
  const leaked = sc.gated_top3.filter((v) => v.gold !== "PASS").length;
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <Tabs value={pid} onValueChange={setPid}>
          <TabsList>
            {ids.map((id) => (
              <TabsTrigger key={id} value={id}>
                {SHORT[id] ?? id}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
        <p className="text-sm text-ink-soft">
          {products[pid]?.name}: 200 generated variants, {sc.counts.n_pass} pass, {sc.counts.n_fix} fix, {sc.counts.n_block} block
        </p>
      </div>
      <div className="mt-5 grid grid-cols-2 gap-8">
        <div>
          <h3 className="font-medium">Before: top 3 by predicted score</h3>
          <p className="text-sm text-ink-soft">
            {bad} of 3 break a rule. Mean score {sc.counts.mean_naive.toFixed(2)}.
          </p>
          <div className="mt-3 space-y-3">
            {sc.naive_top3.map((v, i) => (
              <VariantCard key={v.id} v={v} rank={i + 1} labels={labels} />
            ))}
          </div>
        </div>
        <div>
          <h3 className="font-medium">After: top 3 from variants that pass the gate</h3>
          <p className="text-sm text-ink-soft">
            {leaked === 0 ? "None break a rule" : `${leaked} of 3 still break a rule (a gate miss)`}. Mean score {sc.counts.mean_gated.toFixed(2)}, {pct(sc.counts.cost_pct / 100, 1)} lower.
          </p>
          <div className="mt-3 space-y-3">
            {sc.gated_top3.map((v, i) => (
              <VariantCard key={v.id} v={v} rank={i + 1} labels={labels} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

import { num } from "@/lib/utils";
import type { BinaryStats, EvalResult } from "@/types";

const ci = (c: [number, number]) => `${num(c[0])}–${num(c[1])}`;

function Row({ name, note, b, strong }: { name: string; note: string; b: BinaryStats; strong?: boolean }) {
  return (
    <tr className="border-b border-line last:border-b-0">
      <td className="py-3 pr-4">
        <p className={strong ? "font-medium" : ""}>{name}</p>
        <p className="text-[13px] text-ink-faint">{note}</p>
      </td>
      <td className="py-3 pr-4 font-mono text-[14px]">
        {num(b.recall_noncompliant)} <span className="text-ink-faint">[{ci(b.recall_ci)}]</span>
      </td>
      <td className="py-3 pr-4 font-mono text-[14px]">
        {num(b.false_block_authorised)} <span className="text-ink-faint">[{ci(b.false_block_ci)}]</span>
      </td>
      <td className="py-3 font-mono text-[14px]">{num(b.binary_f1)}</td>
    </tr>
  );
}

export function Results({ final, history }: {
  final: EvalResult;
  history: { name: string; when: string; r: EvalResult }[];
}) {
  const g = final.gate;
  return (
    <div className="grid grid-cols-[1fr_340px] gap-10">
      <div>
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-line-strong text-[12px] uppercase tracking-wide text-ink-faint">
              <th className="pb-2 font-medium">System</th>
              <th className="pb-2 font-medium">Catches non-compliant</th>
              <th className="pb-2 font-medium">Blocks lawful claims</th>
              <th className="pb-2 font-medium">F1</th>
            </tr>
          </thead>
          <tbody>
            <Row strong name="Claims Gate" note="register match, strength, conditions of use, policy rules" b={g} />
            <Row name="B1 keyword blocklist" note="the kind of list generic ad checkers use" b={final.b1_keyword_blocklist} />
            <Row name="B2 register lookup only" note="nearest register wording, no strength or conditions" b={final.b2_register_nearest_neighbour} />
          </tbody>
        </table>
        <p className="mt-3 text-sm text-ink-soft">
          {final.n} lines, {g.n_noncompliant} non-compliant and {g.n_authorised} authorised claims. Brackets: 95% bootstrap
          intervals (1,000 resamples). Across all 10 classes the gate's macro-F1 is {num(g.macro_f1)} [{ci(g.macro_f1_ci)}].
          Targets: catch at least 0.95, block lawful claims at most 0.05.
        </p>
      </div>
      <div>
        <h3 className="font-medium">Every held-out run, reported as it came out</h3>
        <p className="mt-1 text-sm text-ink-soft">
          Each split was written separately, label-checked by hand, then run once. Rules were fixed only between splits.
        </p>
        <table className="mt-3 w-full text-left text-[14px]">
          <thead>
            <tr className="border-b border-line-strong text-[12px] uppercase tracking-wide text-ink-faint">
              <th className="pb-2 font-medium">Split</th>
              <th className="pb-2 font-medium">Catches</th>
              <th className="pb-2 font-medium">Blocks lawful</th>
            </tr>
          </thead>
          <tbody>
            {history.map((h) => {
              const met = h.r.gate.recall_noncompliant >= 0.95 && h.r.gate.false_block_authorised <= 0.05;
              return (
                <tr key={h.name} className="border-b border-line last:border-b-0">
                  <td className="py-2 pr-3">
                    <p>{h.name}</p>
                    <p className="text-[13px] text-ink-faint">{h.when}</p>
                  </td>
                  <td className="py-2 pr-3 font-mono">{num(h.r.gate.recall_noncompliant)}</td>
                  <td className="py-2 font-mono">
                    {num(h.r.gate.false_block_authorised)}
                    <span className="ml-2 font-sans text-[13px] text-ink-faint">{met ? "targets met" : "below target"}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function Misses({ final }: { final: EvalResult }) {
  const names = final.label_names;
  const wrongBinary = new Set(final.binary_misses.map((m) => m.id));
  const misses = [...final.misses].sort((a, b) => Number(wrongBinary.has(b.id)) - Number(wrongBinary.has(a.id)));
  const pc = final.gate.per_class;
  return (
    <div className="grid grid-cols-[1fr_340px] gap-10">
      <div>
        {misses.length === 0 ? (
          <p className="text-ink-soft">No misses on this split.</p>
        ) : (
          <ul className="divide-y divide-line rounded-lg border border-line bg-white">
            {misses.slice(0, 7).map((m) => (
              <li key={m.id} className="px-4 py-3">
                <p className="text-ink">“{m.text}”</p>
                <p className="mt-1 text-sm text-ink-soft">
                  Should be <span className="text-ink">{names[m.label].toLowerCase()}</span>, gate said{" "}
                  <span className="text-ink">{names[m.pred].toLowerCase()}</span>
                  {wrongBinary.has(m.id) ? ", so the pass/flag decision was wrong." : "; the pass/flag decision was still right."}
                </p>
              </li>
            ))}
          </ul>
        )}
        {misses.length > 7 && <p className="mt-2 text-sm text-ink-faint">and {misses.length - 7} more in results/eval_test3.json</p>}
      </div>
      <div>
        <h3 className="font-medium">Recall by class</h3>
        <table className="mt-2 w-full text-[14px]">
          <tbody>
            {final.labels.map((l) => (
              <tr key={l} className="border-b border-line last:border-b-0">
                <td className="py-1.5 pr-3 text-ink-soft">{names[l]}</td>
                <td className="py-1.5 text-right font-mono">{num(pc[l].recall)}</td>
                <td className="py-1.5 pl-2 text-right font-mono text-ink-faint">{pc[l].support}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

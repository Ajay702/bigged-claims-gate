import { ArrowRight } from "lucide-react";

const steps = [
  { t: "Creative generation", d: "Many variants per angle, from Bigged's existing generator." },
  { t: "Claims Gate", d: "Each line: pass, fix or block, with the register row and failed condition." },
  { t: "Preflight-1", d: "Ranks the variants that pass. Fix lines can be rewritten to register wording and rechecked." },
  { t: "Sign off top 3", d: "A person reads the 3 picks with the gate's notes, then they go to Meta." },
];

export function Pipeline() {
  return (
    <div className="flex items-stretch gap-3">
      {steps.map((s, i) => (
        <div key={s.t} className="flex flex-1 items-center gap-3">
          <div className={`h-full flex-1 rounded-lg border p-4 ${s.t === "Claims Gate" ? "border-ink bg-white" : "border-line bg-white"}`}>
            <p className="font-medium">{s.t}</p>
            <p className="mt-1 text-sm text-ink-soft">{s.d}</p>
          </div>
          {i < steps.length - 1 && <ArrowRight className="size-4 shrink-0 text-ink-faint" />}
        </div>
      ))}
    </div>
  );
}

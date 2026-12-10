import { Check, X, ArrowRight } from "lucide-react";
import { motion } from "motion/react";
import { VerdictTag } from "./verdict";
import type { Sentence } from "@/types";

export function SentenceRow({ s, labels, index }: { s: Sentence; labels: Record<string, string>; index: number }) {
  const quiet = s.verdict === "PASS" && s.cls === "pass_no_claim";
  return (
    <motion.li
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, delay: index * 0.04 }}
      className="flex gap-3 border-b border-line py-3 last:border-b-0"
    >
      <VerdictTag verdict={s.verdict} className="mt-0.5" />
      <div className="min-w-0 flex-1">
        <p className={quiet ? "text-ink-soft" : "text-ink"}>{s.text}</p>
        {!quiet && (
          <>
            <p className="mt-1 text-sm text-ink-soft">
              <span className="font-medium text-ink">{labels[s.cls]}.</span> {s.reason}
            </p>
            {s.row && (
              <div className="mt-2 rounded-md border border-line bg-paper px-3 py-2 text-sm">
                <span className="font-mono text-[13px] text-ink-faint">
                  {s.row.row_id} · {s.row.status === "authorised" ? "authorised" : "not authorised"}
                </span>
                <p className="text-ink">“{s.row.claim}”</p>
                {s.checks.slice(0, 2).map((c, i) => (
                  <p key={i} className="mt-1 flex items-start gap-1.5 text-ink-soft">
                    {c.ok ? (
                      <Check className="mt-[3px] size-3.5 shrink-0 text-ink-faint" />
                    ) : (
                      <X className="mt-[3px] size-3.5 shrink-0 text-block" />
                    )}
                    <span>{c.detail}</span>
                  </p>
                ))}
              </div>
            )}
            {s.suggestion && (
              <p className="mt-2 flex items-start gap-1.5 text-sm text-accent">
                <ArrowRight className="mt-[3px] size-3.5 shrink-0" />
                <span>{s.suggestion}</span>
              </p>
            )}
          </>
        )}
      </div>
    </motion.li>
  );
}

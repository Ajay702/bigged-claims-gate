import { Check, CircleAlert, Ban } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Verdict } from "@/types";

const styles: Record<Verdict, string> = {
  PASS: "border-line text-ink-soft bg-white",
  FIX: "border-transparent text-fix bg-fix-soft",
  BLOCK: "border-transparent text-block bg-block-soft",
};
const words: Record<Verdict, string> = { PASS: "Pass", FIX: "Fix", BLOCK: "Block" };

export function VerdictTag({ verdict, className }: { verdict: Verdict; className?: string }) {
  const Icon = verdict === "PASS" ? Check : verdict === "FIX" ? CircleAlert : Ban;
  return (
    <span
      className={cn(
        "inline-flex h-6 shrink-0 items-center gap-1 rounded border px-1.5 text-[13px] font-medium",
        styles[verdict],
        className,
      )}
    >
      <Icon className="size-3.5" strokeWidth={2.25} />
      {words[verdict]}
    </span>
  );
}

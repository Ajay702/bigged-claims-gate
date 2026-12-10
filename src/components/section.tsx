import type { ReactNode } from "react";

export function Section({ id, step, title, lead, children }: {
  id: string; step: string; title: string; lead?: ReactNode; children: ReactNode;
}) {
  return (
    <section id={id} className="border-t border-line py-14">
      <div className="mx-auto max-w-[1100px] px-8">
        <p className="font-mono text-[13px] text-ink-faint">{step}</p>
        <h2 className="mt-1 text-[24px] font-semibold leading-tight tracking-[-0.01em]">{title}</h2>
        {lead && <p className="mt-2 max-w-[760px] text-ink-soft">{lead}</p>}
        <div className="mt-8">{children}</div>
      </div>
    </section>
  );
}

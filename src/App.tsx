import app from "./data/app.json";
import select from "./data/select.json";
import evalFinal from "./data/eval_test3.json";
import evalRun1 from "./data/eval_test_first_run.json";
import evalRun2 from "./data/eval_test2_first_run.json";
import { Section } from "./components/section";
import { BeforeAfter } from "./components/before-after";
import { Playground } from "./components/playground";
import { Misses, Results } from "./components/results";
import { Pipeline } from "./components/pipeline";
import { num, pct } from "./lib/utils";
import type { Creative, EvalResult, Example, Product } from "./types";

const labels = app.labels as Record<string, string>;
const products = app.products as unknown as Record<string, Product>;
const final = evalFinal as unknown as EvalResult;
const s = select.summary;
const noLink = s.sensitivity.find((x) => x.slope === 0)!;

export default function App() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-white">
        <div className="mx-auto flex h-14 max-w-[1100px] items-center justify-between px-8">
          <span className="font-semibold">Claims Gate</span>
          <span className="text-sm text-ink-faint">Unofficial demo for Bigged, built from public information</span>
        </div>
      </header>

      <main>
        <div className="mx-auto max-w-[1100px] px-8 pb-14 pt-16">
          <h1 className="max-w-[900px] text-[38px] font-semibold leading-[1.15] tracking-[-0.02em]">
            Check every generated ad against GB health-claim law before Preflight-1 picks the top 3
          </h1>
          <p className="mt-5 max-w-[780px] text-[17px] leading-relaxed text-ink-soft">
            Bold claims such as “boosts immunity” or “no more 3pm crash” tend to look like winners to a model trained on
            performance. They are also what gets UK health brands ASA rulings and rejected Meta ads. Claims Gate checks each
            line against the official GB Nutrition and Health Claims register, the product's own formulation and Meta's
            health policy, so the top 3 are chosen from variants that pass.
          </p>
          <div className="mt-10 grid max-w-[900px] grid-cols-3 divide-x divide-line border-y border-line">
            <div className="py-5 pr-6">
              <p className="text-[26px] font-semibold">
                {pct(s.naive_top3_noncompliant_share)} → {pct(s.gated_top3_noncompliant_share_gold)}
              </p>
              <p className="mt-1 text-sm text-ink-soft">simulated top-3 picks that break a rule, before and after the gate</p>
            </div>
            <div className="px-6 py-5">
              <p className="text-[26px] font-semibold">{num(final.gate.recall_noncompliant)}</p>
              <p className="mt-1 text-sm text-ink-soft">
                of non-compliant lines caught on {final.n} held-out ad lines (95% CI {num(final.gate.recall_ci[0])}–{num(final.gate.recall_ci[1])}), blocking {pct(final.gate.false_block_authorised, 1)} of lawful claims
              </p>
            </div>
            <div className="py-5 pl-6">
              <p className="text-[26px] font-semibold">{app.register.authorised}</p>
              <p className="mt-1 text-sm text-ink-soft">
                authorised GB claims parsed from the register; {app.register.parsed} have machine-checkable conditions of use
              </p>
            </div>
          </div>
        </div>

        <Section
          id="problem"
          step="1 · The problem"
          title="Ranked by predicted score alone, the top 3 break the rules"
          lead={
            <>
              200 generated variants per product, each run through the gate. Lines with a coloured edge fail: red blocks the
              variant, amber needs a rewrite. Across 5 products and 20 runs, {pct(s.naive_top3_noncompliant_share)} of the
              naive top 3 broke a rule; after the gate {pct(s.gated_top3_noncompliant_share_gold)} did, for {num(s.mean_score_cost_pct, 1)}% less predicted score.
            </>
          }
        >
          <BeforeAfter showcase={select.showcase as never} labels={labels} products={products} />
          <p className="mt-5 max-w-[860px] text-sm text-ink-faint">
            Synthetic assumption: predicted score = 1.6 + 0.9 × claim boldness + noise, to model a ranker that favours bold
            claims. We have not seen Preflight-1. With no link between boldness and score, {pct(noLink.naive_top3_noncompliant_share)} of
            the naive top 3 break a rule, {pct(noLink.gated_top3_noncompliant_share_gold)} after the gate, at a cost of {num(noLink.mean_score_cost_pct, 1)}%.
            The leaks are the gate's own misses: {pct(s.pass_lines_noncompliant_gold, 1)} of the variants it passes are wrong, and they are
            bold, so a ranker finds them. That is why a person should still sign off the 3 picks.
          </p>
        </Section>

        <Section
          id="how"
          step="2 · The fix"
          title="How the gate decides, line by line"
          lead="Each claim is matched to the register wording by meaning, checked for stronger-than-authorised language, and checked against the product's amount per serving. Pick an example or edit the script."
        >
          <Playground
            products={products}
            examples={app.examples as Example[]}
            precomputed={app.precomputed as unknown as Record<string, Creative>}
            labels={labels}
          />
        </Section>

        <Section
          id="result"
          step="3 · The result"
          title="Measured on ad lines the rules were never tuned on"
          lead={`${final.n} lines across 10 labelled classes, written separately from the rules and checked by hand. The gate is compared with two common shortcuts.`}
        >
          <Results
            final={final}
            history={[
              { name: "Split 1", when: "first run", r: evalRun1 as unknown as EvalResult },
              { name: "Split 2", when: "after fixing split 1 misses", r: evalRun2 as unknown as EvalResult },
              { name: "Split 3", when: "rules frozen, run once", r: final },
            ]}
          />
        </Section>

        <Section id="misses" step="4 · Limits" title="What it still gets wrong" lead="Misses on the final split, wrong pass-or-flag decisions first. Most are body-shaming hooks and implied claims with no claim words in them.">
          <Misses final={final} />
        </Section>

        <Section
          id="fit"
          step="5 · Where it fits"
          title="One step between generation and Preflight-1"
          lead="The only new input is the brand's product spec: amount of each ingredient per serving, serving size and the nutrition table, which a brand has on its label sheet."
        >
          <Pipeline />
          <ul className="mt-8 grid max-w-[900px] grid-cols-2 gap-x-10 gap-y-2 text-sm text-ink-soft">
            <li>Scope: GB food and supplement claims and Meta's health policy. Cosmetics and medicines are out of scope.</li>
            <li>Not legal advice. A FIX or borderline line should still go to a person before launch.</li>
            <li>Meaning match is a stdlib lexical method with a synonym table, not an embedding model.</li>
            <li>The evaluation lines are synthetic, written from public rules; real Bigged scripts will differ.</li>
          </ul>
        </Section>
      </main>

      <footer className="border-t border-line py-8">
        <div className="mx-auto max-w-[1100px] px-8 text-sm text-ink-faint">
          Unofficial demo built from public information; not affiliated with Bigged. Register data: GB Nutrition and Health
          Claims register (DHSC), Open Government Licence v3.0.
        </div>
      </footer>
    </div>
  );
}

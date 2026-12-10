import { useEffect, useState } from "react";
import { Loader2, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { SentenceRow } from "./sentences";
import { VerdictTag } from "./verdict";
import type { Creative, Example, Product } from "@/types";

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; result: Creative; source: "live" | "saved" }
  | { kind: "error"; message: string };

const UNIT: Record<string, string> = { ug: "µg", mg: "mg", g: "g" };

export function Playground({ products, examples, precomputed, labels }: {
  products: Record<string, Product>; examples: Example[]; precomputed: Record<string, Creative>; labels: Record<string, string>;
}) {
  const [exampleId, setExampleId] = useState(examples[0].id);
  const [productId, setProductId] = useState(examples[0].product);
  const [script, setScript] = useState(examples[0].script);
  const [state, setState] = useState<State>({ kind: "idle" });
  const product = products[productId];

  useEffect(() => {
    setState({ kind: "done", result: precomputed[examples[0].id], source: "saved" });
  }, [examples, precomputed]);

  function pickExample(id: string) {
    const ex = examples.find((e) => e.id === id)!;
    setExampleId(id);
    setProductId(ex.product);
    setScript(ex.script);
    setState({ kind: "done", result: precomputed[id], source: "saved" });
  }

  async function run() {
    if (!script.trim()) {
      setState({ kind: "error", message: "Paste at least one line of ad copy first." });
      return;
    }
    setState({ kind: "loading" });
    try {
      const r = await fetch("/api/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product: productId, script }),
      });
      const body = await r.json().catch(() => null);
      if (!r.ok || !body?.creatives) throw new Error(body?.error ?? "The engine did not answer.");
      setState({ kind: "done", result: body.creatives[0], source: "live" });
    } catch (e) {
      const ex = examples.find((x) => x.id === exampleId);
      if (ex && ex.script === script && ex.product === productId) {
        setState({ kind: "done", result: precomputed[ex.id], source: "saved" });
      } else {
        setState({
          kind: "error",
          message: `${e instanceof Error ? e.message : "Request failed."} The live check needs \`npm run dev\` with Python 3; the saved examples still work.`,
        });
      }
    }
  }

  const lines = script.split("\n").filter((l) => l.trim()).length;

  return (
    <div className="grid grid-cols-[380px_1fr] gap-8">
      <div>
        <label className="text-sm font-medium" htmlFor="example">Example</label>
        <Select value={exampleId} onValueChange={pickExample}>
          <SelectTrigger id="example" className="mt-1.5">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {examples.map((e) => (
              <SelectItem key={e.id} value={e.id}>{e.title}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <label className="mt-4 block text-sm font-medium" htmlFor="product">Product spec</label>
        <Select value={productId} onValueChange={(v) => { setProductId(v); setState({ kind: "idle" }); }}>
          <SelectTrigger id="product" className="mt-1.5">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {Object.values(products).map((p) => (
              <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <p className="mt-1.5 font-mono text-[13px] text-ink-faint">
          per {product.serving.amount} {product.serving.unit}:{" "}
          {Object.entries(product.per_serving)
            .map(([k, a]) => `${k.replace(/_/g, " ")} ${a.amount} ${UNIT[a.unit]}`)
            .join(", ")}
        </p>

        <label className="mt-4 block text-sm font-medium" htmlFor="script">Ad script, one line per sentence</label>
        <textarea
          id="script"
          value={script}
          onChange={(e) => { setScript(e.target.value); }}
          rows={7}
          className="mt-1.5 w-full resize-none rounded-md border border-line bg-white px-3 py-2 text-[14px] leading-relaxed text-ink focus:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        />
        <div className="mt-3 flex items-center gap-3">
          <Button onClick={run} disabled={state.kind === "loading"}>
            {state.kind === "loading" ? <Loader2 className="animate-spin" /> : <Play />}
            Run check
          </Button>
          <span className="text-sm text-ink-faint">{lines} {lines === 1 ? "line" : "lines"}</span>
        </div>
      </div>

      <div className="min-h-[420px] rounded-lg border border-line bg-white px-5 py-3">
        {state.kind === "idle" && (
          <p className="py-10 text-center text-ink-faint">Edit the script or change the product, then run the check.</p>
        )}
        {state.kind === "loading" && (
          <p className="flex items-center justify-center gap-2 py-10 text-ink-soft">
            <Loader2 className="size-4 animate-spin" /> Checking {lines} lines against the register…
          </p>
        )}
        {state.kind === "error" && <p className="py-10 text-center text-block">{state.message}</p>}
        {state.kind === "done" && (
          <>
            <div className="flex items-center justify-between border-b border-line pb-3">
              <div className="flex items-center gap-2">
                <span className="font-medium">Variant verdict</span>
                <VerdictTag verdict={state.result.verdict} />
              </div>
              <span className="text-[13px] text-ink-faint">
                {state.source === "live" ? "checked just now by the Python engine" : "saved engine output"}
              </span>
            </div>
            <ul key={JSON.stringify(state.result.sentences.map((s) => s.text))}>
              {state.result.sentences.map((s, i) => (
                <SentenceRow key={i} s={s} labels={labels} index={i} />
              ))}
            </ul>
          </>
        )}
      </div>
    </div>
  );
}

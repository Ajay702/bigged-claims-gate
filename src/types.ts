export type Verdict = "PASS" | "FIX" | "BLOCK";

export interface RegisterRow {
  row_id: string;
  substance: string;
  claim: string;
  conditions_text: string;
  status: "authorised" | "non_authorised";
  article: string;
}

export interface CheckResult {
  ok: boolean;
  detail: string;
  condition: Record<string, unknown>;
}

export interface Sentence {
  text: string;
  cls: string;
  verdict: Verdict;
  claim_type: string;
  reason: string;
  row: RegisterRow | null;
  checks: CheckResult[];
  suggestion: string | null;
}

export interface Creative {
  product: string;
  verdict: Verdict;
  worst_class: string;
  sentences: Sentence[];
}

export interface Product {
  id: string;
  name: string;
  form: string;
  serving: { amount: number; unit: string };
  servings_per_day: number;
  per_serving: Record<string, { amount: number; unit: string }>;
  note: string;
}

export interface Example {
  id: string;
  product: string;
  title: string;
  script: string;
}

export interface Variant {
  id: string;
  lines: string[];
  score: number;
  verdict: Verdict;
  worst_class: string;
  gold: string;
  gold_classes: string[];
  sentences: Sentence[];
}

export interface BinaryStats {
  recall_noncompliant: number;
  recall_ci: [number, number];
  false_block_authorised: number;
  false_block_ci: [number, number];
  binary_f1: number;
  n_noncompliant: number;
  n_authorised: number;
  caught: number;
  false_blocked: number;
}

export interface EvalResult {
  split: string;
  n: number;
  labels: string[];
  label_names: Record<string, string>;
  gate: BinaryStats & {
    macro_f1: number;
    macro_f1_ci: [number, number];
    accuracy: number;
    confusion: number[][];
    per_class: Record<string, { precision: number; recall: number; f1: number; support: number }>;
  };
  b1_keyword_blocklist: BinaryStats;
  b2_register_nearest_neighbour: BinaryStats;
  misses: { id: string; product: string; text: string; label: string; pred: string; reason: string }[];
  binary_misses: { id: string }[];
  targets_met: boolean;
}

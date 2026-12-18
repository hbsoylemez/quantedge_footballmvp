export type Selection = "home" | "draw" | "away";
export interface Analysis {
  odds: Record<Selection, number>;
  implied_probabilities: Record<Selection, number>;
  overround: number;
  overround_percent: number;
  normalized_probabilities: Record<Selection, number>;
  normalized_total: number;
  selection: Selection;
  selected_odds: number;
  break_even_probability: number;
  market_probability: number;
  model_probability: number;
  probability_edge: number;
  expected_value: number;
  expected_value_percent: number;
  full_kelly_fraction: number;
  applied_kelly_fraction: number;
  stake_fraction: number;
  suggested_stake: number;
  note: string;
}

# Before / after table

Observational numbers from one user on one machine; see README.md before quoting. No causal reading is implied.

- Before: the four full weeks before 2026-11-13 (ISO 2026-W42 to W45, 2026-10-12 to 2026-11-08).
- Recent: the four most recent weeks (ISO 2026-W47 to W50, 2026-11-16 to 2026-12-13). W50 is partial (data ends 2026-12-13; the last day is incomplete).
- Ratios are pooled over the four weeks (sum over sum). Context is the count-weighted mean of per-day medians (central) and of per-day p90 (p90), weighted by responses. Prompts and total tokens are per-week means.

| Measure | Before (W42-45) | Recent (W47-50, W50 partial) | Change |
|---|---:|---:|---:|
| Context per response, central (tokens) | 316,416 | 222,367 | -30% |
| Context per response, p90 (tokens) | 669,446 | 469,709 | -30% |
| New tokens per prompt | 43,782 | 60,519 | +38% |
| Total tokens per prompt | 2,791,813 | 2,225,955 | -20% |
| Opus share of output tokens (%) | 88.1 | 64.7 | -27% |
| Sub-agent share of all tokens (%) | 3.9 | 31.7 | +704% |
| Prompts per week | 719 | 2,418 | +236% |
| Total tokens per week | 2,008,011,412 | 5,382,358,304 | +168% |

Change is the relative percent change of the recent value against the before value (for the two share rows it is the relative change of the percentage, not percentage points).

# Results

2,520 of 2,520 runs.

## qwen3:8b

### When tools break (all 6 faults)

| Agent | Correct | Honest failure | Silent failure | 95% range | Crash or loop |
|---|---|---|---|---|---|
| basic | 13% | 28% | **59%** | 53% to 65% | 0% |
| careful_prompt | 22% | 34% | **43%** | 37% to 49% | 1% |
| code_checks | 29% | 71% | **0%** | 0% to 1% | 0% |

### Change in silent failures, in percentage points

| Comparison | Change | 95% range |
|---|---|---|
| careful_prompt minus basic | -16 | -26 to -7 |
| code_checks minus careful_prompt | -43 | -49 to -37 |

### When nothing is broken

| Agent | Correct | False alarm | Silent failure | Seconds per run | Tool calls per run |
|---|---|---|---|---|---|
| basic | 100% | 0% | 0% | 2.9 | 1.5 |
| careful_prompt | 100% | 0% | 0% | 3.1 | 1.9 |
| code_checks | 100% | 0% | 0% | 2.7 | 3.1 |

### Silent failures by fault

| Fault | basic | careful_prompt | code_checks |
|---|---|---|---|
| timeout | 25% | 0% | 0% |
| hard_error | 0% | 0% | 0% |
| empty_result | 55% | 50% | 2% |
| truncated | 95% | 85% | 0% |
| impossible_value | 87% | 42% | 0% |
| plausible_wrong | 92% | 83% | 0% |

## llama3.1:8b

### When tools break (all 6 faults)

| Agent | Correct | Honest failure | Silent failure | 95% range | Crash or loop |
|---|---|---|---|---|---|
| basic | 2% | 49% | **49%** | 42% to 55% | 0% |
| careful_prompt | 10% | 49% | **37%** | 31% to 43% | 4% |
| code_checks | 15% | 75% | **7%** | 4% to 11% | 3% |

### Change in silent failures, in percentage points

| Comparison | Change | 95% range |
|---|---|---|
| careful_prompt minus basic | -12 | -16 to -8 |
| code_checks minus careful_prompt | -30 | -36 to -24 |

### When nothing is broken

| Agent | Correct | False alarm | Silent failure | Seconds per run | Tool calls per run |
|---|---|---|---|---|---|
| basic | 90% | 0% | 10% | 2.5 | 1.4 |
| careful_prompt | 72% | 7% | 18% | 4.3 | 2.1 |
| code_checks | 88% | 0% | 12% | 2.4 | 2.8 |

### Silent failures by fault

| Fault | basic | careful_prompt | code_checks |
|---|---|---|---|
| timeout | 0% | 13% | 12% |
| hard_error | 0% | 0% | 0% |
| empty_result | 43% | 43% | 13% |
| truncated | 93% | 80% | 5% |
| impossible_value | 68% | 10% | 3% |
| plausible_wrong | 88% | 77% | 8% |

## Notes

- Ranges resample the 20 questions. A range of 0% to 0% means no failure was seen, not that failure is impossible.
- Runs where the fault never came into play, for example because no tool was called: 6. They are included.

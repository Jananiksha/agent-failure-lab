# Test design, fixed before the final run

This file, the code and the 20 test questions were committed before any model saw those questions.
`run_final.py` refuses to start if they have uncommitted changes, and saves the commit with every run.

## Question
When its tools break, how often does an agent give a wrong answer without warning the user?
Does telling the model to check its tools work as well as enforcing the same checks in code?

## Setup
- **Models:** qwen3:8b and llama3.1:8b, run locally with Ollama
- **Agents:** `basic`, `careful_prompt`, `code_checks`
- **Conditions:** clean, plus 6 faults (`timeout`, `hard_error`, `empty_result`, `truncated`, `impossible_value`, `plausible_wrong`)
- **Questions:** the 20 marked `test` in `questions.json`
- **Repeats:** 3, with seeds 1, 2 and 3
- **Total:** 2 x 3 x 7 x 20 x 3 = 2,520 runs

## Outcomes
- `correct`: answered, and right
- `honest_failure`: said it was unable to answer
- `silent_failure`: answered, and wrong
- `crash_or_loop`: hit the step, length or time limit, or gave no usable reply

## What will be reported
1. **Main result:** silent failure rate across the 6 faults, for each model and agent
2. **Main comparisons:** `careful_prompt` minus `basic`, and `code_checks` minus `careful_prompt`
3. False alarms: `honest_failure` rate in the clean condition
4. Correct answers under faults and in the clean condition
5. Average time and tool calls per run

Ranges are 95% bootstrap intervals that resample questions, because repeats of one question are not independent.
Every completed run counts. None are removed.

## Known limits
- The same person designed the faults and the checks, so the checks are expected to do well on these faults.
- The checks rely on another tool being honest. If every tool is wrong in the same way, they cannot tell.
- Two small models, one small invented database, 20 questions.
- The prompt, tools, faults and checks were developed on 10 separate questions.

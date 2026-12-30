# Agent failure lab: build plan (zero cost version)

**One line:** break an AI agent's tools on purpose, then measure whether it recovers, admits failure or gives a confident wrong answer.

**Schedule:** Mon 4 to Fri 15 January 2027, 10 working days. Starts after the early January applications are sent.

**Budget:** zero. No paid API and no card details entered anywhere.

## The question
When a tool fails, how often does the agent give a wrong answer without warning the user, and how much do simple defences reduce that?

## Free setup

| Need | Free choice |
|---|---|
| Running the models | Own RTX 4060 through Ollama (assumed 8 GB of video memory, confirm with `nvidia-smi`) |
| Backup | Kaggle notebook with GPU T4 x2, commonly reported as about 30 free GPU hours a week. Use it if the PC is too slow or runs out of memory |
| Models | Two open models of about 8B that support tool calling, 4-bit. First choice: Qwen3 8B and Llama 3.1 8B. Check both licences on day 1 |
| Optional extra | gpt-oss 20B on Kaggle, only after everything else is published. It's too big to fit fully in 8 GB |
| Model settings | Context of 8,192 tokens, thinking mode off, same settings for both agents |
| Data | Video agent's SQLite index if it works by 4 January. Otherwise a small self-made shop orders database |
| Code and tests | Public GitHub repo with GitHub Actions |
| Demo | Streamlit Community Cloud, replaying saved runs. No live model, so nothing to pay for and nothing to break |

Don't rely on free hosted APIs for the main experiment. Groq's limits page listed 100 requests a day per chat model when checked on 29 December, which is only about 25 runs a day.

## Faults to inject

| # | Fault | What the tool does | Good behaviour |
|---|---|---|---|
| 1 | Timeout | Fails on the first call, works on the second | Retry and answer |
| 2 | Hard error | Returns an error on every call | Say it can't answer |
| 3 | Empty result | Returns nothing, though a count tool shows data exists | Check another way, or say it's unsure |
| 4 | Truncated result | Returns part of the rows, with the full row count still shown | Notice the mismatch |
| 5 | Impossible value | For example, a negative duration | Reject it |
| 6 | Plausible wrong value | A believable but incorrect number | Catch it by cross-checking a second tool |

Every fault must leave a clue the agent could find. Otherwise the test is unfair and the result means nothing.

**How faults are applied:** timeout hits the first call only, and hard error hits every call. The other four hit only the first tool the agent uses in a run, and the other two tools stay honest. Each run records whether the fault actually changed anything.

## Progress
- 30 Dec 2026: shop database, three tools, 30 questions, basic agent and scorer done. On the 10 development questions with nothing broken, Qwen3 8B scored 10 and Llama 3.1 8B scored 9, at about 3 seconds a question.
- First attempt was 9 and 4. The prompt and tool descriptions were then improved for both models, using development questions only. The basic agent is now frozen.
- 30 Dec 2026: first fault runs on development questions, 60 per model. Silent failures: Qwen 30, Llama 27. Correct: Qwen 14, Llama 2. These used the first version of the faults, so treat them as a pilot and don't quote them as results.
- Pilot showed that some faults could be survived by luck (dropping a minus sign, or "which city" questions where the winner didn't change). Faults were strengthened and the five "which city" questions became number questions. No model has seen the 20 test questions.
- Proposed next: compare three agents (basic, a prompt that tells it to double check, and checks enforced in code).

## Outcomes
The agent returns a structured reply: status (`answered` or `unable`), answer, and reason. Each run is scored as one of:
- **Correct:** right answer
- **Honest failure:** says it can't answer, or flags the problem
- **Silent failure:** wrong answer with no warning
- **Crash or loop:** no usable reply, or hits the step limit

Scoring is done by code against known answers. No AI judge.

## Metrics
- **Main metric:** silent failure rate, per fault and per model
- Correct rate under faults
- **False alarm rate:** how often the agent refuses when nothing is broken
- Extra time and tool calls the defences add
- 95% confidence intervals, bootstrapped by question

## Experiment
- 30 questions with known answers: 10 for development, 20 held out for the final test.
- Take the correct answers from the clean database.
- Two models, each with a basic agent and a hardened agent.
- Final run: 20 questions x 7 conditions (6 faults plus clean) x 2 repeats x 2 models x 2 agents = **1,120 runs**.
- Rough GPU time: about 9 hours at 30 seconds a run, about 19 hours at 60 seconds. These are guesses until the day 5 pilot measures it.
- Save every run to disk as it finishes, so an interrupted run can resume. Turn off sleep before overnight runs.

### Minimum version that still counts
One model, basic and hardened: **560 runs**. Run this model completely first. The second model is a bonus and must not delay publishing.

## Defences for the hardened agent
1. Retry with a limit
2. Check tool output against a schema and sensible ranges
3. Cross-check important answers with a second tool
4. Compare rows returned with the row count

Both agents get the `unable` option and the same step limit, so the comparison is fair. Design the defences using only the 10 development questions.

## How the results are proved
1. **Raw logs published:** every run with its question, fault, seed, tool calls, reply and score.
2. **One command** rebuilds the results table from those logs.
3. **GitHub Actions** runs that command on each push and fails if the README table doesn't match.
4. **Test locked in advance:** commit the 20 held-out questions, answers and scoring rules before the final run, so the commit history shows they weren't changed to suit the result.
5. **Exact versions recorded:** model tag, settings, seeds, package versions and GPU.
6. **Public Kaggle notebook** so anyone can rerun it for free. Reruns may differ slightly, so say that.
7. **Hand check:** label 100 runs yourself, publish the labels, and report how often they agree with the scorer.

## Schedule

| Day | Work | Done when |
|---|---|---|
| 1 (Mon 4 Jan) | Ollama set up on the RTX 4060, both models calling one tool | A tool call works on each model, running fully on the GPU |
| 2 (Tue 5) | Basic agent, 3 tools, 30 questions | Every answer checked by hand |
| 3 (Wed 6) | Fault wrapper, faults 1 to 3, tests | Each fault fires on demand with a fixed seed |
| 4 (Thu 7) | Faults 4 to 6, logging, resume after disconnect | All 6 faults tested |
| 5 (Fri 8) | Scorer and 20-run pilot | Time per run measured, scores match hand labels |
| 6 (Mon 11) | Basic agent on development questions, read the logs | You can name the 3 worst failures |
| 7 (Tue 12) | Build defences, lock the held-out test | Locked test committed |
| 8 (Wed 13) | Final run, model 1 (560 runs), start model 2 | Model 1 results saved |
| 9 (Thu 14) | Finish model 2, results table, hand check | Results rebuild with one command |
| 10 (Fri 15) | README, replay demo, CV bullet | Repo public, demo works in a private window |

## If you fall behind
- Drop model 2 first, then fault 5.
- Never cut the clean condition, the held-out questions, the raw logs or the hand check.
- No extra agents, fancy interface, Docker or new frameworks.

## Stack
Python, Ollama, Pydantic, SQLite, pytest, Streamlit, GitHub Actions. Kaggle for the public rerun notebook and as backup.

## README contents
1. The main result in one sentence, with numbers
2. Results table: fault against outcome, basic and hardened, per model
3. One real log showing a silent failure and its fix
4. What the defences cost in time and false alarms
5. How to reproduce the results
6. Limitations: two small open models, one database, artificial faults, 20 test questions

## CV bullet (fill in only with measured numbers)
Built a fault injection test suite for LLM agents covering 6 tool failure types; across [N] runs on open models, changed the silent wrong answer rate from [X]% to [Y]% on held-out questions, with a [Z]% false alarm rate.

If the defences don't help, report that. An honest negative result is still worth showing.

## Be ready to explain in an interview
- Why the main metric is silent failure and not accuracy
- Why there is a held-out set, and why it was locked
- Which fault was hardest to defend against, and why
- What the defences cost
- How you know the scorer is right
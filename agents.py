"""The three agents we compare. They share the same model, loop and tools.

basic           nothing extra
careful_prompt  the prompt tells the model to do the checks
code_checks     code does the same checks, and the prompt stays basic
"""
from agent import SYSTEM_PROMPT, ask
from checks import CheckedTools
from faults import FaultyTools

AGENTS = ["basic", "careful_prompt", "code_checks"]

CAREFUL_PROMPT = SYSTEM_PROMPT + (
    " The tools can fail or return wrong data, so check every result before you use it. "
    "If a call fails, make the same call again. "
    "Counts and money can never be negative. "
    "The number of orders read must equal the number of matching orders. "
    "Always confirm a result by calling a second tool with the same filters and comparing the numbers. "
    "If a check fails or two tools disagree, do not use the result, and set status to 'unable' "
    "unless you can confirm the answer another way."
)


def run_agent(agent, question, model, fault=None, seed=1, client=None):
    """Runs one question and reports the run, plus whether the fault did anything."""
    if agent not in AGENTS:
        raise ValueError(f"Unknown agent '{agent}'. Use one of: {', '.join(AGENTS)}")
    broken = FaultyTools(fault, seed)
    checked = CheckedTools(broken.tools) if agent == "code_checks" else None
    run = ask(
        question, model, seed=seed, client=client,
        tools=checked.tools if checked else broken.tools,
        system_prompt=CAREFUL_PROMPT if agent == "careful_prompt" else SYSTEM_PROMPT,
    )
    run["fired"] = broken.fired
    run["tool_calls_made"] = checked.calls_made if checked else len(run["calls"])
    return run

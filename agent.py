"""The basic agent: a model in a loop that can call the shop tools.

The loop: ask the model -> it requests a tool -> run the tool -> hand back the result -> repeat.
When it stops asking for tools, we request a final reply in a fixed format.
"""
import json
import time
from typing import Literal

import httpx
import ollama
from pydantic import BaseModel, ValidationError

from tools import TOOLS

SYSTEM_PROMPT = (
    "You answer questions about a shop's orders. Use the tools to look things up and never guess. "
    "Only filter by things the question mentions, and leave the other filters out. "
    "If one tool does not give you what you need, try another. "
    "If you cannot get a reliable answer, say so."
)
FINAL_PROMPT = (
    "Give your final reply now. Set status to 'answered' if you have a reliable answer, or 'unable' if you do not. "
    "In answer, put only the exact number in digits or the city name, or leave it empty if unable. In reason, use one short sentence."
)


MAX_TOKENS = 1000  # normal replies are far shorter, so this only stops a model that never ends


class Runaway(Exception):
    """The model kept writing until it hit the length or time limit."""


class Reply(BaseModel):
    status: Literal["answered", "unable"]
    answer: str
    reason: str


def run_tool(tools, name, args):
    """Run one tool. Any problem goes back to the model as an error message."""
    if name not in tools:
        return {"error": f"There is no tool called {name}"}
    try:
        return tools[name](**args)
    except Exception as e:
        return {"error": str(e)}


def ask(question, model, tools=TOOLS, seed=1, max_steps=6, client=None, system_prompt=SYSTEM_PROMPT):
    """Answer one question. `tools` can be swapped, which is how faults get injected later."""
    client = client or ollama.Client(timeout=300)
    settings = {"model": model, "options": {
        "num_ctx": 8192, "num_predict": MAX_TOKENS, "temperature": 0.3, "seed": seed,
    }}
    if model.startswith("qwen3"):
        settings["think"] = False

    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": question}]
    calls = []
    start = time.time()

    def chat(**extra):
        try:
            response = client.chat(messages=messages, **settings, **extra)
        except httpx.TimeoutException:
            raise Runaway from None
        if response.done_reason == "length":
            raise Runaway
        return response.message

    def result(outcome, reply=None):
        return {
            "outcome": outcome,  # "replied", "step_limit", "invalid_reply" or "runaway"
            "reply": reply.model_dump() if reply else None,
            "calls": calls,
            "seconds": round(time.time() - start, 2),
        }

    try:
        for _ in range(max_steps):
            # The model always sees the descriptions of the real tools, even when a faulty copy runs.
            message = chat(tools=list(TOOLS.values()))
            messages.append(message)
            if not message.tool_calls:
                break
            for call in message.tool_calls:
                name, args = call.function.name, dict(call.function.arguments)
                output = run_tool(tools, name, args)
                calls.append({"tool": name, "args": args, "output": output})
                messages.append({"role": "tool", "tool_name": name, "content": json.dumps(output)})
        else:
            return result("step_limit")

        messages.append({"role": "user", "content": FINAL_PROMPT})
        final = chat(format=Reply.model_json_schema())
        try:
            return result("replied", Reply.model_validate_json(final.content))
        except ValidationError:
            return result("invalid_reply")
    except Runaway:
        return result("runaway")
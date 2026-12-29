import ollama

def count_orders(city: str) -> int:
    """Count the orders placed in a city.

    Args:
        city: Name of the city
    """
    return 42

for model in ["qwen3:8b", "llama3.1:8b"]:
    extra = {"think": False} if model.startswith("qwen3") else {}
    reply = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": "How many orders were placed in Leeds?"}],
        tools=[count_orders],
        options={"num_ctx": 8192, "temperature": 0, "seed": 1},
        **extra,
    )
    calls = reply.message.tool_calls
    if calls:
        print(model, "OK:", calls[0].function.name, dict(calls[0].function.arguments))
    else:
        print(model, "NO TOOL CALL:", reply.message.content)
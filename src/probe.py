import json
from client import call

q = "What is WOLF?"

chat = call("/v1/chat/completions", {"messages": [{"role": "user", "content": q}]})
ctx = call("/v1/context", {"query": q})

print("CHAT STATUS:", chat["status"], "LATENCY:", round(chat["latency_s"], 2))
print(json.dumps(chat, indent=2)[:3000])
print("-----")
print("CONTEXT STATUS:", ctx["status"], "LATENCY:", round(ctx["latency_s"], 2))
print(json.dumps(ctx, indent=2)[:3000])
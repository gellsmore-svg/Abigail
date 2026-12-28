"""Stands in for Claude Code or Codex in tests: it reads the same command line, starts the same tools and calls them. It is no model.

    python stand_in_host.py HOST ARGUMENTS…       what it does is set by STAND_IN: read, fail:WORDS, hang, mutter, half, or silent
"""

import json
import os
import subprocess
import sys
import time

host, given, how = sys.argv[1], sys.argv[2:], os.environ.get("STAND_IN", "read")


def ended(said="", wrong=None, tokens=1000):
    if host == "claude":
        print(json.dumps({"type": "result", "is_error": bool(wrong), "result": wrong or said, "usage": {"input_tokens": tokens, "output_tokens": 10}, "permission_denials": []}))
    else:
        print(json.dumps({"type": "turn.started"}))
        if wrong:
            print(json.dumps({"type": "turn.failed", "error": {"message": wrong}}))
        else:
            print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": said}}))
            print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": tokens, "output_tokens": 10}}))
    sys.exit(1 if wrong else 0)


if how.startswith("fail:"):
    ended(wrong=how[5:], tokens=0)
if how == "hang":
    time.sleep(600)
if how == "mutter":  # speaks once, then sits there, so a stall can be told from silence
    print(json.dumps({"partial": True}), flush=True)
    time.sleep(600)
if how == "silent":
    ended("I had a look.")

if host == "claude":
    with open(next(part.partition("=")[2] for part in given if part.startswith("--mcp-config=")), encoding="utf-8") as config:
        server = json.load(config)["mcpServers"]["abigail"]
    command = [server["command"], *server["args"]]
    ask = given[given.index("-p") + 1]
else:
    settings = dict(part.split("=", 1) for flag, part in zip(given, given[1:], strict=False) if flag == "-c")
    command = [json.loads(settings["mcp_servers.abigail.command"]), *json.loads(settings["mcp_servers.abigail.args"])]
    ask = given[-1]
tools = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
number = 0


def call(method, **params):
    global number
    number += 1
    tools.stdin.write(json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": params}) + "\n")
    tools.stdin.flush()
    return json.loads(tools.stdout.readline())["result"]


def use(name, **arguments):
    found = call("tools/call", name="abigail." + name, arguments=arguments)
    return json.loads(found["content"][0]["text"])


call("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "stand-in", "version": "1"})
names = {tool["name"]: tool for tool in call("tools/list")["tools"]}
assert any(name.endswith("exchange_next") for name in names), names
key = ask.split("'")[1]
part = use("exchange_next", conversation=key)
while part["status"] == "read this":
    for row in part["contributions"]:
        if row["kind"] in ("transcript", "excerpt") and row["role"] == "human":
            use("retain", statement=row["text"], kind="experience", attribution="speaker", quote=row["text"], turn=part["turn"], pertinence={"consequentiality": "It decides what to buy."})
    if how == "half":
        ended("That is enough.")
    part = use("exchange_next", done=part["turn"])
tools.stdin.close()
tools.wait(timeout=20)
ended(f"Read with {host}.")

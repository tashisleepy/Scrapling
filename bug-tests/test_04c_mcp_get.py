"""
Bug Test 4c: Actually invoke the 'get' MCP tool.
"""
import subprocess, time, json, select

proc = subprocess.Popen(
    ["scrapling", "mcp"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
)

def send(req):
    proc.stdin.write((json.dumps(req) + "\n").encode())
    proc.stdin.flush()

def recv(timeout=5.0):
    end = time.time() + timeout
    buf = b""
    while time.time() < end:
        ready, _, _ = select.select([proc.stdout], [], [], 0.5)
        if ready:
            chunk = proc.stdout.read1(8192)
            if not chunk:
                break
            buf += chunk
            if b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                return json.loads(line.decode())
    return None

try:
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}})
    recv()
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    # Get the 'get' tool schema
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools_resp = recv(10)
    get_tool = next(t for t in tools_resp["result"]["tools"] if t["name"] == "get")
    print("=== 'get' tool schema ===")
    print(json.dumps(get_tool["inputSchema"], indent=2))

    # Call it with simple URL
    print("\n=== Calling get ===")
    send({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "get", "arguments": {"url": "https://httpbin.org/headers"}}
    })
    t0 = time.time()
    resp = recv(30)
    elapsed = time.time() - t0
    print(f"elapsed: {elapsed:.2f}s")
    if resp and "result" in resp:
        content = resp["result"].get("content", [])
        if content:
            text = content[0].get("text", "")
            print(f"response_kb: {len(text)/1024:.1f}")
            print(f"first 500 chars: {text[:500]}")
            print(f"isError: {resp['result'].get('isError', False)}")

    # Call stealthy_fetch on Cloudflare site through MCP
    print("\n=== Calling stealthy_fetch on nowsecure.nl ===")
    stealthy = next(t for t in tools_resp["result"]["tools"] if t["name"] == "stealthy_fetch")
    print("stealthy_fetch required args:", stealthy["inputSchema"].get("required", []))
    send({
        "jsonrpc": "2.0", "id": 4, "method": "tools/call",
        "params": {"name": "stealthy_fetch", "arguments": {
            "url": "https://nowsecure.nl/",
            "headless": True,
            "solve_cloudflare": True,
        }}
    })
    t0 = time.time()
    resp = recv(120)
    elapsed = time.time() - t0
    print(f"elapsed: {elapsed:.2f}s")
    if resp:
        content = resp.get("result", {}).get("content", [])
        if content:
            text = content[0].get("text", "")
            print(f"response_kb: {len(text)/1024:.1f}")
            print(f"first 300 chars: {text[:300]}")
            print(f"isError: {resp['result'].get('isError', False)}")
finally:
    proc.terminate()
    try:
        proc.wait(timeout=3)
    except:
        proc.kill()

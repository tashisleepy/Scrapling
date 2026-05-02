"""
Bug Test 4b: List and exercise MCP tools.
"""
import subprocess, time, json

proc = subprocess.Popen(
    ["scrapling", "mcp"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
)

def send(req):
    proc.stdin.write((json.dumps(req) + "\n").encode())
    proc.stdin.flush()

def recv(timeout=5.0):
    """Read one JSON line from stdout."""
    import select
    end = time.time() + timeout
    buf = b""
    while time.time() < end:
        ready, _, _ = select.select([proc.stdout], [], [], 0.5)
        if ready:
            chunk = proc.stdout.read1(4096)
            if not chunk:
                break
            buf += chunk
            if b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                return json.loads(line.decode())
    return None

try:
    # Initialize
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}})
    init = recv()
    print("init:", json.dumps(init, indent=2)[:300])

    # Send initialized notification
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    # List tools
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = recv(10)
    if tools and "result" in tools:
        names = [t["name"] for t in tools["result"]["tools"]]
        print(f"\ntools available ({len(names)}):", names)
        # Print first tool's schema
        if tools["result"]["tools"]:
            print("\nFirst tool schema:")
            print(json.dumps(tools["result"]["tools"][0], indent=2)[:600])

    # Try invoking a fetch tool
    print("\n=== Invoking fetch tool ===")
    send({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {
            "name": names[0] if tools and "result" in tools and tools["result"]["tools"] else "fetch",
            "arguments": {"url": "https://httpbin.org/get"}
        }
    })
    resp = recv(20)
    print("response:", json.dumps(resp, indent=2)[:1500] if resp else "TIMEOUT")
finally:
    proc.terminate()
    try:
        proc.wait(timeout=3)
    except:
        proc.kill()

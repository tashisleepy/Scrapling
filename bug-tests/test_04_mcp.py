"""
Bug Test 4: MCP integration.
Tashi's entire stack runs on MCP. Validating Scrapling's MCP server works correctly.
"""
import subprocess, time, json

# Test the MCP CLI command exists
print("=== MCP CLI availability ===")
r = subprocess.run(["scrapling", "mcp", "--help"], capture_output=True, text=True, timeout=10)
print("returncode:", r.returncode)
print("stdout:", r.stdout[:500])
print("stderr:", r.stderr[:500])

# Test starting the MCP server briefly (will use stdio mode, so we need to background)
print("\n=== MCP server startup test ===")
proc = subprocess.Popen(
    ["scrapling", "mcp"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=False,
)
time.sleep(2)  # let it boot
# Send MCP initialize request
req = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "scrapling-bug-test", "version": "0.0.1"}
    }
}
try:
    proc.stdin.write((json.dumps(req) + "\n").encode())
    proc.stdin.flush()
    time.sleep(2)
    proc.terminate()
    out, err = proc.communicate(timeout=5)
    print("stdout (first 1000 bytes):", out[:1000].decode("utf-8", errors="ignore"))
    print("stderr (first 1000 bytes):", err[:1000].decode("utf-8", errors="ignore"))
except Exception as e:
    print(f"MCP test exception: {type(e).__name__}: {e}")
    proc.kill()

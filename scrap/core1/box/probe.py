"""Run inside a temporary, network-isolated home. Only the mock model runs in Python."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import secrets
import subprocess
import threading


class Model(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        data = self.rfile.read(int(self.headers["Content-Length"]))
        if self.headers.get("Content-Encoding") == "zstd":
            from compression import zstd
            data = zstd.decompress(data)
        request = json.loads(data)
        outputs = [item for item in request.get("input", [])
                   if item.get("type") == "custom_tool_call_output" and item.get("call_id") == "read"]
        if outputs:
            if token in str(outputs[0].get("output")):
                received.set()
            item = dict(type="message", role="assistant", id="msg",
                        content=[dict(type="output_text", text="done")])
        else:
            item = dict(type="custom_tool_call", name="exec", call_id="read",
                        input='text((await tools.exec_command({cmd:"cp probe.txt result.txt && cat result.txt"})).output)')
        response = {"id": "result" if outputs else "request"}
        events = [
            {"type": "response.created", "response": response},
            {"type": "response.output_item.done", "item": item},
            {"type": "response.completed", "response": response},
        ]
        body = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if os.environ.get("SCRAP_OFFLINE_TEST") != "1":
    raise SystemExit("Use /opt/scrap/check-codex.")
home = Path.home() / ".codex"
home.mkdir(mode=0o700)
model = dict(slug="scrap-test", display_name="SCRAP", supported_in_api=True,
             visibility="list", priority=1, supported_reasoning_levels=[],
             shell_type="shell_command", tool_mode="code_mode_only",
             support_verbosity=True, experimental_supported_tools=[],
             supports_parallel_tool_calls=True, supports_reasoning_summaries=True,
             truncation_policy=dict(mode="tokens", limit=10000),
             base_instructions="Copy the test file into result.txt and read it.", use_responses_lite=True)
(home / "models.json").write_text(json.dumps({"models": [model]}))
token = secrets.token_hex(16)
Path("probe.txt").write_text(token + "\n")
received = threading.Event()
with ThreadingHTTPServer(("127.0.0.1", 0), Model) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    (home / "config.toml").write_text(f'''model = "scrap-test"
model_provider = "offline"
model_catalog_json = "{home}/models.json"
sandbox_mode = "workspace-write"
approval_policy = "never"
[model_providers.offline]
name = "Local test"
base_url = "http://127.0.0.1:{server.server_port}/v1"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
''')
    result = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--ephemeral",
                            "--json", "Copy probe.txt to result.txt and read it"], text=True, capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=35)
items = [json.loads(line).get("item", {}) for line in result.stdout.splitlines()]
executed = any(item.get("type") == "command_execution" and item.get("exit_code") == 0
               and token in item.get("aggregated_output", "") for item in items)
if result.returncode or not executed or not received.is_set() or Path("result.txt").read_text().strip() != token:
    raise SystemExit("SCRAP offline command test failed.")

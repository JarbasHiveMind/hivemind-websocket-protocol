#!/usr/bin/env python3
"""Compare the tables, JSON blocks and numbers of the pages with the source.

It reads the source as text and as an AST. It imports nothing from the package.
"""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "hivemind_websocket_protocol"
PAGES = {str(p.relative_to(ROOT)): p.read_text(encoding="utf-8")
         for p in [ROOT / "README.md", ROOT / "AGENTS.md", *sorted((ROOT / "docs").glob("*.md"))]}

INIT = ast.parse((SOURCE / "__init__.py").read_text(encoding="utf-8"))
CONSTANTS = {target.id: node.value.value
             for node in INIT.body
             if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
             for target in node.targets}
PLUGIN = next(node for node in INIT.body
              if isinstance(node, ast.ClassDef) and node.name == "HiveMindWebsocketProtocol")

failures = []


def compare(what, documented, source):
    if documented != source:
        failures.append(f"{what}: the pages have {documented!r}, the source has {source!r}")
    else:
        print(f"ok  {what}")


def config_key(node):
    """The key that ``node`` reads from the config or from its variable."""
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "self.config.get":
        return node.args[0].value
    if isinstance(node, ast.Subscript) and ast.unparse(node.value) == "self.config":
        return node.slice.value
    if isinstance(node, ast.Call) and ast.unparse(node.func) == "os.getenv":
        return node.args[0].value.removeprefix("HIVEMIND_").lower()
    return None


def render(node):
    """A default as the reference table writes it."""
    if isinstance(node, ast.Name):
        value = CONSTANTS[node.id]
    elif isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else "$XDG_DATA_HOME"
                       for part in node.values)
    else:
        value = node.value
    return value if isinstance(value, str) else json.dumps(value)


def source_keys():
    """Key -> (environment variable, default), from the plugin class."""
    nodes = list(ast.walk(PLUGIN))
    env = {node.args[0].value for node in nodes
           if isinstance(node, ast.Call) and ast.unparse(node.func) == "os.getenv"}
    defaults = {key: "none" for node in nodes if (key := config_key(node))}
    for node in nodes:
        if isinstance(node, ast.BoolOp):
            found = [key for sub in ast.walk(node) if (key := config_key(sub))]
            if found:
                defaults[found[0]] = render(node.values[-1])
        elif isinstance(node, ast.Call):
            if ast.unparse(node.func) == "self.config.get" and len(node.args) > 1 \
                    and isinstance(node.args[1], ast.Constant):
                defaults[node.args[0].value] = render(node.args[1])
            elif ast.unparse(node.func) == "_non_negative_float":
                defaults[node.args[2].value] = render(node.args[1])
    result = {}
    for key, default in defaults.items():
        variable = f"HIVEMIND_{key.upper()}"
        result[key] = (variable if variable in env else "none", default)
    return result


def source_close_codes():
    codes = set()
    for node in ast.walk(INIT):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "close"
                and ast.unparse(node.func.value) in ("self", "handler")):
            continue
        keywords = {k.arg: k.value for k in node.keywords}
        code = keywords.get("code", node.args[0] if node.args else None)
        reason = keywords.get("reason", node.args[1] if len(node.args) > 1 else None)
        if isinstance(code, ast.Constant) and isinstance(reason, ast.Constant):
            codes.add((code.value, reason.value))
    return codes


def table_codes(text):
    return {(int(code), reason)
            for code, reason in re.findall(r"^\| (\d{4}) \| `([^`]+)` \|", text, re.M)}


keys = source_keys()
rows = re.findall(r"^\| `([a-z_]+)` \| `?([^`|]+?)`? \| `?([^`|]+?)`? \|",
                  PAGES["docs/reference.md"], re.M)
compare("configuration keys, variables and defaults",
        {key: (env, default) for key, env, default in rows}, keys)

codes = source_close_codes()
compare("close code table of docs/reference.md", table_codes(PAGES["docs/reference.md"]), codes)
for name, text in PAGES.items():
    extra = table_codes(text) - codes
    if extra:
        failures.append(f"{name}: close codes that the source does not send: {sorted(extra)}")

project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
(entry_point,) = project["entry-points"]["hivemind.network.protocol"]
for name in ("README.md", "AGENTS.md", "docs/configure.md", "docs/architecture.md"):
    compare(f"entry point name in {name}", f"`{entry_point}`" in PAGES[name]
            or f'"{entry_point}"' in PAGES[name], True)

blocks = 0
for name, text in PAGES.items():
    for block in re.findall(r"^```json\n(.*?)^```", text, re.S | re.M):
        transports = json.loads(block)["network_protocol"]
        unknown = set(transports) - {entry_point}
        unknown |= set(transports.get(entry_point, {})) - set(keys)
        if unknown:
            failures.append(f"{name}: unknown names in a JSON block: {sorted(unknown)}")
        blocks += 1
print(f"ok  {blocks} JSON blocks read")

reference = PAGES["docs/reference.md"]
compare("close reason limit", re.findall(r"to (\d+) bytes", reference),
        [str(CONSTANTS["MAX_CLOSE_REASON_BYTES"])])
compare("seconds that stop() waits", re.findall(r"clients (\d+) seconds", reference),
        [str(int(CONSTANTS["CLOSE_TIMEOUT"]))])

health = (SOURCE / "health.py").read_text(encoding="utf-8")
path = re.search(r'LOCAL_HEALTH_PATH = "([^"]+)"', health)[1]
status = re.search(r"set_status\((\d+)\)", health)[1]
refusal = re.search(r"HTTPError\((\d+)\)", health)[1]
compare("health probe", re.findall(r"`GET (\S+)` returns `(\d+)`.*?and `(\d+)`", reference),
        [(path, status, refusal)])

source_text = (SOURCE / "__init__.py").read_text(encoding="utf-8")
for message in ("ws listener started", "wss listener started",
                "generating self-signed SSL certificate"):
    compare(f"log message {message!r}",
            any(message in text for text in PAGES.values()), f'"{message}"' in source_text)

for failure in failures:
    print(f"FAIL {failure}")
print(f"{len(failures)} differences")
sys.exit(1 if failures else 0)

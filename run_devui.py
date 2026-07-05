from agent_framework.devui import serve
from demo_agent import agent

# DevUI permits no-auth ONLY on loopback. 127.0.0.1 + auth off = clean local demo.
# (You reach it remotely via your localhost port-forward, same as before.)
serve(entities=[agent], auth_enabled=False, host="127.0.0.1", port=8080)

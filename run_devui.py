from agent_framework.devui import serve
from demo_agent import agent

serve(entities=[agent], auth_enabled=False, host="127.0.0.1", port=9898, auto_open=True)

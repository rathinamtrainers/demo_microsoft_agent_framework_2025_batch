"""Session 2 demo — a multi-agent Workflow (Microsoft Agent Framework).

Concurrent fan-out of two specialist agents -> a synthesizer, shown through the typed
event stream, then a human-in-the-loop approval gate, then checkpoint + resume.
Reuses the Session-1 Azure client (make_client from demo_agent.py).
"""
import asyncio
import tempfile

from agent_framework import FileCheckpointStorage
from agent_framework.orchestrations import AgentRequestInfoResponse, ConcurrentBuilder

from agent_framework import Agent
from demo_agent import make_client  # Session-1 Azure OpenAI client

TOPIC = "Migrating a monolithic application to microservices"


def make_specialists():
    client = make_client()
    return [
        Agent(client=client, name="researcher",
              instructions="Give ONE concise, factual point about the topic. One sentence, no preamble."),
        Agent(client=client, name="analyst",
              instructions="Give ONE concise risk or caveat about the topic. One sentence, no preamble."),
    ]


def synthesize(responses):
    # responses: list[AgentExecutorResponse]; .agent_response.text is each agent's answer
    lines = [f"- [{r.executor_id}] {r.agent_response.text.strip()}" for r in responses]
    return "SYNTHESIS:\n" + "\n".join(lines)


def describe(ev):
    t = getattr(ev, "type", "?")
    eid = getattr(ev, "executor_id", None)
    return t + (f" :: {eid}" if eid else "")


def build(checkpoint_storage=None, hitl=False):
    b = ConcurrentBuilder(participants=make_specialists(),
                          checkpoint_storage=checkpoint_storage).with_aggregator(synthesize)
    if hitl:
        b = b.with_request_info()  # pause after each agent for human approval
    return b.build()


async def stage_concurrent():
    print("=" * 64)
    print("STAGE 1 - concurrent fan-out + synthesizer + typed event stream")
    print("=" * 64)
    wf = build()
    final = None
    async for ev in wf.run(TOPIC, stream=True):
        print("  event:", describe(ev))
        if getattr(ev, "type", None) == "output":
            final = ev.data
    print("\nFINAL:\n", final)


async def stage_hitl():
    print("\n" + "=" * 64)
    print("STAGE 2 - human-in-the-loop approval gate")
    print("=" * 64)
    wf = build(hitl=True)
    result = await wf.run(TOPIC)
    rounds = 0
    while result.get_request_info_events() and rounds < 5:
        rounds += 1
        pending = result.get_request_info_events()
        print(f"  paused: {len(pending)} approval(s) -> approving")
        responses = {e.request_id: AgentRequestInfoResponse.approve() for e in pending}
        result = await wf.run(responses=responses)
    print(f"approved after {rounds} round(s). FINAL:\n", result.get_outputs()[0])


async def stage_checkpoint():
    print("\n" + "=" * 64)
    print("STAGE 3 - checkpoint + resume")
    print("=" * 64)
    storage = FileCheckpointStorage(tempfile.mkdtemp())
    wf = build(checkpoint_storage=storage)
    await wf.run(TOPIC)
    cps = sorted(await storage.list_checkpoints(workflow_name=wf.name), key=lambda c: c.iteration_count)
    print(f"  {len(cps)} checkpoints saved:", [c.checkpoint_id[:8] for c in cps])
    wf2 = build(checkpoint_storage=storage)
    resumed = await wf2.run(checkpoint_id=cps[0].checkpoint_id, checkpoint_storage=storage)
    print("  resumed-from-checkpoint FINAL:\n", resumed.get_outputs()[0])


async def main():
    await stage_concurrent()
    await stage_hitl()
    await stage_checkpoint()


if __name__ == "__main__":
    asyncio.run(main())

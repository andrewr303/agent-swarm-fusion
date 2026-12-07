"""AgentRearrange-style flow DSL over the Fusion panel.

Ported from swarms.structs.AgentRearrange. A flow string defines stages; agents
within a stage run in parallel, stages run in sequence with the running context
passed forward:

    "codex -> copilot, opencode -> grok"
      stage1: codex
      stage2: copilot + opencode (parallel)
      stage3: grok

Agent tokens are provider names (codex/copilot/opencode/grok). This gives
explicit, readable control over which panelist does what, in what order.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

from .adapter import DEFAULT_PANEL, dispatch
from .formation_board import FormationBoard


def parse(flow: str):
    stages = []
    for stage in flow.split("->"):
        agents = [a.strip() for a in stage.split(",") if a.strip()]
        if agents:
            stages.append(agents)
    return stages


def validate(flow: str):
    """Return a list of unknown agent tokens (empty = valid)."""
    known = set(DEFAULT_PANEL)
    unknown = []
    for stage in parse(flow):
        for a in stage:
            if a not in known:
                unknown.append(a)
    return unknown


def run(task, flow, timeout=None):
    stages = parse(flow)
    context = f"TASK:\n{task}"
    transcript = []
    board = FormationBoard.open("flow") if stages else None
    seats = {}
    if board:
        seat_number = 0
        for stage, agents in enumerate(stages, 1):
            for index, provider in enumerate(agents):
                seat_number += 1
                seat = board.prepare(provider, seat_number, f"Flow stage {stage} seat {index + 1}",
                                     key=f"stage-{stage}-seat-{index + 1}")
                if seat:
                    seats[(stage, index)] = seat

    for i, agents in enumerate(stages, 1):
        def run_agent(index, provider):
            prompt = (
                f"{context}\n\nYou are stage agent '{provider}'. Do your part of the task and "
                "pass forward useful, complete output for the next stage."
            )
            seat = seats.get((i, index))
            if board and seat:
                peers = [peer for (stage, _), peer in seats.items() if abs(stage - i) <= 1]
                return board.invoke(seat, peers, prompt, lambda brief: dispatch(
                    provider, brief, timeout=timeout,
                ), scoped=True)
            return dispatch(provider, prompt, timeout=timeout)

        with ThreadPoolExecutor(max_workers=max(1, len(agents))) as ex:
            futures = [ex.submit(run_agent, index, provider) for index, provider in enumerate(agents)]
        outs = []
        for a, future in zip(agents, futures):
            r = future.result()
            outs.append(f"[{a}]\n{r.text}")
            transcript.append({"stage": i, "agent": a, "status": r.status, "text": r.text})
        context = f"TASK:\n{task}\n\nWork so far (feed into your stage):\n\n" + "\n\n".join(outs)
    result = {
        "pattern": "flow",
        "task": task,
        "flow": flow,
        "stages": stages,
        "transcript": transcript,
        "final": context,
    }
    if board:
        result["swarmboard"] = {
            "work": board.work, "lead": board.lead,
            "seats": [{"stage": stage, "slot": index + 1, **asdict(seat)}
                      for (stage, index), seat in seats.items()],
        }
    return result

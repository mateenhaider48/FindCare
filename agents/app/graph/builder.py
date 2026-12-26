import time

from langgraph.graph import END, START, StateGraph

from agents.app.graph.routers import SPECIALTY_NODES
from agents.app.nodes.general_node import general_agent
from agents.app.nodes.response import response_node
from agents.app.nodes.symptom_analysis import symptoms_extract_node
from agents.app.nodes.triage import responder_node, triage_node
from agents.app.schemas.state import MedicalState
from agents.app.specialists.specialist import SPECIALISTS


# Graph node name -> agent function. responder_node returns
# "<specialty>_agent", so every specialty in routers.SPECIALTY_NODES must be
# registered here (checked below at import time).
AGENT_NODES = {"general_agent": general_agent, **SPECIALISTS}


_missing = set(SPECIALTY_NODES.values()) - set(AGENT_NODES)
assert not _missing, f"Router targets with no graph node: {sorted(_missing)}"


def timed_node(node_name, node_function):
    def wrapper(state):
        start = time.perf_counter()
        result = node_function(state)
        print(f"[TIMING] {node_name}: {time.perf_counter() - start:.2f}s")
        return result

    return wrapper


builder = StateGraph(MedicalState)

builder.add_node(
    "symptom_extraction",
    timed_node("symptom_extraction", symptoms_extract_node),
)
for name, agent in AGENT_NODES.items():
    builder.add_node(name, timed_node(name, agent))
builder.add_node("triage", triage_node)
builder.add_node("response_node", timed_node("response_node", response_node))

# Intake -> triage (GP, referral, specialist in charge, or emergency) -> the
# doctor -> plain reply text.
builder.add_edge(START, "symptom_extraction")
builder.add_edge("symptom_extraction", "triage")
builder.add_conditional_edges("triage", responder_node, list(AGENT_NODES))
for name in AGENT_NODES:
    builder.add_edge(name, "response_node")
builder.add_edge("response_node", END)

app = builder.compile()

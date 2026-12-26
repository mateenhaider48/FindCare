import time

from langgraph.graph import END, START, StateGraph

from agents.app.graph.routers import SPECIALTY_NODES, specialty_router
from agents.app.nodes.general_node import general_agent
from agents.app.nodes.response import response_node
from agents.app.nodes.symptom_analysis import symptoms_extract_node
from agents.app.schemas.state import MedicalState
from agents.app.specialists.addiction_medicine import addiction_medicine_agent
from agents.app.specialists.allergy_immunology import allergy_immunology_agent
from agents.app.specialists.andrology import andrology_agent
from agents.app.specialists.cardiology import cardiology_agent
from agents.app.specialists.clinical_pharmacy import clinical_pharmacy_agent
from agents.app.specialists.clinical_psychology import clinical_psychology_agent
from agents.app.specialists.dentist import dental_agent
from agents.app.specialists.dermatology import dermatology_agent
from agents.app.specialists.emergency_medicine import emergency_medicine_agent
from agents.app.specialists.endocrinology import endocrinology_agent
from agents.app.specialists.ent import ent_agent
from agents.app.specialists.gastroenterology import gastroenterology_agent
from agents.app.specialists.general_surgery import general_surgery_agent
from agents.app.specialists.geriatrics import geriatrics_agent
from agents.app.specialists.gynecology import gynecology_agent
from agents.app.specialists.hematology import hematology_agent
from agents.app.specialists.hepatology import hepatology_agent
from agents.app.specialists.infectious_disease import infectious_disease_agent
from agents.app.specialists.neonatology import neonatology_agent
from agents.app.specialists.nephrology import nephrology_agent
from agents.app.specialists.neurology import neurology_agent
from agents.app.specialists.neurosurgery import neurosurgery_agent
from agents.app.specialists.nutrition import nutrition_agent
from agents.app.specialists.obstetrics import obstetrics_agent
from agents.app.specialists.oncology import oncology_agent
from agents.app.specialists.ophthalmology import ophthalmology_agent
from agents.app.specialists.orthopedics import orthopedics_agent
from agents.app.specialists.pain_medicine import pain_medicine_agent
from agents.app.specialists.pediatrics import pediatrics_agent
from agents.app.specialists.psychiatry import psychiatry_agent
from agents.app.specialists.pulmonology import pulmonology_agent
from agents.app.specialists.rehabilitation import rehabilitation_agent
from agents.app.specialists.rheumatology import rheumatology_agent
from agents.app.specialists.sleep_medicine import sleep_medicine_agent
from agents.app.specialists.toxicology import toxicology_agent
from agents.app.specialists.urology import urology_agent
from agents.app.specialists.vascular_surgery import vascular_surgery_agent


# Graph node name -> agent function. specialty_router returns
# "<specialty>_agent", so every specialty in routers.SPECIALTY_NODES must be
# registered here (checked below at import time).
AGENT_NODES = {
    "general_agent": general_agent,
    "addiction_medicine_agent": addiction_medicine_agent,
    "allergy_immunology_agent": allergy_immunology_agent,
    "andrology_agent": andrology_agent,
    "cardiology_agent": cardiology_agent,
    "clinical_pharmacy_agent": clinical_pharmacy_agent,
    "clinical_psychology_agent": clinical_psychology_agent,
    "dentist_agent": dental_agent,
    "dermatology_agent": dermatology_agent,
    "emergency_medicine_agent": emergency_medicine_agent,
    "endocrinology_agent": endocrinology_agent,
    "ent_agent": ent_agent,
    "gastroenterology_agent": gastroenterology_agent,
    "general_surgery_agent": general_surgery_agent,
    "geriatrics_agent": geriatrics_agent,
    "gynecology_agent": gynecology_agent,
    "hematology_agent": hematology_agent,
    "hepatology_agent": hepatology_agent,
    "infectious_disease_agent": infectious_disease_agent,
    "neonatology_agent": neonatology_agent,
    "nephrology_agent": nephrology_agent,
    "neurology_agent": neurology_agent,
    "neurosurgery_agent": neurosurgery_agent,
    "nutrition_agent": nutrition_agent,
    "obstetrics_agent": obstetrics_agent,
    "oncology_agent": oncology_agent,
    "ophthalmology_agent": ophthalmology_agent,
    "orthopedics_agent": orthopedics_agent,
    "pain_medicine_agent": pain_medicine_agent,
    "pediatrics_agent": pediatrics_agent,
    "psychiatry_agent": psychiatry_agent,
    "pulmonology_agent": pulmonology_agent,
    "rehabilitation_agent": rehabilitation_agent,
    "rheumatology_agent": rheumatology_agent,
    "sleep_medicine_agent": sleep_medicine_agent,
    "toxicology_agent": toxicology_agent,
    "urology_agent": urology_agent,
    "vascular_surgery_agent": vascular_surgery_agent,
}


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
builder.add_node("response_node", timed_node("response_node", response_node))

builder.add_edge(START, "symptom_extraction")
builder.add_conditional_edges(
    "symptom_extraction",
    specialty_router,
    list(AGENT_NODES),
)
for name in AGENT_NODES:
    builder.add_edge(name, "response_node")
builder.add_edge("response_node", END)

app = builder.compile()

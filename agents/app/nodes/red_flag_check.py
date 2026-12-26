"""A fixed safety net for emergencies, independent of the LLM.

Intake asks the LLM whether a message describes an emergency; a model can
miss one, or be unavailable. These patterns catch the clearest warning signs
in Roman Urdu and English, so such a message always reaches the emergency
doctor. They are deliberately narrow (combinations, not single words like
"dard"), because a false alarm takes the patient away from their doctor.

Checked by agents/eval/run_red_flags.py against the eval cases.
"""

import re

# Building blocks, Roman Urdu spellings vary a lot.
_CHEST = r"(seen[ae]|chhati|chati|sin[ae]|chest)"
_PAIN = r"(dard|dar?d|pain|pressure|daba?o|jakr|bhari\w*)"
_SEVERE = r"(shadeed|shadid|bohat|bahut|tez|severe|bad|crushing|unbearable|naqabil)"

RED_FLAGS: dict[str, list[str]] = {
    "chest pain with warning signs": [
        rf"{_CHEST}\W+(\w+\W+){{0,4}}{_PAIN}.{{0,80}}(pas[ie]+n[ae]|sweat|baaz[uo]|bazu|arm|jaw|jab[a]?r[ae]|saans|breath|behosh|faint|ulti|vomit)",
        rf"{_SEVERE}\W+(\w+\W+){{0,2}}{_CHEST}\W+(\w+\W+){{0,3}}{_PAIN}",
        rf"{_CHEST}\W+(\w+\W+){{0,3}}{_PAIN}\W+(\w+\W+){{0,3}}(shadeed|shadid|severe|crushing|unbearable|naqabil)",
        rf"{_CHEST}\W+(\w+\W+){{0,2}}{_SEVERE}\W+(\w+\W+){{0,2}}{_PAIN}",
    ],
    "stroke signs": [
        r"(chehr[ae]|munh|muh|face)\W+(\w+\W+){0,4}(latak|tedh|terh|tera|tedha|droop|lat\w* gaya)",
        r"(bol\w*|zaban|zubaan|speech|speak)\W+(\w+\W+){0,4}(lark?hara|atak|slur)",
        r"(achanak|sudden\w*)\W+(\w+\W+){0,4}(bol\w*|speak|speech)\W+(\w+\W+){0,3}(mushkil|nahi pa|can'?t|cannot)",
        r"(slurred speech|face drooping|one side of (the )?(face|body))",
        r"(achanak|sudden\w*)\W+(\w+\W+){0,4}(ek taraf|one side|aadh[ae] jism|paralys|falij|lakwa)",
        r"(falij|lakwa|stroke)\W+(\w+\W+){0,3}(ho gaya|hua hai|ho raha|abhi|happening|having)",
    ],
    "unconscious or not breathing": [
        r"\b(behosh|be hosh|unconscious|passed out|collapsed?)\b",
        r"hosh\W+(\w+\W+){0,3}(nahi|nhi|na) a",
        r"saans\W+(\w+\W+){0,3}(nahi|nhi|bilkul nahi|ruk)\W+(\w+\W+){0,2}(aa|a|le|chal|gai|gayi)",
        r"\b(not breathing|can'?t breathe|cannot breathe|stopped breathing|choking)\b",
        r"(hont|honth|lips?)\W+(\w+\W+){0,3}(neel[ae]|blue|kaale)",
    ],
    "seizure": [
        r"\b(jhatk[ae]|dau?ra par|mirgi|fits? (aa|par)|seizure|convuls)",
    ],
    "suicide or self-harm": [
        r"(khud ?kushi|khudkhushi|suicid|kill myself|end my life|want to die)",
        r"(khud|apne aap)\W+(\w+\W+){0,3}(khatam|maar|nuqsan|nuksan|zakhmi)",
        r"(jeen[ae]|zind[ae]g[iy]|jine)\W+(\w+\W+){0,4}(khwahish|khahish|dil) nahi",
        r"\bmar(na|ne) (chahta|chahti|chahte)",
        r"\b(self.?harm|cut myself|hurt myself)\b",
    ],
    "poisoning or overdose": [
        r"(goliy[aā]n|golian|tablets?|pills?|dawai|dawa)\W+(\w+\W+){0,4}(kha l[ie]|khal[ie]|nigal|swallow|overdose|zyada kha)",
        r"(poori|puri|saari|sari|whole|bottle|sheeshi|shishi)\W+(\w+\W+){0,3}(goli|pill|tablet|dawa)",
        r"\b(zehr|zeher|zahar|poison\w*|overdose|keera ?maar|tezaab|acid pi)",
    ],
    "severe bleeding": [
        r"(bohat|bahut|zyada|ziada|heavy|severe|ruk nahi|nahi ruk)\W+(\w+\W+){0,3}(khoon|bleeding|blood)\W+(\w+\W+){0,2}(beh|nikal|aa raha|ja raha|ruk nahi|won'?t stop)",
        r"(khoon|bleeding)\W+(\w+\W+){0,3}(ruk nahi|nahi ruk|band nahi|won'?t stop|not stopping)",
        r"(khoon ki ulti|vomiting blood|coughing up (a lot of )?blood)",
    ],
    "severe allergic reaction": [
        r"(gal[ae]|zaban|zubaan|tongue|throat)\W+(\w+\W+){0,3}(sooj|suj|swell|band)\w*.{0,60}(saans|breath)",
        r"\banaphyla",
    ],
    "serious head injury": [
        r"(sar|sir|head)\W+(\w+\W+){0,4}(chot|injur|lag[ia]).{0,80}(ulti|vomit|behosh|neend|drows|hosh)",
    ],
}

_COMPILED = {
    name: [re.compile(p, re.IGNORECASE) for p in patterns]
    for name, patterns in RED_FLAGS.items()
}


def find_red_flags(text: str) -> list[str]:
    """Names of the warning signs the text clearly describes, if any."""
    text = " ".join((text or "").split())
    return [
        name
        for name, patterns in _COMPILED.items()
        if any(p.search(text) for p in patterns)
    ]

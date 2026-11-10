"""Prompts and tool schemas for card extraction (every value comes with a verbatim quote)."""
from typing import List

SYSTEM_PROMPT = (
    "You are a metadata-extraction component in a compliance pipeline. You read a "
    "natural-language card (an AI model card, data card, software component card or "
    "software user card) and extract only information that is explicitly present in "
    "the text you are given. For every extracted value you must supply an exact verbatim "
    "quote (a contiguous substring) copied character-for-character from the source text "
    "that supports it. Never infer, guess, or normalise a value that is not directly "
    "stated. If the source text does not support any value for a field, return an empty "
    "list for that field rather than inventing one.\n"
    + "In a list field, each item names exactly one concept. When the text lists several "
    "concepts (separated by commas, 'and', 'or' or 'and/or'), return one item per concept and "
    "repeat a shared word in each. For example (an illustration only, not from this card): "
    "'X and Y testing' gives two items, 'X testing' and 'Y testing'; 'A, B, and C' gives three "
    "items, 'A', 'B' and 'C'. Each of these items may use the same quote. Do not split a single "
    "established term that contains 'and', such as 'Monitoring and logging'."
)

_SECTION_INSTRUCTIONS = {
    "intended_use": (
        "Extract the model's / dataset's INTENDED (legitimate, documented) use types, "
        "usage domains, and intended user types."
    ),
    "misuse": (
        "Extract the model's / dataset's documented MISUSE use types, misuse domains, "
        "and misuser types -- i.e. uses the source explicitly warns against or flags as unsafe/out of scope."
    ),
    "bias": "Extract documented bias types and bias-mitigation types.",
    "risk": "Extract the documented overall risk severity, risk factors, and risk-mitigation types.",
}


def _source(source_text: str) -> str:
    return (
        "Only use the following source document. Do not use outside knowledge.\n"
        "--- SOURCE DOCUMENT START ---\n"
        f"{source_text}\n"
        "--- SOURCE DOCUMENT END ---\n"
    )


def _list_field_schema(description: str) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": {
            "type": "object",
            "required": ["value", "quote"],
            "additionalProperties": False,
            "properties": {
                "value": {"type": "string", "description": "one concept, in your own concise words (a list of concepts is several items)"},
                "quote": {"type": "string", "description": "exact verbatim substring copied from the source text that supports 'value'"},
            },
        },
    }


def _value_quote(description: str) -> dict:
    return {
        "type": "object",
        "required": ["value", "quote"],
        "additionalProperties": False,
        "properties": {
            "value": {"type": "string", "description": description},
            "quote": {"type": "string", "description": "exact verbatim substring copied from the source text that supports 'value'"},
        },
    }


# ---- AI model / data cards: one call per section ------------------------------

SECTIONS = ["intended_use", "misuse", "bias", "risk"]


def section_tool_schema(section: str) -> dict:
    if section in ("intended_use", "misuse"):
        # Defined, because without definitions a model put licence terms ("commercial use") in
        # domains and machines ("robots") in user types.
        fields = {
            "use_types": "what it is used for: a task or purpose (e.g. 'image classification'); not a sector or "
                         "subject area, not a kind of user, not a licence condition",
            "domains": "the sector or subject area it is applied in (e.g. 'healthcare', 'finance'); not a task, not a "
                       "kind of user, not a licence condition such as commercial or research use",
            "user_types": "kinds of people or roles who use it (e.g. 'clinicians'); not machines or systems",
        }
    elif section == "bias":
        fields = {"bias_types": "bias types", "mitigation_types": "bias-mitigation types"}
    elif section == "risk":
        fields = {"factors": "risk factors", "mitigation_types": "risk-mitigation types"}
    else:
        raise ValueError(f"unknown section {section}")
    properties = {name: _list_field_schema(desc) for name, desc in fields.items()}
    if section == "risk":
        properties = {"severity": _value_quote("overall risk severity in your own words, or empty string if not documented"), **properties}
    return {"type": "object", "required": list(properties), "additionalProperties": False, "properties": properties}


def build_section_prompt(node_label: str, section: str, source_text: str) -> str:
    """The model judges from the whole card whether the section is addressed at all;
    if not, it must return empty lists (and an empty severity) rather than guess."""
    return (
        f"Card type: {node_label}\n"
        f"Task: {_SECTION_INSTRUCTIONS[section]}\n\n"
        "If the document does not address this section at all, return empty lists "
        "(and an empty severity value/quote, if applicable) rather than guessing.\n"
        + _source(source_text)
    )


# ---- software component / user cards: one call each ---------------------------

def _choose_from(values: List[str]) -> str:
    return f" -- choose the closest match from: {', '.join(values)}; if none fits, use the card's own term" if values else ""


def component_tool_schema(function_types: List[str], role_types: List[str]) -> dict:
    """function_types / role_types: the reference + graph values offered to the model."""
    return {
        "type": "object",
        "required": ["functions", "access_roles", "accesses"],
        "additionalProperties": False,
        "properties": {
            "functions": _list_field_schema("function(s) this component performs" + _choose_from(function_types)),
            "access_roles": _list_field_schema("user roles allowed to access this component" + _choose_from(role_types)),
            "accesses": {
                "type": "array",
                "description": "data sources or AI models this component reads, writes, or uses",
                "items": {
                    "type": "object",
                    "required": ["reference", "element_type", "quote"],
                    "additionalProperties": False,
                    "properties": {
                        "reference": {"type": "string", "description": "the name the document uses for the data source or model, e.g. 'the Chronos datasets'"},
                        "element_type": {"type": "string", "enum": ["Data", "AI_Model"]},
                        "quote": {"type": "string", "description": "exact verbatim substring from the source text naming this reference"},
                    },
                },
            },
        },
    }


def user_tool_schema(role_types: List[str]) -> dict:
    return {
        "type": "object",
        "required": ["roles", "assigned_user"],
        "additionalProperties": False,
        "properties": {
            "roles": _list_field_schema("user role(s)" + _choose_from(role_types)),
            "assigned_user": _value_quote("the name of the other user assigned to this user (e.g. a supervisor), exactly as named in the document, or empty string if none/not documented"),
        },
    }


def build_component_prompt(source_text: str) -> str:
    return (
        "Card type: Software_Component\n"
        "Task: Extract this software component's function type(s), the user roles allowed "
        "to access it, and the data sources or AI models it reads, writes, or uses.\n\n"
        "If something is not addressed, return an empty list rather than guessing.\n"
        + _source(source_text)
    )


def build_user_prompt(source_text: str) -> str:
    return (
        "Card type: Software_User\n"
        "Task: Extract this software user's role(s) and the name of the other user assigned "
        "to them (empty string if none/not documented).\n\n"
        "If something is not addressed, return an empty list/string rather than guessing.\n"
        + _source(source_text)
    )


# ---- identity: the card's own name and organisation ------------------------------

def identity_tool_schema() -> dict:
    """core_name: another card may refer to this element by its bare name, without an
    organisation prefix or a boilerplate suffix ("Chronos datasets" for a card headed
    "autogluon Chronos datasets -- Dataset Card"); both names become aliases."""
    field = lambda desc: _value_quote(desc + " Empty string if not documented.")  # noqa: E731
    return {
        "type": "object",
        "required": ["element_name", "core_name", "organization_name"],
        "additionalProperties": False,
        "properties": {
            "element_name": field(
                "the name of the element this document documents (model/dataset/component/user), as written in the "
                "document, without a card-type descriptor such as '-- Model Card' or '-- Internal Software User Card' "
                "and without a repository path or id in brackets"
            ),
            "core_name": field(
                "the same element's bare descriptive name with any organization/publisher prefix and any "
                "trailing descriptor (e.g. '-- Internal Software Component Card') removed -- just the name "
                "another document would plausibly use to refer to it in passing. Same as element_name if "
                "there is nothing to remove."
            ),
            "organization_name": field("the organization that owns, develops, publishes, or authored this element, if stated"),
        },
    }


def build_identity_prompt(source_text: str) -> str:
    return (
        "Extract the element's own name (as headed), its bare core name (organization prefix "
        "and boilerplate suffix removed), and its owning/developing organization, if stated.\n"
        + _source(source_text)
    )



"""
A natural-language compliance question -> a rule (schema_graph.py). The model only
translates; it never writes Cypher and never decides a verdict.

Guards, because a small model can produce a plausible wrong rule:
  - schema and path validation, retried with the error shown to the model
  - every condition value must be mentioned in the question (or be a listed synonym)
  - a *MISUSE* relationship needs the word "misuse" in the question
  - k translations must agree exactly by majority, otherwise the question is refused
"""
import json
import re
from collections import Counter
from typing import Dict, List

from .. import config, vocabulary
from ..extraction.llm_client import extract_structured
from . import prompts, schema_graph

MAX_ATTEMPTS = config.MAX_REPAIR_RETRIES + 1
DISAGREEMENT_THRESHOLD = 0.6  # same majority threshold as the card extraction (C3)


class RegulatoryTranslationError(Exception):
    """No rule could be produced that passes every guard; nothing is evaluated."""


def _normal(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def unsupported_values(rule: dict, question: str) -> List[str]:
    """A condition value the question never mentions (nor a synonym of it) is invented."""
    text = f" {_normal(question)} "
    bad = []
    for block in schema_graph.RULE_BLOCKS:
        for t in rule.get(block) or []:
            value, node = t["targetValue"], t["targetNode"]
            synonyms = vocabulary.VOCABULARIES.get(node, {}).get("synonyms", {})
            candidates = [value] + [k for k, v in synonyms.items() if v == value]
            if not any(f" {_normal(c)} " in text for c in candidates):
                bad.append(f"{block}: value {value!r} for {node} is not mentioned in the requirement text")
    return bad


def unsupported_qualifiers(rule: dict, question: str) -> List[str]:
    """Seen live: 'intended use domain' translated 3 of 3 times into a MISUSE relationship,
    which flips the meaning and passes every other check."""
    if "misuse" in _normal(question):
        return []
    return [f"{block}: relationship {t['targetRelationship']} is about misuse, but the requirement text never says misuse"
            for block in schema_graph.RULE_BLOCKS for t in rule.get(block) or [] if "MISUSE" in t["targetRelationship"]]


def _canonicalize(rule: dict) -> dict:
    """Condition values in the reference spelling where one exists (graph values are matched again at evaluation)."""
    for block in schema_graph.RULE_BLOCKS:
        for t in rule.get(block) or []:
            if t.get("targetNode") in vocabulary.VOCABULARIES:
                t["targetValue"] = vocabulary.canonicalize(t["targetNode"], t["targetValue"])
    return rule


def translate_rule(question: str, known_values: Dict[str, List[str]]) -> dict:
    """One translation, retried with the validation error up to MAX_ATTEMPTS times.
    known_values (value-node label -> values present in the graph) grounds targetValue."""
    prior_error = None
    for _ in range(MAX_ATTEMPTS):
        try:
            rule = extract_structured(prompts.RULE_SYSTEM_PROMPT, prompts.build_rule_user_prompt(question, known_values),
                                      prompts.rule_tool_schema(), tool_name="emit_rule", prior_error=prior_error)
        except Exception as exc:  # e.g. the local model did not return a tool call
            prior_error = str(exc)
            continue
        errors = schema_graph.validate_rule(rule)
        if not errors:
            rule = _canonicalize(rule)
            errors = unsupported_values(rule, question) + unsupported_qualifiers(rule, question)
        if not errors:
            return rule
        prior_error = "; ".join(errors)
    raise RegulatoryTranslationError(f"could not produce a valid rule after {MAX_ATTEMPTS} attempts: {prior_error}")


def _signature(rule: dict) -> str:
    return json.dumps({"analysisNode": rule["analysisNode"],
                       **{b: sorted(json.dumps(t, sort_keys=True) for t in rule.get(b) or []) for b in schema_graph.RULE_BLOCKS}},
                      sort_keys=True)


def translate_rule_consistent(question: str, known_values: Dict[str, List[str]], k: int = 3) -> dict:
    """Translate k times; accept a rule only if a majority of the runs agree exactly."""
    rules = []
    for _ in range(k):
        try:
            rules.append(translate_rule(question, known_values))
        except RegulatoryTranslationError:
            pass
    if not rules:
        raise RegulatoryTranslationError(f"no valid translation in {k} runs")
    signature, votes = Counter(_signature(r) for r in rules).most_common(1)[0]
    if votes / k < DISAGREEMENT_THRESHOLD:
        raise RegulatoryTranslationError(f"translations disagree ({votes}/{k} runs agree) -- reword the question")
    return next(r for r in rules if _signature(r) == signature)

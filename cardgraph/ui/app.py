"""
The interface.   streamlit run cardgraph/ui/app.py

Cards: every card in the graph with its latest version and C1/C2/C3; add a card;
add a new version; set or clear the end of a card's validity.
Compliance check: a question is translated into a rule, shown, and evaluated only
after confirmation, against the card versions valid now or at the end of a picked day.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from cardgraph import cards  # noqa: E402
from cardgraph.compliance import chat  # noqa: E402
from cardgraph.compliance.schema_graph import describe_rule  # noqa: E402
from cardgraph.graph.store import GraphStore  # noqa: E402
from cardgraph.text import card_text  # noqa: E402
from cardgraph.times import end_of_day, now_iso  # noqa: E402

CARDS, CHECK = "Cards", "Compliance check"
TYPE_BY_TITLE = {title: label for label, title in cards.TYPE_TITLES.items()}


@st.cache_resource
def get_store():
    store = GraphStore()
    store.ensure_schema()
    return store


@st.cache_resource
def get_runner():
    return chat.make_runner(chat.connect())


# ---- cards ----------------------------------------------------------------------

def _uploaded_or_typed(upload_key: str, text_key: str) -> str:
    upload = st.session_state.get(upload_key)
    if upload is not None:
        return card_text(upload.getvalue().decode("utf-8"), upload.name)
    return st.session_state.get(text_key) or ""


def _report(result: cards.AddResult) -> dict:
    m = result.metrics
    return {"ok": True, "text": f"Added {result.card_id} version {result.version_label}.", "metrics": {
        "C1 schema valid": m["c1_valid"], "C1 new terms": ", ".join(m["c1_new_terms"]) or "none",
        "C2 claims with a quote found": m["c2_claims"], "C2 claims dropped (quote not found)": m["c2_unsupported"],
        "C3 agreement across runs": "n/a" if m["c3_agreement"] is None else m["c3_agreement"],
    }, "warnings": result.warnings}


def _add(card_type: str, card_id: str, label_key: str, upload_key: str, text_key: str) -> None:
    try:
        with st.spinner("Extracting and checking the card (this can take a few minutes)..."):
            result = cards.add_version(get_store(), TYPE_BY_TITLE[card_type], card_id, st.session_state.get(label_key) or "",
                                       _uploaded_or_typed(upload_key, text_key))
        st.session_state.message = _report(result)
    except cards.CardError as exc:
        st.session_state.message = {"ok": False, "text": str(exc)}


def add_card() -> None:
    _add(st.session_state.new_type, st.session_state.get("new_id") or "", "new_label", "new_file", "new_text")


def add_new_version() -> None:
    card_id = st.session_state.selected_card
    card_type = cards.TYPE_TITLES[get_store().card_index()[card_id]["label"]]
    _add(card_type, card_id, "next_label", "next_file", "next_text")


def _set_end(valid_to) -> None:
    card_id = st.session_state.selected_card
    try:
        version_id = cards.set_valid_to(get_store(), card_id, valid_to)
        what = f"ends at {valid_to}" if valid_to else "has no end date (valid)"
        st.session_state.message = {"ok": True, "text": f"{version_id} {what}."}
    except cards.CardError as exc:
        st.session_state.message = {"ok": False, "text": str(exc)}


def end_now() -> None:
    _set_end(now_iso())


def end_on_day() -> None:
    _set_end(end_of_day(st.session_state.end_day))


def clear_end() -> None:
    _set_end(None)


def cards_page() -> None:
    st.title("Cards")
    message = st.session_state.pop("message", None)
    if message:
        (st.success if message["ok"] else st.error)(message["text"])
        for name, value in message.get("metrics", {}).items():
            st.text(f"{name}: {value}")
        for warning in message.get("warnings", []):
            st.warning(warning)

    store = get_store()
    rows = store.list_cards()
    now = now_iso()
    if rows:
        st.dataframe([{
            "Type": cards.TYPE_TITLES[r["type"]], "Card": r["card_id"], "Name": r["name"], "Latest version": r["version"],
            "Versions": r["versions"], "Valid from": r["valid_from"], "Valid to": r["valid_to"] or "",
            "Status": cards.status(r["valid_from"], r["valid_to"], now), "C1 valid": r["c1_valid"],
            "C2 claims / dropped": f"{r['c2_claims']} / {r['c2_unsupported']}",
            "C3 agreement": "" if r["c3_agreement"] is None else r["c3_agreement"],
        } for r in rows], hide_index=True)
    else:
        st.info("No cards in the graph yet. Add one below, or load the corpus folder: python -m cardgraph.load_corpus")

    with st.expander("Add a card", expanded=not rows):
        with st.form("add_card", clear_on_submit=False):
            st.selectbox("Type", list(TYPE_BY_TITLE), key="new_type")
            st.text_input("Card id (lowercase letters, digits, underscores)", key="new_id")
            st.text_input("Version label (e.g. 1, 3.7, 2026)", key="new_label")
            st.file_uploader("Card file (.md is cleaned, .txt is used as written)", type=["md", "txt"], key="new_file")
            st.text_area("...or paste the card text", key="new_text", height=200)
            st.form_submit_button("Add card", on_click=add_card)

    if not rows:
        return
    st.subheader("Manage a card")
    # Select by card id and look the row up on every run, so the details are never a stale copy.
    by_id = {r["card_id"]: r for r in rows}
    card_id = st.selectbox("Card", list(by_id), format_func=lambda i: f"{i} ({cards.TYPE_TITLES[by_id[i]['type']]})", key="selected_card")
    row = by_id[card_id]
    st.dataframe([{
        "Version": v["label"], "Valid from": v["valid_from"], "Valid to": v["valid_to"] or "", "Source": v.get("source", ""),
        "C1 valid": v.get("c1_valid"), "C2 claims / dropped": f"{v.get('c2_claims')} / {v.get('c2_unsupported')}",
        "C3 agreement": "" if v.get("c3_agreement") is None else v["c3_agreement"],
    } for v in store.versions(row["element_id"])], hide_index=True)

    st.caption(f"Validity of the latest version ({row['version']}): {cards.status(row['valid_from'], row['valid_to'], now)}")
    end_col, day_col, clear_col = st.columns(3)
    end_col.button("End now", on_click=end_now)
    day_col.date_input("End at the end of", value=date.today(), key="end_day")
    day_col.button("Set this end date", on_click=end_on_day)
    clear_col.button("Clear the end date", on_click=clear_end)

    with st.expander("Add a new version"):
        with st.form("add_version", clear_on_submit=False):
            st.text_input("New version label (must not exist for this card)", key="next_label")
            st.file_uploader("Card file (.md is cleaned, .txt is used as written)", type=["md", "txt"], key="next_file")
            st.text_area("...or paste the card text", key="next_text", height=200)
            st.form_submit_button("Add version", on_click=add_new_version)


# ---- compliance check -----------------------------------------------------------

def say(role: str, kind: str, **fields) -> None:
    st.session_state.messages.append({"role": role, "kind": kind, **fields})


def current_asof() -> str:
    return now_iso() if st.session_state.get("use_now", True) else end_of_day(st.session_state.day)


def evaluate_pending_rule() -> None:
    say("assistant", "result", result=chat.check_rule(get_runner(), st.session_state.pending_rule, current_asof()))
    st.session_state.pending_rule = None


def discard_pending_rule() -> None:
    st.session_state.pending_rule = None
    say("assistant", "text", text="Rule discarded.")


def render_result(r) -> None:
    {"MET": st.success, "NOT_MET": st.error, "NO_MATCH": st.info}[r.status](chat.headline(r))
    st.caption(f"as of {r.asof}")
    if r.violators:
        st.dataframe([{"element": v["element"], "version": v["version"]} for v in r.violators], hide_index=True)
        for v in r.violators:
            with st.expander(f"Source quotes for {v['element']}"):
                for e in v["evidence"] or []:
                    st.text(f"{e['block']}: {e['condition']}\n\"{e['quote']}\"")
                if not v["evidence"]:
                    st.text("No quote: the element fails because a required condition is absent.")
    if r.not_yet_valid or r.ended:
        st.caption(f"Not part of this check at this time: {r.not_yet_valid} not yet valid, {r.ended} ended.")
    for note in r.notes:
        st.caption(f"Note: {note}")
    for warning in r.warnings:
        st.warning(warning)


def render_message(m: dict) -> None:
    with st.chat_message(m["role"]):
        if m["kind"] == "text":
            st.text(m["text"])
        elif m["kind"] == "rule":
            st.text("I read your question as this rule. Please check it before it is evaluated:")
            st.code(describe_rule(m["rule"]), language=None)
            with st.expander("Rule as data"):
                st.json(m["rule"])
        else:
            render_result(m["result"])


def check_page() -> None:
    st.title("Compliance check")
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("pending_rule", None)
    with st.sidebar:
        st.checkbox("Use the current time", value=True, key="use_now")
        if not st.session_state.use_now:
            st.date_input("As of (end of this day, UTC)", value=date.today(), key="day")
        st.caption("Card versions that are not valid at that moment do not take part in the check.")

    question = st.chat_input("Describe a requirement or ask a compliance question")
    if question:
        say("user", "text", text=question)
        try:
            with st.spinner("Translating your question into a rule..."):
                rule = chat.propose_rule(question, chat.known_values(get_runner()))
            st.session_state.pending_rule = rule
            say("assistant", "rule", rule=rule)
        except Exception as exc:  # unusable input, or no trusted rule (guards / disagreement)
            st.session_state.pending_rule = None
            say("assistant", "text", text=f"I could not turn that into a rule I trust: {exc}")

    for message in st.session_state.messages:
        render_message(message)
    if st.session_state.pending_rule:
        confirm, discard = st.columns(2)
        confirm.button("Evaluate this rule", on_click=evaluate_pending_rule)
        discard.button("Discard", on_click=discard_pending_rule)


st.set_page_config(page_title="Metadata card graph", layout="wide")
page = st.sidebar.radio("Page", [CARDS, CHECK])
if page == CARDS:
    cards_page()
else:
    check_page()

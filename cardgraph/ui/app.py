"""
The interface.   streamlit run cardgraph/ui/app.py

Cards: every card (a static document) with C1/C2/C3; add a card (refused when the card id
exists); remove a card (refused while a system links to it).
Systems: create a system; link cards to it for a period (the only validity; periods of
one card in one system must not overlap);
end, reopen or remove a link; the change history.
Compliance check: a question is translated into a rule, shown, and evaluated only after
confirmation, either against what the systems use at a moment or against every card.

Dates are hidden for now (the paper evaluates no date-based checks): links are shown and checked as they
are in use now, a new link starts now with no end, and there is no end/reopen, change history or "as of"
day. Set CARDGRAPH_SHOW_DATES=1 to show them again; the graph keeps the dates either way.
"""
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from cardgraph import cards, systems  # noqa: E402
from cardgraph.compliance import chat  # noqa: E402
from cardgraph.compliance.schema_graph import describe_rule  # noqa: E402
from cardgraph.graph.store import GraphStore  # noqa: E402
from cardgraph.text import card_text  # noqa: E402
from cardgraph.times import end_of_day, now_iso  # noqa: E402

CARDS, SYSTEMS, CHECK = "Cards", "Systems", "Compliance check"
TYPE_BY_TITLE = {title: label for label, title in cards.TYPE_TITLES.items()}
SHOW_DATES = os.environ.get("CARDGRAPH_SHOW_DATES") == "1"
AT_A_MOMENT = "What systems use at a moment" if SHOW_DATES else "What the systems use"
CATALOG = "Every card (catalog)"
ALL_SYSTEMS = "All systems"


@st.cache_resource
def get_store():
    store = GraphStore()
    store.ensure_schema()
    return store


@st.cache_resource
def get_runner():
    return chat.make_runner(chat.connect())


def say_ok(text: str, **extra) -> None:
    st.session_state.message = {"ok": True, "text": text, **extra}


def say_error(text: str) -> None:
    st.session_state.message = {"ok": False, "text": text}


def show_message() -> None:
    message = st.session_state.pop("message", None)
    if message:
        (st.success if message["ok"] else st.error)(message["text"])
        for name, value in message.get("metrics", {}).items():
            st.text(f"{name}: {value}")
        for warning in message.get("warnings", []):
            st.warning(warning)


def day_start(day: date) -> str:
    return systems.to_iso(day.isoformat())


# ---- cards ----------------------------------------------------------------------

def _uploaded_or_typed(upload_key: str, text_key: str) -> str:
    upload = st.session_state.get(upload_key)
    if upload is not None:
        return card_text(upload.getvalue().decode("utf-8"), upload.name)
    return st.session_state.get(text_key) or ""


def add_card() -> None:
    try:
        with st.spinner("Extracting and checking the card (this can take a few minutes)..."):
            r = cards.add_card(get_store(), TYPE_BY_TITLE[st.session_state.new_type], st.session_state.get("new_id") or "",
                               _uploaded_or_typed("new_file", "new_text"))
    except cards.CardError as exc:
        say_error(str(exc))
        return
    m = r.metrics
    say_ok(f"Added {r.card_id}. Link it to a system on the Systems page to use it.", metrics={
        "C1 schema valid": m["c1_valid"], "C1 new terms": ", ".join(m["c1_new_terms"]) or "none",
        "C2 claims with a quote found": m["c2_claims"], "C2 claims dropped (quote not found)": m["c2_unsupported"],
        "C3 agreement across runs": "n/a" if m["c3_agreement"] is None else m["c3_agreement"],
    }, warnings=r.warnings)


def remove_card() -> None:
    try:
        cards.delete_card(get_store(), st.session_state.selected_card)
        say_ok(f"Removed card {st.session_state.selected_card}.")
    except cards.CardError as exc:
        say_error(str(exc))


def cards_page() -> None:
    st.title("Cards")
    st.caption("A card is a static document. When and where it is used is set on the Systems page.")
    show_message()
    store = get_store()
    rows = store.list_cards()
    if rows:
        st.dataframe([{
            "Type": cards.TYPE_TITLES[r["type"]], "Card": r["card_id"], "Name": r["name"], "Organisation": r["organization"] or "",
            "Added": r["added_at"], "Used in systems": r["systems"], "C1 valid": r["c1_valid"],
            "C2 claims / dropped": f"{r['c2_claims']} / {r['c2_unsupported']}",
            "C3 agreement": "" if r["c3_agreement"] is None else r["c3_agreement"],
        } for r in rows], hide_index=True)
    else:
        st.info("No cards in the graph yet. Add one below, or load the corpus folder: python -m cardgraph.load_corpus")

    with st.expander("Add a card", expanded=not rows):
        with st.form("add_card", clear_on_submit=False):
            st.selectbox("Type", list(TYPE_BY_TITLE), key="new_type")
            st.text_input("Card id (lowercase letters, digits, underscores; must not exist yet)", key="new_id")
            st.file_uploader("Card file (.md is cleaned, .txt is used as written)", type=["md", "txt"], key="new_file")
            st.text_area("...or paste the card text", key="new_text", height=200)
            st.form_submit_button("Add card", on_click=add_card)

    if not rows:
        return
    st.subheader("Remove a card")
    by_id = {r["card_id"]: r for r in rows}
    st.selectbox("Card", list(by_id), format_func=lambda i: f"{i} ({cards.TYPE_TITLES[by_id[i]['type']]})", key="selected_card")
    st.checkbox("I understand that removing cannot be undone", key="confirm_remove")
    st.button("Remove this card", on_click=remove_card, disabled=not st.session_state.get("confirm_remove", False))
    st.caption("Refused while a system links to the card.")


# ---- systems --------------------------------------------------------------------

def create_system() -> None:
    try:
        systems.create_system(get_store(), st.session_state.get("new_system") or "", st.session_state.get("new_system_org") or "")
        say_ok(f"Created system {st.session_state.new_system}.")
    except systems.LinkError as exc:
        say_error(str(exc))


def add_link() -> None:
    if SHOW_DATES:
        start = day_start(st.session_state.link_from)
        end = None if st.session_state.link_open else day_start(st.session_state.link_to)
    else:  # dates hidden: the link starts now and has no end
        start, end = now_iso(), None
        in_use = {l["card_id"] for l in get_store().system_links(st.session_state.selected_system)
                  if systems.link_status(l["valid_from"], l["valid_to"], start) == "in use"}
        if st.session_state.link_card in in_use:
            say_error(f"{st.session_state.link_card} is already linked to this system.")
            return
    try:
        systems.add_link(get_store(), st.session_state.selected_system, st.session_state.link_card, start, end)
        say_ok(f"Linked {st.session_state.link_card}.")
    except systems.LinkError as exc:
        say_error(str(exc))


def _set_link_end(valid_to) -> None:
    try:
        systems.set_link_end(get_store(), st.session_state.selected_system, st.session_state.selected_link, valid_to)
        say_ok(f"The link now {'ends at ' + valid_to if valid_to else 'has no end (still in use)'}.")
    except systems.LinkError as exc:
        say_error(str(exc))


def end_link_now() -> None:
    _set_link_end(now_iso())


def end_link_on_day() -> None:
    _set_link_end(day_start(st.session_state.link_end_day))


def reopen_link() -> None:
    _set_link_end(None)


def remove_link() -> None:
    try:
        systems.remove_link(get_store(), st.session_state.selected_system, st.session_state.selected_link)
        say_ok("Removed the link.")
    except systems.LinkError as exc:
        say_error(str(exc))


def systems_page() -> None:
    st.title("Systems")
    st.caption("A link says that a system uses a card from a start date until an end date "
               "(no end = still in use). Dates are days in UTC; the end day itself is no longer covered."
               if SHOW_DATES else "A link says that a system uses a card.")
    show_message()
    store = get_store()
    all_systems = store.list_systems()
    with st.expander("Create a system", expanded=not all_systems):
        with st.form("create_system"):
            st.text_input("System name", key="new_system")
            st.text_input("Owning organisation", key="new_system_org")
            st.form_submit_button("Create system", on_click=create_system)
    if not all_systems:
        return
    by_id = {s["system_id"]: s for s in all_systems}
    system_id = st.selectbox("System", list(by_id), format_func=lambda i: f"{by_id[i]['name']} ({by_id[i]['organization']})",
                             key="selected_system")
    links = store.system_links(system_id)
    now = now_iso()
    if not SHOW_DATES:  # only the links in use now
        links = [l for l in links if systems.link_status(l["valid_from"], l["valid_to"], now) == "in use"]
    if links:
        st.dataframe([{"Card": l["card_id"], "Type": cards.TYPE_TITLES[l["type"]],
                       **({"From": l["valid_from"], "To": l["valid_to"] or "",
                           "Status": systems.link_status(l["valid_from"], l["valid_to"], now)} if SHOW_DATES else {})}
                      for l in links], hide_index=True)
    else:
        st.info("This system links to no card yet.")

    index = store.card_index()
    with st.expander("Link a card", expanded=not links):
        if not index:
            st.info("Add cards first (Cards page).")
        else:
            st.selectbox("Card", sorted(index), key="link_card")
            if SHOW_DATES:
                st.date_input("From (start of this day, UTC)", value=date.today(), key="link_from")
                st.checkbox("Still in use (no end)", value=True, key="link_open")
                if not st.session_state.get("link_open", True):
                    st.date_input("To (the link ends when this day starts)", value=date.today(), key="link_to")
            st.button("Add link", on_click=add_link)

    if links:
        with st.expander("Change a link"):
            by_link = {l["link_id"]: l for l in links}
            st.selectbox("Link", list(by_link), key="selected_link",
                         format_func=lambda i: f"{by_link[i]['card_id']} from {by_link[i]['valid_from']}"
                         if SHOW_DATES else by_link[i]["card_id"])
            if SHOW_DATES:
                now_col, day_col, open_col = st.columns(3)
                now_col.button("End now", on_click=end_link_now)
                day_col.date_input("End when this day starts (UTC)", value=date.today(), key="link_end_day")
                day_col.button("Set this end", on_click=end_link_on_day)
                open_col.button("Clear the end (still in use)", on_click=reopen_link)
            st.checkbox("I understand that removing a link cannot be undone", key="confirm_link_remove")
            st.button("Remove this link", on_click=remove_link, disabled=not st.session_state.get("confirm_link_remove", False))

    if not SHOW_DATES:
        return
    with st.expander("Change history"):
        entries = store.audit(system_id)
        if entries:
            st.dataframe([{"When": e["at"], "Change": e["action"], "Card": e["card_id"],
                           "Before": e["before"] or "", "After": e["after"] or ""} for e in entries], hide_index=True)
        else:
            st.caption("No changes recorded yet.")


# ---- compliance check -----------------------------------------------------------

def say(role: str, kind: str, **fields) -> None:
    st.session_state.messages.append({"role": role, "kind": kind, **fields})


def evaluate_pending_rule() -> None:
    catalog = st.session_state.get("check_mode", AT_A_MOMENT) == CATALOG
    system = st.session_state.get("check_system", ALL_SYSTEMS)
    use_now = not SHOW_DATES or st.session_state.get("use_now", True)
    asof = None if catalog else (now_iso() if use_now else end_of_day(st.session_state.day))
    try:
        result = chat.check_rule(get_runner(), st.session_state.pending_rule, "catalog" if catalog else "systems", asof,
                                 None if catalog or system == ALL_SYSTEMS else system)
        say("assistant", "result", result=result, system_name=st.session_state.get("check_system_name"))
    except chat.UnsupportedRule as exc:
        say("assistant", "text", text=f"I cannot check that rule here: {exc}")
    st.session_state.pending_rule = None


def discard_pending_rule() -> None:
    st.session_state.pending_rule = None
    say("assistant", "text", text="Rule discarded.")


def render_result(r, system_name=None) -> None:
    {"MET": st.success, "NOT_MET": st.error, "NOT_DOCUMENTED": st.warning, "NO_MATCH": st.info}[r.status](chat.headline(r))
    st.caption("every card (catalog)" if r.mode == "catalog"
               else f"as of {r.asof}, {system_name or 'all systems'}" if SHOW_DATES else system_name or "all systems")
    for heading, rows, absent in (("Violate the requirement", r.violators,
                                    "No quote: the element fails because a required condition is absent."),
                                   ("Meet the requirement", r.satisfying,
                                    "No quote."),
                                   ("Not documented (the card says nothing about it; nothing decided)", r.not_documented,
                                    "No quote: the card is silent on the attribute the requirement is about.")):
        if not rows:
            continue
        st.markdown(f"**{heading}**")
        st.dataframe([{"card": v["element"], **({"system": v["system"]} if r.mode == "systems" else {})}
                      for v in rows], hide_index=True)
        for v in rows:
            title = v["element"] + (f" in {v['system']}" if v.get("system") else "")
            with st.expander(f"Source quotes for {title}"):
                for e in v["evidence"] or []:
                    label = "states (not the forbidden value)" if e["block"] == "documented" else e["block"]
                    st.text(f"{label}: {e['condition']}\n\"{e['quote']}\"")
                if not v["evidence"]:
                    st.text(absent)
    if r.silent_on_applies_to:
        st.caption(f"{r.silent_on_applies_to} card(s) state nothing about what the requirement applies to, so whether "
                   "it applies to them is unknown; they were not checked.")
    if SHOW_DATES and (r.not_yet_valid or r.ended):
        st.caption(f"Linked but not in use at this moment: {r.not_yet_valid} not started yet, {r.ended} ended.")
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
            render_result(m["result"], m.get("system_name"))


def check_page() -> None:
    st.title("Compliance check")
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("pending_rule", None)
    run = get_runner()
    with st.sidebar:
        mode = st.radio("Check against", [AT_A_MOMENT, CATALOG], key="check_mode")
        if mode == AT_A_MOMENT:
            names = {s["system_id"]: s["name"] for s in chat.systems(run)}
            choice = st.selectbox("System", [ALL_SYSTEMS] + list(names), format_func=lambda i: names.get(i, i), key="check_system")
            st.session_state.check_system_name = names.get(choice)
            if SHOW_DATES:
                st.checkbox("Use the current time", value=True, key="use_now")
                if not st.session_state.use_now:
                    st.date_input("As of (end of this day, UTC)", value=date.today(), key="day")
            st.caption("Only cards a system uses at that moment take part." if SHOW_DATES
                       else "Only cards a system uses take part.")
        else:
            st.caption("Every card takes part, whether or not a system uses it.")

    question = st.chat_input("Describe a requirement or ask a compliance question")
    if question:
        say("user", "text", text=question)
        try:
            with st.spinner("Translating your question into a rule..."):
                rule = chat.propose_rule(question, chat.known_values(run))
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
page = st.sidebar.radio("Page", [CARDS, SYSTEMS, CHECK])
if page == CARDS:
    cards_page()
elif page == SYSTEMS:
    systems_page()
else:
    check_page()

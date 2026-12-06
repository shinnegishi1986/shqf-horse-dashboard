#!/usr/bin/env python3
# scripts/make-form-stylish.py
#
# Requires scripts/notes-feature.py.
# Notes become Microsoft Forms-inspired: form header card, numbered question cards,
# touch-sized option cards, teal accent, and an alternatives builder with
# + Add option, remove buttons, and 4 starting options.
# Replaces only the Notes Questions tab, Fill note tab, and Notes page wrapper.
#
# Stop Streamlit before running: python scripts/make-form-stylish.py app.py
# Creates a verified timestamped app.py backup. Database records are not changed.
HELPERS = r'''# NOTES_FORMS_STYLE_V1
_NTS_CSS = """<style>
.st-key-nts_page [data-testid="stTabs"] button[role="tab"]{min-height:3rem;font-weight:600;}
.st-key-nts_page [data-testid="stTabs"] button[aria-selected="true"]{color:#00a38d;}
.st-key-nts_page [data-baseweb="tab-highlight"]{background-color:#00a38d;}
.st-key-nts_page [data-testid="stForm"]{border:1px solid rgba(128,128,128,.35);border-top:6px solid #008272;border-radius:10px;padding:1.1rem;}
.st-key-nts_page [class*="st-key-nts_card_"]{border:1px solid rgba(128,128,128,.35);border-left:6px solid #008272;border-radius:10px;padding:1rem 1.1rem;margin-bottom:.8rem;background:var(--secondary-background-color);}
.st-key-nts_page [data-testid="stRadio"] [role="radiogroup"]{gap:.45rem;}
.st-key-nts_page [data-testid="stRadio"] label[data-baseweb="radio"]{border:1px solid rgba(128,128,128,.4);border-radius:8px;padding:.7rem .9rem;min-height:3rem;width:100%;margin:0;align-items:center;}
.st-key-nts_page [data-testid="stRadio"] label[data-baseweb="radio"]:hover{background:rgba(0,130,114,.14);}
.st-key-nts_page [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked){border-color:#008272;background:rgba(0,130,114,.22);}
.st-key-nts_page button[kind="primary"]{background-color:#008272;border-color:#008272;color:#fff;border-radius:8px;min-height:3rem;}
.st-key-nts_page button[kind="primary"]:hover{background-color:#006b5e;border-color:#006b5e;}
.st-key-nts_page button[kind="secondary"]{border-radius:8px;min-height:3rem;}
.st-key-nts_page [data-testid="stTextInput"] input,.st-key-nts_page [data-testid="stTextArea"] textarea{border-radius:6px;}
.st-key-nts_page [class*="st-key-nts_alt_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;align-items:center;gap:.5rem;}
.st-key-nts_page [class*="st-key-nts_alt_"] [data-testid="stColumn"]{min-width:0 !important;}
.nts-dot{width:1.15rem;height:1.15rem;border:2px solid rgba(128,128,128,.8);border-radius:50%;margin:auto;}
.nts-header{border:1px solid rgba(128,128,128,.35);border-top:8px solid #008272;border-radius:10px;padding:1.2rem 1.3rem;margin:.25rem 0 1rem;background:var(--secondary-background-color);}
.nts-header h2{margin:0 0 .35rem;padding:0;font-size:1.6rem;}
.nts-header p{margin:.25rem 0 0;opacity:.8;}
</style>"""


def _nts_add_option(prefix, maximum):
    key = prefix + "_count"
    count = int(st.session_state.get(key, 4))
    if count < maximum:
        st.session_state[key] = count + 1


def _nts_remove_option(prefix, index, minimum):
    key = prefix + "_count"
    count = int(st.session_state.get(key, minimum))
    if count <= minimum or not 0 <= index < count:
        return
    for position in range(index, count - 1):
        st.session_state[f"{prefix}_opt_{position}"] = st.session_state.get(f"{prefix}_opt_{position + 1}", "")
    st.session_state.pop(f"{prefix}_opt_{count - 1}", None)
    st.session_state[key] = count - 1


def _nts_alternatives_editor(prefix, kind, initial=None, default_count=4, minimum=2, maximum=20):
    count_key = prefix + "_count"
    if count_key not in st.session_state:
        values = [str(value) for value in (initial or [])]
        start = len(values) if values else default_count
        start = min(maximum, max(minimum, start))
        st.session_state[count_key] = start
        for index in range(start):
            st.session_state[f"{prefix}_opt_{index}"] = values[index] if index < len(values) else ""
    count = min(maximum, max(minimum, int(st.session_state[count_key])))
    st.session_state[count_key] = count
    values = []
    with st.container(key=f"nts_alt_{kind}"):
        for index in range(count):
            dot_column, field_column, remove_column = st.columns([1, 9, 2], vertical_alignment="center")
            with dot_column:
                st.markdown('<div class="nts-dot"></div>', unsafe_allow_html=True)
            with field_column:
                values.append(st.text_input(
                    f"Option {index + 1}", key=f"{prefix}_opt_{index}", max_chars=120,
                    placeholder=f"Option {index + 1}", label_visibility="collapsed",
                ))
            with remove_column:
                st.button("✕", key=f"{prefix}_remove_{index}", disabled=count <= minimum,
                          help="Remove option", on_click=_nts_remove_option, args=(prefix, index, minimum))
        st.button("＋ Add option", key=prefix + "_add", disabled=count >= maximum,
                  on_click=_nts_add_option, args=(prefix, maximum))
        st.caption(f"{count} of {maximum} options")
    return values


def _nts_header_card(title, description, question_count):
    import html
    body = f"<h2>{html.escape(str(title))}</h2>"
    if description:
        body += "<p>" + html.escape(str(description)).replace("\r", "").replace("\n", "<br>") + "</p>"
    body += f"<p>{question_count} questions · <span style=\"color:#e5484d\">*</span> Required</p>"
    st.markdown(f'<div class="nts-header">{body}</div>', unsafe_allow_html=True)


def _nts_question_title(number, text):
    st.markdown(f"**{number}. {_nt_plain(text)}** :red[\\*]")


def _nts_type_caption(question_type):
    st.caption("Choose one" if question_type == "choice" else "Written answer")


def _nts_preview(question, key):
    with st.container(key="nts_card_preview"):
        st.caption("Preview")
        _nts_question_title(1, question["text"])
        if question["type"] == "choice":
            st.radio("Preview", question["options"], index=None, disabled=True, key=key,
                     label_visibility="collapsed", format_func=_nt_plain)
        else:
            st.text_area("Preview", disabled=True, placeholder="Enter your answer", key=key,
                         label_visibility="collapsed", height=90)
'''
QUESTIONS_TAB = r'''def _nt_questions_tab(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_questions_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        questions = _nt_load_questions(conn, owner)
    type_labels = {"choice": "Choice (alternatives)", "text": "Text (written answer)"}
    with st.container(key="nts_card_new_question"):
        st.markdown("**New question**")
        text = st.text_input("Question", key=f"{prefix}new_text_{rev}", max_chars=300,
                             placeholder="Enter your question")
        question_type = st.radio("Answer type", list(_NT_TYPES), format_func=type_labels.get,
                                 horizontal=True, key=f"{prefix}new_type_{rev}")
        if question_type == "choice":
            options = _nts_alternatives_editor(f"{prefix}new_{rev}", "new")
        else:
            options = []
            st.caption("Respondents will type a written answer.")
        add_clicked = st.button("Add question", type="primary", width="stretch", key=f"{prefix}add_{rev}")
    if add_clicked:
        try:
            _nt_save_question(text, question_type, options)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the question.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, "Question added.")
            st.rerun()
    if not questions:
        st.info("No questions registered yet.")
        return
    st.dataframe(
        [{"Question": q["text"], "Type": type_labels[q["type"]], "Alternatives": " | ".join(q["options"]),
          "Used in notes": q["uses"]} for q in questions],
        width="stretch", hide_index=True,
    )
    lookup = {q["id"]: q for q in questions}
    select_key = prefix + "edit_select"
    _nt_apply_pending(prefix, select_key)
    if select_key in st.session_state and st.session_state[select_key] not in lookup:
        st.session_state[select_key] = None
    selected = st.selectbox("Edit or delete a question", list(lookup), index=None, key=select_key,
                            format_func=lambda item: lookup[item]["text"], placeholder="Choose a question")
    if selected is None:
        return
    question = lookup[selected]
    _nts_preview(question, f"{prefix}preview_{selected}_{rev}")
    edit_prefix = f"{prefix}edit_{selected}_{rev}"
    with st.container(key="nts_card_edit_question"):
        st.markdown("**Edit question**")
        new_text = st.text_input("Question", value=question["text"], max_chars=300, key=edit_prefix + "_text")
        new_type = st.radio("Answer type", list(_NT_TYPES), index=_NT_TYPES.index(question["type"]),
                            format_func=type_labels.get, horizontal=True, key=edit_prefix + "_type")
        if new_type == "choice":
            new_options = _nts_alternatives_editor(edit_prefix, "edit", initial=question["options"])
        else:
            new_options = []
            st.caption("Respondents will type a written answer.")
        save_clicked = st.button("Save question", type="primary", width="stretch", key=edit_prefix + "_save")
    if save_clicked:
        try:
            _nt_save_question(new_text, new_type, new_options, selected)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the question.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, "Question updated. Saved responses keep their original wording.")
            st.rerun()
    confirmed = st.checkbox("Confirm question deletion", key=f"{prefix}delete_confirm_{selected}")
    if st.button("Delete question", key=f"{prefix}delete_{selected}", disabled=not confirmed):
        try:
            _nt_delete_question(selected)
        except ValueError as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not delete the question.")
        else:
            _nt_set_pending(prefix, None)
            _nt_flash(owner, "Question deleted.")
            st.rerun()
'''
FILL_TAB = r'''def _nt_fill_tab(owner):
    from contextlib import closing
    from datetime import date
    import sqlite3
    prefix = f"nt_fill_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        notes = _nt_load_notes(conn, owner)
    if not notes:
        st.info("Create a note template in the Note templates tab first.")
        return
    ids = [note["id"] for note in notes]
    lookup = {note["id"]: note for note in notes}
    select_key = prefix + "note"
    if select_key in st.session_state and st.session_state[select_key] not in ids:
        st.session_state[select_key] = None
    note_id = st.selectbox(
        "Note", ids, index=None, key=select_key, placeholder="Choose a note",
        format_func=lambda item: f"{lookup[item]['title']} ({lookup[item]['question_count']} questions)",
    )
    if note_id is not None:
        with closing(get_db_connection()) as conn:
            questions = _nt_note_questions(conn, owner, note_id)
        editing = st.session_state.get(prefix + "editing")
        editing_id = editing[0] if editing and editing[1] == note_id else None
        _nts_header_card(lookup[note_id]["title"], lookup[note_id]["description"], len(questions))
        if editing_id is not None:
            st.info(f"Editing saved response #{editing_id}. Changes replace its stored answers.")
            st.button("Cancel editing", key=prefix + "cancel", on_click=_nt_cancel_edit, args=(owner,))
        with st.container(key="nts_card_race_details"):
            st.markdown("**Race details (optional)**")
            meta_left, meta_middle, meta_right = st.columns(3)
            with meta_left:
                horse_name = st.text_input("Horse", max_chars=120, key=f"{prefix}{rev}_horse")
            with meta_middle:
                race_label = st.text_input("Race", max_chars=200, key=f"{prefix}{rev}_label")
            with meta_right:
                race_date = st.date_input(
                    "Race date", value=None, min_value=date(1980, 1, 1),
                    max_value=date(2100, 12, 31), key=f"{prefix}{rev}_date",
                )
        answers, answered = {}, 0
        for number, question in enumerate(questions, 1):
            key = f"{prefix}{rev}_a_{note_id}_{question['id']}"
            with st.container(key=f"nts_card_{note_id}_{question['id']}"):
                _nts_question_title(number, question["text"])
                _nts_type_caption(question["type"])
                if question["type"] == "choice":
                    if key in st.session_state and st.session_state[key] not in (None, *question["options"]):
                        st.session_state[key] = None
                    value = st.radio(question["text"], question["options"], index=None, key=key,
                                     format_func=_nt_plain, label_visibility="collapsed")
                else:
                    value = st.text_area(question["text"], key=key, max_chars=2000, height=90,
                                         placeholder="Enter your answer", label_visibility="collapsed")
            answers[question["id"]] = value
            if _nt_answer_value(question, value):
                answered += 1
        total = len(questions)
        st.progress(answered / total if total else 0.0)
        if answered == total and total:
            st.success(f"All {total} questions answered.")
        else:
            st.caption(f"{answered} of {total} answered. Complete notes need every question answered.")
        complete_column, draft_column = st.columns(2)
        pressed = None
        with complete_column:
            if st.button("Save as complete", type="primary", width="stretch", key=prefix + "complete",
                         disabled=not total or answered != total):
                pressed = True
        with draft_column:
            if st.button("Save draft", width="stretch", key=prefix + "draft", disabled=not total):
                pressed = False
        if pressed is not None:
            try:
                _nt_save_response(
                    note_id, horse_name, race_label, race_date, answers,
                    response_id=editing_id, require_complete=pressed,
                )
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("Could not save the response. No partial changes were committed.")
            else:
                st.session_state[prefix + "rev"] = rev + 1
                st.session_state.pop(prefix + "editing", None)
                _nt_flash(owner, "Note saved." if pressed else "Draft saved.")
                st.rerun()
    st.divider()
    _nt_saved_responses(owner)
'''
PAGE = r'''def _nt_page():
    from contextlib import closing
    owner = _nt_owner()
    st.markdown(_NTS_CSS, unsafe_allow_html=True)
    with st.container(key="nts_page"):
        st.header("Notes")
        message_key, error_key = _nt_message_keys(owner)
        message = st.session_state.pop(message_key, None)
        error = st.session_state.pop(error_key, None)
        if message:
            st.success(message)
        if error:
            st.error(error)
        with closing(get_db_connection()) as conn, conn:
            _nt_schema(conn)
        st.caption("Build question templates, fill one before each bet, and share note templates as JSON.")
        fill, templates, questions, share = st.tabs(["Fill note", "Note templates", "Questions", "Share"])
        with fill:
            _nt_fill_tab(owner)
        with templates:
            _nt_notes_tab(owner)
        with questions:
            _nt_questions_tab(owner)
        with share:
            _nt_share_tab(owner)
'''

import argparse
import ast
from datetime import datetime
from pathlib import Path
import shutil
import tempfile

TARGETS = ("_nt_questions_tab", "_nt_fill_tab", "_nt_page")
NEW_HELPERS = {
    "_nts_add_option", "_nts_remove_option", "_nts_alternatives_editor", "_nts_header_card",
    "_nts_question_title", "_nts_type_caption", "_nts_preview",
}
REQUIRED = {
    "_nt_owner", "_nt_load_questions", "_nt_load_notes", "_nt_note_questions", "_nt_save_question",
    "_nt_delete_question", "_nt_save_response", "_nt_answer_value", "_nt_plain", "_nt_flash",
    "_nt_apply_pending", "_nt_set_pending", "_nt_saved_responses", "_nt_notes_tab", "_nt_share_tab",
    "_nt_message_keys", "_nt_schema", "_nt_load_response", "_nt_cancel_edit", *TARGETS,
}


def start_line(node):
    return min([node.lineno]+[d.lineno for d in node.decorator_list])-1


def is_generated(node):
    if isinstance(node, ast.FunctionDef):
        return node.name in TARGETS or node.name in NEW_HELPERS
    return isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_NTS_CSS" for t in node.targets)


def patch_source(source):
    tree = ast.parse(source)
    functions = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions.setdefault(node.name, []).append(node)
    if any(len(items) != 1 for name, items in functions.items() if name in REQUIRED or name in NEW_HELPERS):
        raise ValueError("Duplicate Notes functions were found.")
    missing = sorted(REQUIRED - set(functions))
    if missing:
        raise ValueError("Install scripts/notes-feature.py first. Missing: " + ", ".join(missing))
    if not any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_NT_TYPES" for t in n.targets) for n in tree.body):
        raise ValueError("The Notes feature constants were not found.")
    installed = NEW_HELPERS & set(functions)
    if installed:
        if installed != NEW_HELPERS:
            raise ValueError("Conflicting or incomplete Microsoft Forms style helpers already exist.")
        return source, False
    targets = [functions[name][0] for name in TARGETS]
    replacements = {"_nt_questions_tab": QUESTIONS_TAB, "_nt_fill_tab": FILL_TAB, "_nt_page": PAGE}
    first = min(targets, key=start_line)
    edits = []
    for node in targets:
        text = replacements[node.name].strip() + "\n\n"
        if node is first:
            text = HELPERS.strip() + "\n\n" + text
        edits.append((start_line(node), node.end_lineno, text))
    edits.sort()
    if any(right[0] < left[1] for left, right in zip(edits, edits[1:])):
        raise ValueError("Overlapping source edits.")
    lines = source.splitlines(keepends=True)
    for begin, end, text in reversed(edits):
        lines[begin:end] = [text]
    updated = "".join(lines)
    compile(updated, "<make-form-stylish>", "exec")
    new_tree = ast.parse(updated)
    before = [ast.dump(n, include_attributes=False) for n in tree.body if not is_generated(n)]
    after = [ast.dump(n, include_attributes=False) for n in new_tree.body if not is_generated(n)]
    names = {n.name for n in new_tree.body if isinstance(n, ast.FunctionDef)}
    if before != after or not (NEW_HELPERS | set(TARGETS)) <= names:
        raise ValueError("Unexpected changes outside the Notes style update.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Give Notes a Microsoft Forms-inspired design and dynamic alternatives.")
    parser.add_argument("app_file", nargs="?", default="app.py")
    app = Path(parser.parse_args().app_file).resolve()
    if not app.is_file():
        raise SystemExit(f"Application file not found: {app}")
    original = app.read_bytes()
    try:
        updated, changed = patch_source(original.decode("utf-8-sig"))
    except Exception as error:
        raise SystemExit(f"Validation failed. Application was not changed.\n{error}") from error
    if not changed:
        print("The Notes form style is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-notes-form-style-{stamp}.bak")
    temporary = None
    try:
        if app.read_bytes() != original:
            raise RuntimeError("Application changed during validation. Retry.")
        shutil.copy2(app, backup)
        if backup.read_bytes() != original:
            raise RuntimeError("Source backup verification failed.")
        encoding = "utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8"
        with tempfile.NamedTemporaryFile(mode="w", encoding=encoding, newline="\n", dir=app.parent,
                                         prefix=f".{app.name}.", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(updated)
        shutil.copymode(app, temporary)
        if app.read_bytes() != original:
            raise RuntimeError("Application changed before replacement. Retry.")
        temporary.replace(app)
        temporary = None
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    print(f"Updated application: {app}")
    print(f"Source backup: {backup}")
    print("Alternatives now use rows with a + Add option button and start with 4 options.")
    print("Notes now use Microsoft Forms-inspired header, question cards, and option cards.")
    print("Database tables and saved notes were not changed. Restart Streamlit to apply.")


if __name__ == "__main__":
    main()

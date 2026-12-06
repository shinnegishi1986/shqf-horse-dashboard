#!/usr/bin/env python3
# scripts/notes-feature.py
#
# Adds a "Notes" sidebar page:
#   - Questions: alternatives (choose one) or written answers
#   - Note templates: ordered sets of registered questions
#   - Fill note: answer every question for a race, save draft/complete, edit history
#   - Share: export/import notes as JSON; saved answers are exported only if selected
#
# Stop Streamlit before running:
# python scripts/notes-feature.py app.py
#
# Creates a verified timestamped app.py backup. Database tables are created on
# first visit to Notes. Existing checklist, race and account records are unchanged.
RUNTIME = r'''
# NOTES_FEATURE_V1
_NT_FORMAT = "horse-checklist-notes"
_NT_VERSION = 1
_NT_TYPES = ("choice", "text")
_NT_MAX_IMPORT_BYTES = 2_000_000
_NT_MAX_NOTES = 50
_NT_MAX_QUESTIONS_PER_NOTE = 100
_NT_MAX_RESPONSES = 500


def _nt_owner():
    owner = st.session_state.get("user_id")
    if not st.session_state.get("logged_in") or owner is None:
        raise PermissionError("Sign in to use notes.")
    return owner


def _nt_schema(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS note_questions ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
        "question_text TEXT NOT NULL COLLATE NOCASE, "
        "question_type TEXT NOT NULL CHECK(question_type IN ('choice','text')), "
        "options_json TEXT NOT NULL DEFAULT '[]', "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "UNIQUE(owner_id, question_text))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notes ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
        "title TEXT NOT NULL COLLATE NOCASE, description TEXT NOT NULL DEFAULT '', "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "UNIQUE(owner_id, title))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS note_items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, note_id INTEGER NOT NULL, "
        "question_id INTEGER NOT NULL, position INTEGER NOT NULL, "
        "UNIQUE(note_id, question_id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS note_responses ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
        "note_id INTEGER, note_title TEXT NOT NULL, "
        "horse_name TEXT NOT NULL DEFAULT '', race_label TEXT NOT NULL DEFAULT '', "
        "race_date TEXT, status TEXT NOT NULL CHECK(status IN ('draft','complete')), "
        "answers_json TEXT NOT NULL, "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_note_responses_owner "
        "ON note_responses(owner_id, updated_at DESC)"
    )


def _nt_text(value, label, limit, *, required=True, multiline=False):
    text = "" if value is None else str(value).replace("\x00", "")
    text = "".join(ch for ch in text if ch in "\n\t" or (ch >= " " and ch != "\x7f"))
    if multiline:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = "\n".join(line.rstrip() for line in text.split("\n")).strip()
    else:
        text = " ".join(text.split())
    if required and not text:
        raise ValueError(f"Enter {label}.")
    if len(text) > limit:
        raise ValueError(f"{label[:1].upper() + label[1:]} must be at most {limit} characters.")
    return text


def _nt_plain(value):
    text = "" if value is None else str(value)
    escaped = []
    for char in text:
        if char in "\\`*_{}[]()<>#+!|~$:&":
            escaped.append("\\" + char)
        else:
            escaped.append(char)
    return "".join(escaped).replace("\n", "  \n")


def _nt_options(values):
    cleaned, seen = [], set()
    for raw in values:
        if raw is not None and not isinstance(raw, str):
            raise ValueError("Alternatives must be text.")
        text = _nt_text(raw, "an alternative", 120, required=False)
        if not text:
            continue
        if text.casefold() in seen:
            raise ValueError("Alternatives must be unique.")
        seen.add(text.casefold())
        cleaned.append(text)
    if not 2 <= len(cleaned) <= 20:
        raise ValueError("Enter 2 to 20 alternatives for an alternatives question.")
    return cleaned


def _nt_question(text, question_type, options):
    text = _nt_text(text, "a question", 300)
    if question_type not in _NT_TYPES:
        raise ValueError("Choose a question type.")
    return text, question_type, (_nt_options(options) if question_type == "choice" else [])


def _nt_json_list(value):
    import json
    try:
        parsed = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _nt_load_questions(conn, owner):
    rows = conn.execute(
        "SELECT q.id, q.question_text, q.question_type, q.options_json, "
        "(SELECT COUNT(*) FROM note_items i JOIN notes n ON n.id=i.note_id "
        "WHERE i.question_id=q.id AND n.owner_id=q.owner_id) AS uses "
        "FROM note_questions q WHERE q.owner_id=? "
        "ORDER BY q.question_text COLLATE NOCASE, q.id",
        (owner,),
    ).fetchall()
    return [
        {"id": r["id"], "text": r["question_text"], "type": r["question_type"],
         "options": [str(v) for v in _nt_json_list(r["options_json"])], "uses": r["uses"]}
        for r in rows
    ]


def _nt_load_notes(conn, owner):
    return [dict(r) for r in conn.execute(
        "SELECT n.id, n.title, n.description, "
        "(SELECT COUNT(*) FROM note_items i WHERE i.note_id=n.id) AS question_count "
        "FROM notes n WHERE n.owner_id=? ORDER BY n.title COLLATE NOCASE, n.id",
        (owner,),
    ).fetchall()]


def _nt_note_questions(conn, owner, note_id):
    rows = conn.execute(
        "SELECT q.id, q.question_text, q.question_type, q.options_json "
        "FROM note_items i JOIN notes n ON n.id=i.note_id AND n.owner_id=? "
        "JOIN note_questions q ON q.id=i.question_id AND q.owner_id=n.owner_id "
        "WHERE i.note_id=? ORDER BY i.position, i.id",
        (owner, note_id),
    ).fetchall()
    return [
        {"id": r["id"], "text": r["question_text"], "type": r["question_type"],
         "options": [str(v) for v in _nt_json_list(r["options_json"])]}
        for r in rows
    ]


def _nt_save_question(text, question_type, options, question_id=None):
    import json
    from contextlib import closing
    owner = _nt_owner()
    text, question_type, options = _nt_question(text, question_type, options)
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        if question_id is not None and conn.execute(
            "SELECT 1 FROM note_questions WHERE id=? AND owner_id=?", (question_id, owner)
        ).fetchone() is None:
            raise ValueError("This question is no longer available.")
        duplicate = conn.execute(
            "SELECT id FROM note_questions WHERE owner_id=? AND question_text=?", (owner, text)
        ).fetchone()
        if duplicate and duplicate["id"] != question_id:
            raise ValueError("This question already exists.")
        encoded = json.dumps(options, ensure_ascii=False)
        if question_id is None:
            return conn.execute(
                "INSERT INTO note_questions (owner_id, question_text, question_type, options_json) "
                "VALUES (?, ?, ?, ?)", (owner, text, question_type, encoded),
            ).lastrowid
        conn.execute(
            "UPDATE note_questions SET question_text=?, question_type=?, options_json=?, "
            "updated_at=CURRENT_TIMESTAMP WHERE id=? AND owner_id=?",
            (text, question_type, encoded, question_id, owner),
        )
        return question_id


def _nt_delete_question(question_id):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        if conn.execute(
            "SELECT 1 FROM note_items i JOIN notes n ON n.id=i.note_id "
            "WHERE i.question_id=? AND n.owner_id=?", (question_id, owner),
        ).fetchone():
            raise ValueError("Remove this question from its notes before deleting it.")
        if conn.execute(
            "DELETE FROM note_questions WHERE id=? AND owner_id=?", (question_id, owner)
        ).rowcount != 1:
            raise ValueError("This question is no longer available.")


def _nt_merge_order(current_ids, selected_ids):
    selected = list(dict.fromkeys(selected_ids))
    kept = [item for item in current_ids if item in selected]
    return kept + [item for item in selected if item not in kept]


def _nt_save_note(title, description, question_ids, note_id=None):
    from contextlib import closing
    owner = _nt_owner()
    title = _nt_text(title, "a note title", 120)
    description = _nt_text(description, "a description", 1000, required=False, multiline=True)
    ordered = list(dict.fromkeys(question_ids))
    if not 1 <= len(ordered) <= _NT_MAX_QUESTIONS_PER_NOTE:
        raise ValueError(f"Choose 1 to {_NT_MAX_QUESTIONS_PER_NOTE} questions.")
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        marks = ",".join("?" for _ in ordered)
        found = conn.execute(
            f"SELECT COUNT(*) FROM note_questions WHERE owner_id=? AND id IN ({marks})",
            (owner, *ordered),
        ).fetchone()[0]
        if found != len(ordered):
            raise ValueError("A selected question is no longer available.")
        if note_id is not None and conn.execute(
            "SELECT 1 FROM notes WHERE id=? AND owner_id=?", (note_id, owner)
        ).fetchone() is None:
            raise ValueError("This note is no longer available.")
        duplicate = conn.execute(
            "SELECT id FROM notes WHERE owner_id=? AND title=?", (owner, title)
        ).fetchone()
        if duplicate and duplicate["id"] != note_id:
            raise ValueError("A note with this title already exists.")
        if note_id is None:
            note_id = conn.execute(
                "INSERT INTO notes (owner_id, title, description) VALUES (?, ?, ?)",
                (owner, title, description),
            ).lastrowid
        else:
            conn.execute(
                "UPDATE notes SET title=?, description=?, updated_at=CURRENT_TIMESTAMP "
                "WHERE id=? AND owner_id=?", (title, description, note_id, owner),
            )
            conn.execute("DELETE FROM note_items WHERE note_id=?", (note_id,))
        conn.executemany(
            "INSERT INTO note_items (note_id, question_id, position) VALUES (?, ?, ?)",
            [(note_id, question_id, index) for index, question_id in enumerate(ordered, 1)],
        )
        return note_id


def _nt_move_question(note_id, question_id, delta):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        ids = [q["id"] for q in _nt_note_questions(conn, owner, note_id)]
        if question_id not in ids:
            raise ValueError("This note question is no longer available.")
        index = ids.index(question_id)
        target = index + delta
        if 0 <= target < len(ids):
            ids[index], ids[target] = ids[target], ids[index]
            for position, item in enumerate(ids, 1):
                conn.execute(
                    "UPDATE note_items SET position=? WHERE note_id=? AND question_id=?",
                    (position, note_id, item),
                )


def _nt_delete_note(note_id):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        if conn.execute("SELECT 1 FROM notes WHERE id=? AND owner_id=?", (note_id, owner)).fetchone() is None:
            raise ValueError("This note is no longer available.")
        conn.execute("DELETE FROM note_items WHERE note_id=?", (note_id,))
        conn.execute("UPDATE note_responses SET note_id=NULL WHERE note_id=? AND owner_id=?", (note_id, owner))
        conn.execute("DELETE FROM notes WHERE id=? AND owner_id=?", (note_id, owner))


def _nt_answer_value(question, raw):
    if question["type"] == "choice":
        return raw if raw in question["options"] else None
    text = _nt_text(raw, "an answer", 2000, required=False, multiline=True)
    return text or None


def _nt_save_response(note_id, horse_name, race_label, race_date, answers, *, response_id=None, require_complete=False):
    import json
    from contextlib import closing
    from datetime import date
    owner = _nt_owner()
    horse_name = _nt_text(horse_name, "a horse name", 120, required=False)
    race_label = _nt_text(race_label, "a race label", 200, required=False)
    if race_date is not None and not isinstance(race_date, date):
        raise ValueError("Enter a valid race date.")
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        note = conn.execute("SELECT id, title FROM notes WHERE id=? AND owner_id=?", (note_id, owner)).fetchone()
        if note is None:
            raise ValueError("This note is no longer available.")
        if response_id is not None and conn.execute(
            "SELECT 1 FROM note_responses WHERE id=? AND owner_id=?", (response_id, owner)
        ).fetchone() is None:
            raise ValueError("This saved response is no longer available.")
        questions = _nt_note_questions(conn, owner, note_id)
        if not questions:
            raise ValueError("This note has no questions.")
        snapshot = []
        for question in questions:
            snapshot.append({
                "question_id": question["id"], "question": question["text"], "type": question["type"],
                "options": question["options"], "answer": _nt_answer_value(question, answers.get(question["id"])),
            })
        complete = all(item["answer"] for item in snapshot)
        if require_complete and not complete:
            raise ValueError("Answer every question before saving as complete.")
        values = (
            note["title"], horse_name, race_label, race_date.isoformat() if race_date else None,
            "complete" if complete else "draft", json.dumps(snapshot, ensure_ascii=False),
        )
        if response_id is None:
            return conn.execute(
                "INSERT INTO note_responses (owner_id, note_id, note_title, horse_name, race_label, "
                "race_date, status, answers_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (owner, note_id, *values),
            ).lastrowid
        conn.execute(
            "UPDATE note_responses SET note_id=?, note_title=?, horse_name=?, race_label=?, race_date=?, "
            "status=?, answers_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND owner_id=?",
            (note_id, *values, response_id, owner),
        )
        return response_id


def _nt_delete_response(response_id):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        _nt_schema(conn)
        if conn.execute(
            "DELETE FROM note_responses WHERE id=? AND owner_id=?", (response_id, owner)
        ).rowcount != 1:
            raise ValueError("This saved response is no longer available.")


def _nt_export(note_ids, include_responses=False):
    import json
    from contextlib import closing
    from datetime import datetime
    owner = _nt_owner()
    ids = list(dict.fromkeys(note_ids))
    if not ids:
        raise ValueError("Choose at least one note to export.")
    with closing(get_db_connection()) as conn:
        _nt_schema(conn)
        marks = ",".join("?" for _ in ids)
        notes = conn.execute(
            f"SELECT id, title, description FROM notes WHERE owner_id=? AND id IN ({marks}) "
            "ORDER BY title COLLATE NOCASE, id", (owner, *ids),
        ).fetchall()
        if len(notes) != len(ids):
            raise ValueError("A selected note is no longer available.")
        payload = {
            "format": _NT_FORMAT, "version": _NT_VERSION,
            "exported_at": datetime.now().isoformat(timespec="seconds"), "notes": [],
        }
        for note in notes:
            payload["notes"].append({
                "title": note["title"], "description": note["description"],
                "questions": [
                    {"text": q["text"], "type": q["type"], "options": q["options"]}
                    for q in _nt_note_questions(conn, owner, note["id"])
                ],
            })
        if include_responses:
            responses = conn.execute(
                f"SELECT note_title, horse_name, race_label, race_date, status, answers_json "
                f"FROM note_responses WHERE owner_id=? AND note_id IN ({marks}) ORDER BY id",
                (owner, *ids),
            ).fetchall()
            payload["responses"] = [
                {"note": r["note_title"], "horse": r["horse_name"], "race": r["race_label"],
                 "race_date": r["race_date"], "status": r["status"],
                 "answers": [
                     {"question": a.get("question"), "type": a.get("type"),
                      "options": a.get("options") or [], "answer": a.get("answer")}
                     for a in _nt_json_list(r["answers_json"]) if isinstance(a, dict)
                 ]}
                for r in responses
            ]
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _nt_parse_import(data, include_responses=False):
    import json
    from datetime import date
    if len(data) > _NT_MAX_IMPORT_BYTES:
        raise ValueError("The import file is larger than 2 MB.")
    try:
        payload = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError("The file must be valid UTF-8 JSON.") from error
    if not isinstance(payload, dict) or payload.get("format") != _NT_FORMAT:
        raise ValueError("This file is not a horse checklist notes export.")
    if payload.get("version") != _NT_VERSION:
        raise ValueError("Unsupported notes export version.")
    raw_notes = payload.get("notes")
    if not isinstance(raw_notes, list) or not 1 <= len(raw_notes) <= _NT_MAX_NOTES:
        raise ValueError(f"The file must contain 1 to {_NT_MAX_NOTES} notes.")
    notes, titles = [], set()
    for number, raw in enumerate(raw_notes, 1):
        if not isinstance(raw, dict):
            raise ValueError(f"Note {number} is invalid.")
        try:
            title = _nt_text(raw.get("title"), "a note title", 120)
            description = _nt_text(raw.get("description"), "a description", 1000, required=False, multiline=True)
            raw_questions = raw.get("questions")
            if not isinstance(raw_questions, list) or not 1 <= len(raw_questions) <= _NT_MAX_QUESTIONS_PER_NOTE:
                raise ValueError(f"A note must contain 1 to {_NT_MAX_QUESTIONS_PER_NOTE} questions.")
            questions, seen = [], set()
            for item in raw_questions:
                if not isinstance(item, dict):
                    raise ValueError("A question is invalid.")
                options = item.get("options", [])
                if not isinstance(options, list):
                    raise ValueError("Question alternatives must be a list.")
                text, question_type, options = _nt_question(item.get("text"), item.get("type"), options)
                if text.casefold() in seen:
                    raise ValueError("A note repeats a question.")
                seen.add(text.casefold())
                questions.append({"text": text, "type": question_type, "options": options})
        except ValueError as error:
            raise ValueError(f"Note {number}: {error}") from error
        if title.casefold() in titles:
            raise ValueError(f"Note {number}: the file repeats the title {title}.")
        titles.add(title.casefold())
        notes.append({"title": title, "description": description, "questions": questions})
    responses = []
    if include_responses and payload.get("responses") is not None:
        raw_responses = payload["responses"]
        if not isinstance(raw_responses, list) or len(raw_responses) > _NT_MAX_RESPONSES:
            raise ValueError(f"The file may contain at most {_NT_MAX_RESPONSES} responses.")
        for number, raw in enumerate(raw_responses, 1):
            try:
                if not isinstance(raw, dict):
                    raise ValueError("The response is invalid.")
                race_date = raw.get("race_date")
                if race_date not in (None, ""):
                    race_date = date.fromisoformat(str(race_date)).isoformat()
                else:
                    race_date = None
                raw_answers = raw.get("answers")
                if not isinstance(raw_answers, list) or not 1 <= len(raw_answers) <= _NT_MAX_QUESTIONS_PER_NOTE:
                    raise ValueError("The response needs 1 to 100 answers.")
                answers = []
                for item in raw_answers:
                    if not isinstance(item, dict):
                        raise ValueError("An answer is invalid.")
                    options = item.get("options", [])
                    if not isinstance(options, list):
                        raise ValueError("Answer alternatives must be a list.")
                    text, question_type, options = _nt_question(item.get("question"), item.get("type"), options)
                    answer = item.get("answer")
                    if answer is not None and not isinstance(answer, str):
                        raise ValueError("Answers must be text.")
                    answer = _nt_text(answer, "an answer", 2000, required=False, multiline=True) or None
                    if answer and question_type == "choice" and answer not in options:
                        raise ValueError("A choice answer is not one of its alternatives.")
                    answers.append({"question_id": None, "question": text, "type": question_type, "options": options, "answer": answer})
                responses.append({
                    "note": _nt_text(raw.get("note"), "a response note title", 120),
                    "horse": _nt_text(raw.get("horse"), "a horse name", 120, required=False),
                    "race": _nt_text(raw.get("race"), "a race label", 200, required=False),
                    "race_date": race_date, "answers": answers,
                })
            except ValueError as error:
                raise ValueError(f"Response {number}: {error}") from error
    return {"notes": notes, "responses": responses}


def _nt_unique_name(conn, table, column, owner, base, limit):
    sql = f'SELECT 1 FROM "{table}" WHERE owner_id=? AND "{column}"=?'
    if conn.execute(sql, (owner, base)).fetchone() is None:
        return base
    for number in range(1, 1000):
        suffix = " (imported)" if number == 1 else f" (imported {number})"
        candidate = base[:limit - len(suffix)].rstrip() + suffix
        if conn.execute(sql, (owner, candidate)).fetchone() is None:
            return candidate
    raise ValueError("Could not choose a unique imported name.")


def _nt_import(data, include_responses=False):
    import json
    from contextlib import closing
    parsed = _nt_parse_import(data, include_responses)
    owner = _nt_owner()
    summary = {"notes": 0, "created_questions": 0, "reused_questions": 0, "responses": 0}
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        question_cache, note_ids = {}, {}
        for note in parsed["notes"]:
            ordered = []
            for question in note["questions"]:
                signature = (question["text"].casefold(), question["type"], tuple(v.casefold() for v in question["options"]))
                if signature not in question_cache:
                    existing = conn.execute(
                        "SELECT id, question_type, options_json FROM note_questions WHERE owner_id=? AND question_text=?",
                        (owner, question["text"]),
                    ).fetchone()
                    same = bool(existing and existing["question_type"] == question["type"] and
                                tuple(str(v).casefold() for v in _nt_json_list(existing["options_json"])) == signature[2])
                    if same:
                        question_cache[signature] = existing["id"]
                        summary["reused_questions"] += 1
                    else:
                        text = _nt_unique_name(conn, "note_questions", "question_text", owner, question["text"], 300)
                        question_cache[signature] = conn.execute(
                            "INSERT INTO note_questions (owner_id, question_text, question_type, options_json) VALUES (?, ?, ?, ?)",
                            (owner, text, question["type"], json.dumps(question["options"], ensure_ascii=False)),
                        ).lastrowid
                        summary["created_questions"] += 1
                ordered.append(question_cache[signature])
            title = _nt_unique_name(conn, "notes", "title", owner, note["title"], 120)
            note_id = conn.execute(
                "INSERT INTO notes (owner_id, title, description) VALUES (?, ?, ?)",
                (owner, title, note["description"]),
            ).lastrowid
            conn.executemany(
                "INSERT INTO note_items (note_id, question_id, position) VALUES (?, ?, ?)",
                [(note_id, qid, index) for index, qid in enumerate(ordered, 1)],
            )
            note_ids[note["title"].casefold()] = (note_id, title)
            summary["notes"] += 1
        for response in parsed["responses"]:
            linked = note_ids.get(response["note"].casefold())
            complete = all(item["answer"] for item in response["answers"])
            conn.execute(
                "INSERT INTO note_responses (owner_id, note_id, note_title, horse_name, race_label, race_date, "
                "status, answers_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (owner, linked[0] if linked else None, linked[1] if linked else response["note"],
                 response["horse"], response["race"], response["race_date"],
                 "complete" if complete else "draft", json.dumps(response["answers"], ensure_ascii=False)),
            )
            summary["responses"] += 1
    return summary


def _nt_menu_options(options):
    pages = list(options)
    if "Notes" not in pages:
        pages.append("Notes")
    return pages


def _nt_message_keys(owner):
    return f"nt_message_{owner}", f"nt_error_{owner}"


def _nt_flash(owner, text, error=False):
    message_key, error_key = _nt_message_keys(owner)
    st.session_state[error_key if error else message_key] = text


def _nt_set_pending(prefix, value):
    st.session_state[prefix + "pending"] = (value,)


def _nt_apply_pending(prefix, select_key):
    if prefix + "pending" in st.session_state:
        st.session_state[select_key] = st.session_state.pop(prefix + "pending")[0]


def _nt_load_response(owner, response_id):
    from contextlib import closing
    from datetime import date
    import sqlite3
    prefix = f"nt_fill_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    try:
        if _nt_owner() != owner:
            raise PermissionError("Sign in again.")
        with closing(get_db_connection()) as conn:
            _nt_schema(conn)
            response = conn.execute("SELECT * FROM note_responses WHERE id=? AND owner_id=?", (response_id, owner)).fetchone()
            if response is None:
                raise ValueError("This saved response is no longer available.")
            note_id = response["note_id"]
            if note_id is None or conn.execute("SELECT 1 FROM notes WHERE id=? AND owner_id=?", (note_id, owner)).fetchone() is None:
                raise ValueError("The note template was deleted, so this response is view-only.")
            questions = _nt_note_questions(conn, owner, note_id)
        saved = [a for a in _nt_json_list(response["answers_json"]) if isinstance(a, dict)]
        by_id = {a.get("question_id"): a for a in saved if a.get("question_id") is not None}
        by_text = {str(a.get("question", "")).casefold(): a for a in saved}
        st.session_state[prefix + "note"] = note_id
        st.session_state[f"{prefix}{rev}_horse"] = response["horse_name"]
        st.session_state[f"{prefix}{rev}_label"] = response["race_label"]
        try:
            st.session_state[f"{prefix}{rev}_date"] = date.fromisoformat(response["race_date"]) if response["race_date"] else None
        except ValueError:
            st.session_state[f"{prefix}{rev}_date"] = None
        for question in questions:
            saved_answer = by_id.get(question["id"]) or by_text.get(question["text"].casefold()) or {}
            value = saved_answer.get("answer")
            key = f"{prefix}{rev}_a_{note_id}_{question['id']}"
            if question["type"] == "choice":
                st.session_state[key] = value if value in question["options"] else None
            else:
                st.session_state[key] = value or ""
        st.session_state[prefix + "editing"] = (response_id, note_id)
    except (PermissionError, ValueError) as error:
        _nt_flash(owner, str(error), True)
    except sqlite3.Error:
        _nt_flash(owner, "Could not load the saved response.", True)


def _nt_cancel_edit(owner):
    prefix = f"nt_fill_{owner}_"
    st.session_state[prefix + "rev"] = st.session_state.get(prefix + "rev", 0) + 1
    st.session_state.pop(prefix + "editing", None)


def _nt_move_callback(owner, note_id, question_id, delta):
    import sqlite3
    try:
        _nt_move_question(note_id, question_id, delta)
    except ValueError as error:
        _nt_flash(owner, str(error), True)
    except sqlite3.Error:
        _nt_flash(owner, "Could not reorder the note.", True)


def _nt_fill_tab(owner):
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
        if lookup[note_id]["description"]:
            st.markdown(_nt_plain(lookup[note_id]["description"]))
        if editing_id is not None:
            st.info(f"Editing saved response #{editing_id}. Changes replace its stored answers.")
            st.button("Cancel editing", key=prefix + "cancel", on_click=_nt_cancel_edit, args=(owner,))
        meta_left, meta_middle, meta_right = st.columns(3)
        with meta_left:
            horse_name = st.text_input("Horse (optional)", max_chars=120, key=f"{prefix}{rev}_horse")
        with meta_middle:
            race_label = st.text_input("Race (optional)", max_chars=200, key=f"{prefix}{rev}_label")
        with meta_right:
            race_date = st.date_input(
                "Race date (optional)", value=None, min_value=date(1980, 1, 1),
                max_value=date(2100, 12, 31), key=f"{prefix}{rev}_date",
            )
        answers, answered = {}, 0
        for question in questions:
            key = f"{prefix}{rev}_a_{note_id}_{question['id']}"
            label = _nt_plain(question["text"])
            if question["type"] == "choice":
                if key in st.session_state and st.session_state[key] not in (None, *question["options"]):
                    st.session_state[key] = None
                value = st.radio(label, question["options"], index=None, key=key, format_func=_nt_plain)
            else:
                value = st.text_area(label, key=key, max_chars=2000, height=90)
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


def _nt_saved_responses(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_fill_{owner}_"
    st.subheader("Saved responses")
    with closing(get_db_connection()) as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM note_responses WHERE owner_id=? ORDER BY updated_at DESC, id DESC LIMIT 100", (owner,),
        ).fetchall()]
    if not rows:
        st.caption("No saved responses yet.")
        return
    lookup = {row["id"]: row for row in rows}
    select_key = prefix + "saved"
    if select_key in st.session_state and st.session_state[select_key] not in lookup:
        st.session_state[select_key] = None
    selected = st.selectbox(
        "Response", list(lookup), index=None, key=select_key, placeholder="Choose a saved response",
        format_func=lambda item: " · ".join(part for part in [
            lookup[item]["race_date"] or lookup[item]["updated_at"][:10], lookup[item]["note_title"],
            lookup[item]["horse_name"], lookup[item]["status"],
        ] if part),
    )
    if selected is None:
        return
    row = lookup[selected]
    st.caption(" · ".join(part for part in [row["horse_name"], row["race_label"], row["race_date"]] if part) or "No race details")
    for item in [a for a in _nt_json_list(row["answers_json"]) if isinstance(a, dict)]:
        st.markdown("**" + _nt_plain(item.get("question")) + "**")
        st.markdown(_nt_plain(item.get("answer")) if item.get("answer") else "_Not answered_")
    edit_column, delete_column = st.columns(2)
    with edit_column:
        st.button("Edit response", key=prefix + "edit", width="stretch",
                  on_click=_nt_load_response, args=(owner, selected))
    with delete_column:
        confirmed = st.checkbox("Confirm deletion", key=f"{prefix}delete_confirm_{selected}")
        if st.button("Delete response", key=f"{prefix}delete_{selected}", disabled=not confirmed):
            try:
                _nt_delete_response(selected)
            except ValueError as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("Could not delete the response.")
            else:
                _nt_flash(owner, "Saved response deleted.")
                st.rerun()


def _nt_questions_tab(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_questions_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        questions = _nt_load_questions(conn, owner)
    type_labels = {"choice": "Alternatives (choose one)", "text": "Written answer"}
    with st.form(f"{prefix}new_{rev}"):
        st.markdown("**Add question**")
        text = st.text_input("Question", max_chars=300)
        question_type = st.radio("Answer type", list(_NT_TYPES), format_func=type_labels.get, horizontal=True)
        options = st.text_area("Alternatives (one per line; used only for alternatives questions)", height=110)
        submitted = st.form_submit_button("Add question", type="primary")
    if submitted:
        try:
            _nt_save_question(text, question_type, options.splitlines())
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
        [{"Question": q["text"], "Type": type_labels[q["type"]], "Alternatives": " | ".join(q["options"]), "Used in notes": q["uses"]}
         for q in questions], width="stretch", hide_index=True,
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
    with st.form(f"{prefix}edit_{selected}_{rev}"):
        new_text = st.text_input("Question", value=question["text"], max_chars=300)
        new_type = st.radio("Answer type", list(_NT_TYPES), index=_NT_TYPES.index(question["type"]),
                            format_func=type_labels.get, horizontal=True)
        new_options = st.text_area("Alternatives (one per line)", value="\n".join(question["options"]), height=110)
        saved = st.form_submit_button("Save question")
    if saved:
        try:
            _nt_save_question(new_text, new_type, new_options.splitlines(), selected)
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


def _nt_notes_tab(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_notes_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        questions = _nt_load_questions(conn, owner)
        notes = _nt_load_notes(conn, owner)
    if not questions:
        st.info("Add questions in the Questions tab first.")
        return
    note_lookup = {note["id"]: note for note in notes}
    select_key = prefix + "select"
    _nt_apply_pending(prefix, select_key)
    if select_key in st.session_state and st.session_state[select_key] not in note_lookup:
        st.session_state[select_key] = None
    selected = st.selectbox("Note template", list(note_lookup), index=None, key=select_key,
                            placeholder="Create a new note",
                            format_func=lambda item: note_lookup[item]["title"])
    current = []
    existing = {"title": "", "description": ""}
    if selected is not None:
        with closing(get_db_connection()) as conn:
            current = [q["id"] for q in _nt_note_questions(conn, owner, selected)]
        existing = note_lookup[selected]
    question_lookup = {q["id"]: q for q in questions}
    token = f"{rev}_{selected}"
    with st.form(f"{prefix}form_{token}"):
        title = st.text_input("Title", value=existing["title"], max_chars=120)
        description = st.text_area("Description (optional)", value=existing["description"], max_chars=1000, height=90)
        chosen = st.multiselect("Questions", list(question_lookup), default=current,
                                format_func=lambda item: question_lookup[item]["text"])
        submitted = st.form_submit_button("Save note", type="primary")
    if submitted:
        try:
            ordered = _nt_merge_order(current, chosen)
            saved_id = _nt_save_note(title, description, ordered, selected)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the note.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_set_pending(prefix, saved_id)
            _nt_flash(owner, "Note saved. Use the arrows to change question order.")
            st.rerun()
    if selected is None:
        return
    st.markdown("**Question order**")
    for position, question_id in enumerate(current):
        text_column, up_column, down_column = st.columns([8, 1, 1])
        text_column.markdown(f"{position + 1}. " + _nt_plain(question_lookup[question_id]["text"]))
        up_column.button("↑", key=f"{prefix}up_{selected}_{question_id}", disabled=position == 0,
                         on_click=_nt_move_callback, args=(owner, selected, question_id, -1))
        down_column.button("↓", key=f"{prefix}down_{selected}_{question_id}", disabled=position == len(current) - 1,
                           on_click=_nt_move_callback, args=(owner, selected, question_id, 1))
    confirmed = st.checkbox("Confirm note deletion", key=f"{prefix}delete_confirm_{selected}",
                            help="Deletes the template only. Saved responses and registered questions are kept.")
    if st.button("Delete note", key=f"{prefix}delete_{selected}", disabled=not confirmed):
        try:
            _nt_delete_note(selected)
        except ValueError as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not delete the note.")
        else:
            _nt_set_pending(prefix, None)
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, "Note deleted. Saved responses were kept.")
            st.rerun()


def _nt_share_tab(owner):
    import sqlite3
    from contextlib import closing
    from datetime import datetime
    prefix = f"nt_share_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        notes = _nt_load_notes(conn, owner)
    st.markdown("**Export**")
    if notes:
        lookup = {note["id"]: note for note in notes}
        selected = st.multiselect("Notes to export", list(lookup), default=list(lookup),
                                  format_func=lambda item: lookup[item]["title"], key=prefix + "export_notes")
        include = st.checkbox("Include my saved answers", value=False, key=prefix + "include_answers",
                              help="Answers can contain private betting notes, horse names, and race details.")
        try:
            data = _nt_export(selected, include) if selected else None
        except (PermissionError, ValueError) as error:
            st.error(str(error))
            data = None
        st.download_button("Export notes (JSON)", data=data or b"", disabled=data is None,
                           file_name="horse_notes_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json",
                           mime="application/json", key=prefix + "download")
    else:
        st.caption("Create a note to export it.")
    st.divider()
    st.markdown("**Import**")
    uploaded = st.file_uploader("Notes JSON", type=["json"], key=f"{prefix}file_{rev}")
    include_import = st.checkbox("Also import included saved answers as history", value=False, key=f"{prefix}import_answers_{rev}")
    st.caption("Imported questions and notes are added to your account; existing notes are never overwritten.")
    if st.button("Import notes", disabled=uploaded is None, key=prefix + "import"):
        try:
            summary = _nt_import(uploaded.getvalue(), include_import)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not import the file. No partial changes were committed.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, (
                f"Imported {summary['notes']} note(s): {summary['created_questions']} new question(s), "
                f"{summary['reused_questions']} reused, {summary['responses']} answer record(s)."
            ))
            st.rerun()


def _nt_page():
    from contextlib import closing
    owner = _nt_owner()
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

TITLE = "Notes"
REQUIRED = {
    "_nt_page", "_nt_menu_options", "_nt_save_question", "_nt_save_note", "_nt_save_response",
    "_nt_export", "_nt_import",
}


def function(tree, name):
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(found) != 1:
        raise ValueError(f"Expected one {name}; found {len(found)}.")
    return found[0]


def start_line(node):
    return min([node.lineno]+[d.lineno for d in node.decorator_list])-1


def patch_source(source):
    tree = ast.parse(source)
    existing = {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("_nt_")}
    if existing:
        if not REQUIRED <= existing:
            raise ValueError("Conflicting or incomplete Notes helpers already exist.")
        return source, False
    function(tree, "get_db_connection")
    main = function(tree, "main")
    menus = [n for n in main.body if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call)
             and ast.unparse(n.value.func) in {"_hcm_menu", "st.sidebar.radio"}]
    if len(menus) != 1:
        raise ValueError("Cannot uniquely identify the main sidebar menu.")
    assignment = menus[0]
    menu = assignment.value
    page_name = assignment.targets[0].id
    if any(isinstance(n, ast.Constant) and n.value == TITLE for n in ast.walk(menu)):
        raise ValueError("A Notes menu entry already exists.")
    wrapped = ast.Name(id="_nt_menu_options", ctx=ast.Load())
    if len(menu.args) >= 2:
        menu.args[1] = ast.Call(func=wrapped, args=[menu.args[1]], keywords=[])
    else:
        options = [k for k in menu.keywords if k.arg == "options"]
        if len(options) != 1:
            raise ValueError("Cannot identify the existing sidebar options.")
        options[0].value = ast.Call(func=wrapped, args=[options[0].value], keywords=[])
    logout = [i for i, n in enumerate(main.body) if isinstance(n, ast.If) and any(
        isinstance(call, ast.Call) and ast.unparse(call.func) == "st.sidebar.button" and any(
            isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.casefold() == "logout"
            for arg in [*call.args, *(k.value for k in call.keywords if k.arg == "label")]
        ) for call in ast.walk(n.test)
    )]
    if len(logout) != 1 or logout[0] <= main.body.index(assignment):
        raise ValueError("Cannot locate the logout block after the sidebar menu.")
    route = ast.parse(f"if {page_name} == {TITLE!r}:\n    _nt_page()\n    return\n").body[0]
    main.body.insert(logout[0]+1, route)
    ast.fix_missing_locations(main)
    helpers = ast.parse(RUNTIME).body
    index = tree.body.index(main)
    tree.body[index:index] = helpers
    lines = source.splitlines(keepends=True)
    lines[start_line(main):main.end_lineno] = [RUNTIME.strip()+"\n\n"+ast.unparse(main)+"\n\n"]
    updated = "".join(lines)
    compile(updated, "<notes-feature>", "exec")
    if ast.dump(ast.parse(updated), include_attributes=False) != ast.dump(tree, include_attributes=False):
        raise ValueError("Unexpected changes outside the Notes integration.")
    return updated, True


def main():
    parser = argparse.ArgumentParser(description="Add reusable question notes with fill, history, export and import.")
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
        print("The Notes feature is already installed.")
        return
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = app.with_name(f"{app.name}.before-notes-feature-{stamp}.bak")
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
    print("Added the Notes menu page: fill, templates, questions, and JSON sharing.")
    print("Database tables are created on first visit to Notes; existing records are not changed.")
    print("Restart Streamlit and open Notes.")


if __name__ == "__main__":
    main()

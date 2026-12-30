from agent.database import get_connection


def list_contacts(q: str | None = None, limit: int = 100):
    safe_limit = max(1, min(limit, 500))

    with get_connection() as db:
        if q:
            term = f"%{q}%"
            rows = db.execute("""
                SELECT DISTINCT c.*
                FROM contacts c
                LEFT JOIN contact_methods m ON m.contact_id = c.id
                WHERE c.name LIKE ?
                   OR c.company LIKE ?
                   OR m.value LIKE ?
                ORDER BY c.name COLLATE NOCASE
                LIMIT ?
            """, (term, term, term, safe_limit)).fetchall()
        else:
            rows = db.execute("""
                SELECT * FROM contacts
                ORDER BY name COLLATE NOCASE
                LIMIT ?
            """, (safe_limit,)).fetchall()

        results = []

        for row in rows:
            contact = dict(row)
            methods = db.execute("""
                SELECT * FROM contact_methods
                WHERE contact_id = ?
                ORDER BY is_primary DESC, id
            """, (contact["id"],)).fetchall()

            contact["methods"] = [dict(method) for method in methods]
            results.append(contact)

        return results


def get_contact(contact_id: int):
    with get_connection() as db:
        row = db.execute(
            "SELECT * FROM contacts WHERE id = ?", (contact_id,)
        ).fetchone()

        if row is None:
            return None

        contact = dict(row)
        methods = db.execute("""
            SELECT * FROM contact_methods
            WHERE contact_id = ?
            ORDER BY is_primary DESC, id
        """, (contact_id,)).fetchall()

        contact["methods"] = [dict(method) for method in methods]
        return contact


def create_contact(data: dict):
    with get_connection() as db:
        cursor = db.execute("""
            INSERT INTO contacts
            (name, contact_type, company, job_title, category, notes,
             preferred_contact, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["name"],
            data.get("contact_type", "person"),
            data.get("company", ""),
            data.get("job_title", ""),
            data.get("category", "general"),
            data.get("notes", ""),
            data.get("preferred_contact", ""),
            data.get("source", "founder"),
        ))

        contact_id = cursor.lastrowid

        for method in data.get("methods", []):
            db.execute("""
                INSERT INTO contact_methods
                (contact_id, method_type, value, label, is_primary, source)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                contact_id,
                method["method_type"],
                method["value"],
                method.get("label", ""),
                int(method.get("is_primary", False)),
                method.get("source", "founder"),
            ))

    return get_contact(contact_id)


def update_contact(contact_id: int, data: dict):
    allowed = {
        "name", "contact_type", "company", "job_title",
        "category", "notes", "preferred_contact"
    }

    with get_connection() as db:
        exists = db.execute(
            "SELECT id FROM contacts WHERE id = ?", (contact_id,)
        ).fetchone()

        if exists is None:
            return None

        for key in allowed:
            if key in data:
                db.execute(
                    f"UPDATE contacts SET {key} = ?, "
                    "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (data[key], contact_id)
                )

        if "methods" in data:
            db.execute(
                "DELETE FROM contact_methods WHERE contact_id = ?",
                (contact_id,)
            )

            for method in data["methods"]:
                db.execute("""
                    INSERT INTO contact_methods
                    (contact_id, method_type, value, label, is_primary, source)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    contact_id,
                    method["method_type"],
                    method["value"],
                    method.get("label", ""),
                    int(method.get("is_primary", False)),
                    method.get("source", "founder"),
                ))

    return get_contact(contact_id)


def delete_contact(contact_id: int):
    with get_connection() as db:
        cursor = db.execute(
            "DELETE FROM contacts WHERE id = ?", (contact_id,)
        )
        return cursor.rowcount > 0

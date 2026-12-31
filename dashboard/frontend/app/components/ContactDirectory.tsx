"use client";

import { apiFetch } from "../lib/api";

import {useEffect, useState, type FormEvent, useCallback} from "react";

const API =
  process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

type ContactMethod = {
  id?: number;
  method_type: string;
  value: string;
  label?: string;
  is_primary?: boolean | number;
};

type Contact = {
  id: number;
  name: string;
  contact_type: "person" | "business";
  company: string;
  job_title: string;
  category: string;
  notes: string;
  methods: ContactMethod[];
};

const emptyForm = {
  name: "",
  contact_type: "person" as "person" | "business",
  company: "",
  job_title: "",
  category: "general",
  notes: "",
  email: "",
  phone: "",
};

export default function ContactDirectory() {
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [search, setSearch] = useState("");
  const [form, setForm] = useState(emptyForm);
  const [editing, setEditing] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const loadContacts = useCallback(async (query = search) => {
    try {
      const response = await apiFetch(
        `${API}/api/contacts?q=${encodeURIComponent(query)}`
      );
      if (!response.ok) throw new Error("Could not load contacts");
      setContacts(await response.json());
      setError("");
    } catch {
      setError("Unable to load contacts. Check the Agent-0001 API.");
    }
  }, [search]);

  useEffect(() => {
    void loadContacts(search);
  }, [loadContacts, search]);

  function openNew() {
    setEditing(null);
    setForm(emptyForm);
    setShowForm(true);
    setError("");
  }

  function openEdit(contact: Contact) {
    setEditing(contact.id);

    setForm({
      name: contact.name,
      contact_type: contact.contact_type,
      company: contact.company || "",
      job_title: contact.job_title || "",
      category: contact.category || "general",
      notes: contact.notes || "",
      email:
        contact.methods.find((m) => m.method_type === "email")?.value || "",
      phone:
        contact.methods.find((m) => m.method_type === "phone")?.value || "",
    });

    setShowForm(true);
    setSelected(contact.id);
    setError("");
  }

  async function saveContact(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!form.name.trim()) return;

    const methods: ContactMethod[] = [];

    if (form.email.trim()) {
      methods.push({
        method_type: "email",
        value: form.email.trim(),
        label: "Email",
        is_primary: true,
      });
    }

    if (form.phone.trim()) {
      methods.push({
        method_type: "phone",
        value: form.phone.trim(),
        label: "Phone",
        is_primary: methods.length === 0,
      });
    }

    const payload = {
      name: form.name.trim(),
      contact_type: form.contact_type,
      company: form.company.trim(),
      job_title: form.job_title.trim(),
      category: form.category.trim() || "general",
      notes: form.notes.trim(),
      methods,
    };

    setLoading(true);
    setError("");

    try {
      const response = await apiFetch(
        editing
          ? `${API}/api/contacts/${editing}`
          : `${API}/api/contacts`,
        {
          method: editing ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );

      if (!response.ok) {
        const detail = await response.text();
        throw new Error(detail || "Contact could not be saved");
      }

      const saved = await response.json();

      setShowForm(false);
      setForm(emptyForm);
      setEditing(null);
      setSelected(saved.id);
      await loadContacts();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Contact could not be saved."
      );
    } finally {
      setLoading(false);
    }
  }

  async function removeContact(id: number) {
    if (!window.confirm("Delete this contact permanently?")) return;

    try {
      const response = await apiFetch(`${API}/api/contacts/${id}`, {
        method: "DELETE",
      });

      if (!response.ok) throw new Error("Delete failed");

      if (selected === id) setSelected(null);
      await loadContacts();
    } catch {
      setError("Contact could not be deleted.");
    }
  }

  const chosen = contacts.find((contact) => contact.id === selected);

  const panel: React.CSSProperties = {
    background: "rgba(15, 23, 42, 0.72)",
    border: "1px solid rgba(148,163,184,.18)",
    borderRadius: 14,
    padding: 16,
    marginBottom: 16,
  };

  const field: React.CSSProperties = {
    width: "100%",
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid rgba(148,163,184,.25)",
    background: "#0b1220",
    color: "#f8fafc",
    marginTop: 5,
    marginBottom: 12,
    boxSizing: "border-box",
  };

  const button: React.CSSProperties = {
    padding: "9px 13px",
    borderRadius: 8,
    border: "1px solid rgba(148,163,184,.25)",
    background: "#1e293b",
    color: "#f8fafc",
    cursor: "pointer",
  };

  return (
    <section style={panel}>
      <div style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        gap: 10,
        flexWrap: "wrap",
      }}>
        <div>
          <p className="eyebrow">CONTACTS & RELATIONSHIPS</p>
          <h2 style={{ margin: 0 }}>Contact Directory</h2>
          <p className="muted small">{contacts.length} saved contacts</p>
        </div>

        <button style={button} onClick={openNew}>
          + Add Contact
        </button>
      </div>

      {error && (
        <p style={{ color: "#fca5a5", fontSize: 13 }}>{error}</p>
      )}

      <input
        style={field}
        placeholder="Search people, businesses, email or phone..."
        value={search}
        onChange={(event) => {
          const value = event.target.value;
          setSearch(value);
         }}
      />

      {showForm && (
        <form onSubmit={saveContact} style={{
          ...panel,
          background: "#111c2e",
          margin: "12px 0",
        }}>
          <h3>{editing ? "Edit Contact" : "New Contact"}</h3>

          <label>Name</label>
          <input
            style={field}
            required
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />

          <label>Contact type</label>
          <select
            style={field}
            value={form.contact_type}
            onChange={(e) => setForm({
              ...form,
              contact_type: e.target.value as "person" | "business",
            })}
          >
            <option value="person">Person</option>
            <option value="business">Business</option>
          </select>

          <label>Company / Organization</label>
          <input
            style={field}
            value={form.company}
            onChange={(e) => setForm({ ...form, company: e.target.value })}
          />

          <label>Job title</label>
          <input
            style={field}
            value={form.job_title}
            onChange={(e) => setForm({ ...form, job_title: e.target.value })}
          />

          <label>Category</label>
          <input
            style={field}
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
          />

          <label>Email</label>
          <input
            style={field}
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />

          <label>Phone</label>
          <input
            style={field}
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />

          <label>Notes</label>
          <textarea
            style={{ ...field, minHeight: 75 }}
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
          />

          <div style={{ display: "flex", gap: 8 }}>
            <button style={button} type="submit" disabled={loading}>
              {loading ? "Saving..." : "Save Contact"}
            </button>
            <button
              style={button}
              type="button"
              onClick={() => setShowForm(false)}
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <div style={{ display: "grid", gap: 8, marginTop: 12 }}>
        {contacts.map((contact) => (
          <div
            key={contact.id}
            onClick={() => setSelected(contact.id)}
            style={{
              padding: 12,
              borderRadius: 9,
              cursor: "pointer",
              background: selected === contact.id ? "#26364c" : "#111c2e",
              border: "1px solid rgba(148,163,184,.16)",
            }}
          >
            <strong>{contact.name}</strong>
            <p className="muted small" style={{ margin: "4px 0" }}>
              {contact.contact_type} · {contact.company || contact.category}
            </p>
          </div>
        ))}

        {contacts.length === 0 && (
          <p className="muted small">No matching contacts found.</p>
        )}
      </div>

      {chosen && (
        <div style={{ ...panel, marginTop: 14, marginBottom: 0 }}>
          <h3>{chosen.name}</h3>
          <p className="muted small">
            {chosen.job_title} {chosen.company && `· ${chosen.company}`}
          </p>

          {chosen.methods.map((method) => (
            <p key={method.id}>
              <strong>{method.method_type}:</strong> {method.value}
            </p>
          ))}

          {chosen.notes && <p>{chosen.notes}</p>}

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button style={button} onClick={() => openEdit(chosen)}>
              Edit
            </button>
            <button
              style={{ ...button, color: "#fca5a5" }}
              onClick={() => void removeContact(chosen.id)}
            >
              Delete
            </button>
          </div>
        </div>
      )}
    </section>
  );
}

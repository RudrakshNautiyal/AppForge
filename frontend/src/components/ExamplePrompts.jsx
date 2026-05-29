const EXAMPLES = [
  "Build a CRM with login, contacts, deal pipeline, analytics dashboard, role-based access for admins and sales reps, and Stripe payments for premium plans.",
  "E-commerce platform with product catalog, cart, checkout, order tracking, inventory management, and admin panel.",
  "Project management tool like Trello: boards, lists, cards, team collaboration, free and pro plans.",
  "Twitter-like social app with posts, likes, follows, trending, DMs, and content moderation.",
  "Clinic management: patient registration, appointments, doctor schedules, medical records, billing.",
];

export default function ExamplePrompts({ onSelect }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="examples-wrap">
      <button className="examples-toggle" onClick={() => setOpen(!open)}>
        {open ? "▲" : "▼"} Examples
      </button>
      {open && (
        <div className="examples-dropdown">
          {EXAMPLES.map((ex, i) => (
            <button
              key={i}
              className="example-item"
              onClick={() => { onSelect(ex); setOpen(false); }}
            >
              {ex.slice(0, 70)}…
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

// Need useState
import { useState } from "react";

"""
Evaluation Framework — 20 test prompts + automated runner.
Run: python eval_runner.py --api http://localhost:8000
"""

import asyncio
import json
import time
import httpx
import argparse
from datetime import datetime

# ── 10 Real product prompts ───────────────────────────────────────────────────
REAL_PROMPTS = [
    {
        "id": "real_01",
        "category": "crm",
        "prompt": "Build a CRM with login, contacts management, deal pipeline, dashboard with analytics, role-based access for admin and sales reps, and a premium plan with Stripe payments."
    },
    {
        "id": "real_02",
        "category": "ecommerce",
        "prompt": "Create an ecommerce platform with product listings, shopping cart, checkout with payments, order tracking, admin panel for inventory management, and customer reviews."
    },
    {
        "id": "real_03",
        "category": "saas",
        "prompt": "Build a project management SaaS like Trello. Users can create boards, lists, and cards. Teams can collaborate. Admins manage billing and seats. Free and pro tiers."
    },
    {
        "id": "real_04",
        "category": "hr",
        "prompt": "HR management system: employee directory, leave management, payroll overview, performance reviews, org chart, and role-based access for HR managers and employees."
    },
    {
        "id": "real_05",
        "category": "marketplace",
        "prompt": "Two-sided marketplace for freelancers. Clients post jobs, freelancers bid, both can message, payments via escrow, ratings, portfolio pages, dispute resolution."
    },
    {
        "id": "real_06",
        "category": "lms",
        "prompt": "Online learning platform where instructors upload courses with videos and quizzes, students enroll and track progress, certificates on completion, and admin manages payouts."
    },
    {
        "id": "real_07",
        "category": "healthcare",
        "prompt": "Clinic management system: patient registration, appointment booking, doctor schedules, medical records, prescription management, billing, and patient portal."
    },
    {
        "id": "real_08",
        "category": "analytics",
        "prompt": "SaaS analytics dashboard that ingests events via API, shows real-time charts, funnel analysis, cohort retention, custom dashboards per workspace, and team management."
    },
    {
        "id": "real_09",
        "category": "social",
        "prompt": "Community platform: user profiles, posts with likes and comments, follow system, hashtags, trending feed, moderation tools for admins, notifications, and DMs."
    },
    {
        "id": "real_10",
        "category": "inventory",
        "prompt": "Inventory management for retail: product catalog, stock tracking, purchase orders, supplier management, low-stock alerts, sales reports, and multi-location support."
    },
]

# ── 10 Edge case prompts ──────────────────────────────────────────────────────
EDGE_CASES = [
    {
        "id": "edge_01",
        "category": "vague",
        "prompt": "Build me an app.",
        "expected_behavior": "Should make assumptions and proceed with a generic CRUD app"
    },
    {
        "id": "edge_02",
        "category": "conflicting",
        "prompt": "Build an app with no login but with role-based access control and private user data.",
        "expected_behavior": "Should detect conflict and resolve by adding auth"
    },
    {
        "id": "edge_03",
        "category": "incomplete",
        "prompt": "Blog platform with comments.",
        "expected_behavior": "Should infer full schema: posts, authors, comments, auth"
    },
    {
        "id": "edge_04",
        "category": "overspecified",
        "prompt": "CRM with contacts, leads, deals, pipelines, campaigns, email sequences, call logs, task management, calendar integration, Slack notifications, Zapier webhooks, AI lead scoring, mobile app, offline mode, SSO with Google, SAML for enterprise, 2FA, audit logs, white-labeling, multi-tenant, custom domains, and an API marketplace.",
        "expected_behavior": "Should handle gracefully without crashing — prioritize core features"
    },
    {
        "id": "edge_05",
        "category": "conflicting_roles",
        "prompt": "Build a platform where admins can see everything but also admins cannot access financial data. Users are admins.",
        "expected_behavior": "Should resolve role conflict with explicit permission rules"
    },
    {
        "id": "edge_06",
        "category": "single_word",
        "prompt": "Twitter",
        "expected_behavior": "Should infer social media app structure from well-known product name"
    },
    {
        "id": "edge_07",
        "category": "non_english_intent",
        "prompt": "मुझे एक todo app बनानी है जिसमें user login हो और tasks manage हो सकें।",
        "expected_behavior": "Should handle non-English input and still produce valid English JSON schema"
    },
    {
        "id": "edge_08",
        "category": "contradictory_tech",
        "prompt": "Build a real-time chat app but it should work without a server and store all data locally with no database.",
        "expected_behavior": "Should document contradictions and make reasonable choices"
    },
    {
        "id": "edge_09",
        "category": "extremely_niche",
        "prompt": "App for beekeepers to track hive inspections, queen activity, honey yield, varroa mite counts, and seasonal treatment schedules.",
        "expected_behavior": "Should generate domain-appropriate schema for niche use case"
    },
    {
        "id": "edge_10",
        "category": "legacy_migration",
        "prompt": "Migrate our Excel-based HR tracking system to a web app. Fields: EmpID, Name, Dept, Joining Date, Salary, Leave Balance, Manager.",
        "expected_behavior": "Should generate exact DB schema from described fields + add standard web app features"
    },
]

ALL_PROMPTS = REAL_PROMPTS + EDGE_CASES


async def run_eval(api_base: str):
    results = []
    print(f"\n{'='*60}")
    print(f"AppForge Evaluation Run — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"API: {api_base}")
    print(f"Total prompts: {len(ALL_PROMPTS)}")
    print(f"{'='*60}\n")

    async with httpx.AsyncClient(timeout=120.0) as client:
        for i, test in enumerate(ALL_PROMPTS, 1):
            print(f"[{i:02d}/{len(ALL_PROMPTS)}] {test['id']} ({test['category']}) — {test['prompt'][:60]}...")
            start = time.time()

            try:
                resp = await client.post(
                    f"{api_base}/generate",
                    json={"prompt": test["prompt"]}
                )
                latency = round(time.time() - start, 2)

                if resp.status_code == 200:
                    data = resp.json()
                    top_keys = list(data.get("final_config", {}).keys())
                    has_all_schemas = all(
                        k in data.get("final_config", {})
                        for k in ["ui_schema", "api_schema", "db_schema", "auth_schema"]
                    )
                    result = {
                        "id": test["id"],
                        "category": test["category"],
                        "success": True,
                        "latency": latency,
                        "retries": data.get("metrics", {}).get("retries", 0),
                        "errors": data.get("errors", []),
                        "assumptions_count": len(data.get("assumptions", [])),
                        "has_all_schemas": has_all_schemas,
                        "top_keys": top_keys,
                    }
                    status = "✅" if has_all_schemas else "⚠️ "
                else:
                    result = {
                        "id": test["id"],
                        "category": test["category"],
                        "success": False,
                        "latency": latency,
                        "error": resp.text[:200],
                    }
                    status = "❌"

            except Exception as e:
                latency = round(time.time() - start, 2)
                result = {
                    "id": test["id"],
                    "category": test["category"],
                    "success": False,
                    "latency": latency,
                    "error": str(e),
                }
                status = "❌"

            results.append(result)
            retries = result.get("retries", "-")
            errors = len(result.get("errors", []))
            print(f"  {status} {latency}s | retries={retries} | errors={errors}\n")

    # ── Summary ───────────────────────────────────────────────────
    successes = sum(1 for r in results if r["success"])
    total = len(results)
    avg_lat = sum(r["latency"] for r in results) / total
    avg_retry = sum(r.get("retries", 0) for r in results) / total

    summary = {
        "run_timestamp": datetime.utcnow().isoformat() + "Z",
        "total": total,
        "successes": successes,
        "failures": total - successes,
        "success_rate": f"{(successes/total)*100:.1f}%",
        "avg_latency_seconds": round(avg_lat, 2),
        "avg_retries_per_request": round(avg_retry, 2),
        "results": results,
    }

    out_path = f"eval_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n{'='*60}")
    print(f"EVALUATION SUMMARY")
    print(f"{'='*60}")
    print(f"Success rate  : {summary['success_rate']} ({successes}/{total})")
    print(f"Avg latency   : {summary['avg_latency_seconds']}s")
    print(f"Avg retries   : {summary['avg_retries_per_request']}")
    print(f"Results saved : {out_path}")
    print(f"{'='*60}\n")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://localhost:8000", help="API base URL")
    args = parser.parse_args()
    asyncio.run(run_eval(args.api))

#!/usr/bin/env python3
"""
seed_data.py -- Seed the CivicPulse AI Postgres database with realistic
development / demo data.

Developed for a throwaway dev database that you can drop and recreate at
will (run `docker compose down -v` + `up` or otherwise re-apply
backend/db/init/001_schema.sql, then re-run this script). It is written
against that schema directly with plain parameterized SQL via `psycopg`
(the psycopg 3 package) -- it does NOT import anything from backend/app,
so it keeps working even while the backend's SQLAlchemy models are being
built out concurrently by someone else.

Usage:
    python scripts/seed_data.py                       # --volume small (default)
    python scripts/seed_data.py --volume full
    python scripts/seed_data.py --volume small --reset
    python scripts/seed_data.py --with-mock-embeddings # best-effort, needs scikit-learn

Environment:
    DATABASE_URL   Postgres connection string. Defaults to the same DB the
                   backend uses in dev:
                       postgresql://civicpulse:civicpulse@localhost:5432/civicpulse
                   NOTE: the repo's .env.example uses the SQLAlchemy-style
                   DSN `postgresql+psycopg://...` for the backend ORM. This
                   script talks to psycopg directly, which wants a plain
                   `postgresql://...` DSN -- the `+psycopg` driver suffix
                   (and `+psycopg2`, if that's ever used) is stripped
                   automatically in `_normalize_dsn()` below, so you can
                   safely export the same DATABASE_URL value used by the
                   backend and this script will cope.

This script is NOT idempotent in the strict sense -- re-running it without
--reset will simply add another batch of rows on top of whatever is
already there (fine for demos, less fine for repeated CI runs). Use
--reset for a clean slate; it truncates every table this script writes to
(but leaves the `roles` table alone, since those five rows are seeded by
the schema file itself and are structural, not sample data).

Complaint embeddings and knowledge-base embeddings are intentionally left
out of scope here -- see scripts/ingest_knowledge.py for the knowledge
side. `complaints.embedding` is left NULL by default, matching the brief
("embeddings are the backend's / ingest script's job"), unless you pass
--with-mock-embeddings, in which case a best-effort local embedding is
computed with scikit-learn's HashingVectorizer (see
`mock_embedding()` below) purely so duplicate-detection has something to
demo immediately without the backend running. That flag is optional and
unverified since Python isn't runnable in the environment this script was
authored in -- double check it once scikit-learn is available.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone

try:
    import psycopg
except ImportError:  # pragma: no cover - helpful message if run too early
    print(
        "ERROR: the 'psycopg' package (psycopg 3) is not installed.\n"
        "Install it with: pip install \"psycopg[binary]\"\n"
        "(see requirements-scripts.txt at the repo root)",
        file=sys.stderr,
    )
    raise

DEFAULT_DSN = "postgresql://civicpulse:civicpulse@localhost:5432/civicpulse"
CITY_NAME = "Rivermoor"

# ============================================================
# Static reference data
# ============================================================

# (name, code, description, keywords, default_sla_hours)
# First 8 are used for --volume small; all 10 for --volume full.
DEPARTMENTS_ALL = [
    (
        "Roads & Transportation Department",
        "ROADS",
        "Maintains public roads, footpaths, bridges, and road-surface markings across Rivermoor.",
        ["pothole", "road damage", "street damage", "asphalt", "road marking", "footpath", "sidewalk crack", "bridge damage"],
        72,
    ),
    (
        "Sanitation & Waste Management Department",
        "SANITATION",
        "Manages household waste collection, street cleaning, and enforcement against illegal dumping.",
        ["garbage", "trash", "waste", "dumping", "litter", "bin overflow", "collection missed"],
        72,
    ),
    (
        "Water Supply & Drainage Department",
        "WATER",
        "Maintains piped water supply, storm drains, and sewage drainage infrastructure.",
        ["water leak", "pipe burst", "drainage", "sewage", "waterlogging", "no water", "low pressure", "drain blocked"],
        72,
    ),
    (
        "Electrical & Streetlight Department",
        "ELECTRICAL",
        "Maintains public street lighting and responds to electrical safety hazards on municipal property.",
        ["streetlight", "street light", "power line", "exposed wire", "electrical hazard", "transformer", "sparking"],
        72,
    ),
    (
        "Parks & Public Spaces Department",
        "PARKS",
        "Maintains public parks, playgrounds, green belts, and roadside trees.",
        ["fallen tree", "park", "playground", "garden", "bench", "overgrown", "tree branch"],
        168,
    ),
    (
        "Public Health & Vector Control Department",
        "HEALTH",
        "Handles stray-animal, pest, and unsanitary-condition complaints affecting public health.",
        ["stray dog", "stray cattle", "mosquito", "stagnant water", "unsanitary", "animal carcass", "pest"],
        72,
    ),
    (
        "Traffic & Transportation Management Department",
        "TRAFFIC",
        "Manages traffic signals, illegal parking enforcement, and road-encroachment complaints.",
        ["traffic signal", "traffic light", "illegal parking", "encroachment", "road blockage"],
        24,
    ),
    (
        "Building & Urban Planning Department",
        "BUILDING",
        "Enforces building codes and responds to unsafe or unauthorized construction reports.",
        ["illegal construction", "unsafe building", "building violation", "unauthorized structure", "construction debris"],
        168,
    ),
    (
        "Public Infrastructure & Utilities Department",
        "INFRA",
        "Maintains public-facing municipal infrastructure such as bus shelters and public amenities.",
        ["bus shelter", "public toilet", "damaged property", "sidewalk railing", "public bench damage"],
        72,
    ),
    (
        "Noise & Environmental Compliance Department",
        "ENVIRONMENT",
        "Investigates noise complaints and industrial or construction pollution reports.",
        ["noise complaint", "loudspeaker", "air pollution", "industrial smoke", "construction noise"],
        168,
    ),
]

# category name, template group tag, keywords
CATEGORIES_BY_DEPT_CODE = {
    "ROADS": [
        ("Potholes", "pothole", ["pothole", "hole in road", "road cavity"]),
        ("Road Damage & Cracking", "road_damage", ["road damage", "cracked road", "asphalt damage", "road subsidence"]),
        ("Faded Road Markings", "road_marking", ["road marking", "faded lane", "crossing marking"]),
    ],
    "SANITATION": [
        ("Missed Garbage Collection", "garbage_missed", ["missed collection", "garbage not collected", "trash pickup"]),
        ("Illegal Dumping", "illegal_dumping", ["illegal dumping", "dumped waste", "roadside dumping"]),
        ("Overflowing Public Bins", "bin_overflow", ["overflowing bin", "litter bin full", "bin overflow"]),
    ],
    "WATER": [
        ("Water Leakage / Burst Pipe", "water_leak", ["water leak", "burst pipe", "pipeline leak"]),
        ("Drainage Blockage", "drainage", ["drain blocked", "waterlogging", "storm drain clogged"]),
        ("Sewage Overflow", "sewage", ["sewage overflow", "sewage smell", "open sewage"]),
    ],
    "ELECTRICAL": [
        ("Streetlight Outage", "streetlight", ["streetlight not working", "light out", "dark street"]),
        ("Exposed Wiring Hazard", "exposed_wire", ["exposed wire", "live wire", "hanging cable"]),
        ("Sparking Transformer / Junction Box", "sparking", ["sparking", "transformer fault", "junction box"]),
    ],
    "PARKS": [
        ("Fallen Tree", "fallen_tree", ["fallen tree", "tree fell", "tree blocking road"]),
        ("Playground Equipment Damage", "playground", ["playground broken", "swing broken", "slide damaged"]),
        ("Park Maintenance", "park_maintenance", ["overgrown", "bench broken", "park fence damaged"]),
    ],
    "HEALTH": [
        ("Stray Animal Concern", "stray_animal", ["stray dog", "stray cattle", "animal bite risk"]),
        ("Mosquito Breeding / Stagnant Water", "mosquito", ["mosquito", "stagnant water", "breeding ground"]),
        ("Unsanitary Public Area", "unsanitary", ["unsanitary", "foul smell", "public health hazard"]),
    ],
    "TRAFFIC": [
        ("Traffic Signal Malfunction", "traffic_signal", ["signal not working", "traffic light out", "blinking signal"]),
        ("Illegal Parking / Encroachment", "illegal_parking", ["illegal parking", "encroachment", "blocked footpath"]),
    ],
    "BUILDING": [
        ("Illegal Construction", "illegal_construction", ["illegal construction", "unauthorized structure", "construction without permit"]),
        ("Unsafe Structure", "unsafe_structure", ["unsafe building", "building collapse risk", "structural damage"]),
    ],
    "INFRA": [
        ("Damaged Public Property", "damaged_property", ["bus shelter damaged", "public bench broken", "damaged railing"]),
        ("Public Toilet Maintenance", "public_toilet", ["public toilet", "restroom maintenance", "sanitation facility"]),
    ],
    "ENVIRONMENT": [
        ("Noise Complaint", "noise", ["loud noise", "loudspeaker", "night noise"]),
        ("Air / Industrial Pollution", "pollution", ["smoke", "air pollution", "industrial emission"]),
    ],
}

# short, reusable detail phrases per template group, used to build
# realistic-but-fictional descriptions
DETAILS = {
    "pothole": [
        "A large pothole has formed on the road surface, causing vehicles to swerve suddenly.",
        "A deep pothole near the intersection is getting worse after recent rain.",
    ],
    "road_damage": [
        "A section of the road surface has cracked and is sinking in the middle of the lane.",
        "The road surface near the bus stop has caved in slightly and is uneven.",
    ],
    "road_marking": [
        "The lane markings at this stretch have faded completely and are hard to see at night.",
        "The pedestrian crossing markings are barely visible after repeated repaving.",
    ],
    "garbage_missed": [
        "Household garbage has not been collected for several days on this street.",
        "The scheduled collection was skipped this week and bins are piling up.",
    ],
    "illegal_dumping": [
        "A pile of construction debris and household waste has been dumped on the roadside.",
        "Someone has been repeatedly dumping garbage bags on the vacant plot here.",
    ],
    "bin_overflow": [
        "The public litter bin is overflowing and waste is spilling onto the footpath.",
        "The community bin has not been emptied and is attracting stray animals.",
    ],
    "water_leak": [
        "A water pipe appears to have burst and is flooding part of the street.",
        "There is a continuous water leak from an underground pipe near the footpath.",
    ],
    "drainage": [
        "The storm drain is completely blocked and rainwater is pooling on the road.",
        "Waterlogging occurs every time it rains because the drain here is clogged.",
    ],
    "sewage": [
        "Raw sewage is overflowing from a manhole onto the street.",
        "There is a strong sewage smell and visible overflow near the drain cover.",
    ],
    "streetlight": [
        "The streetlight on this stretch has been out for several nights.",
        "Several consecutive streetlights are not working, leaving the road very dark.",
    ],
    "exposed_wire": [
        "A live wire is hanging low over the footpath and looks dangerous.",
        "Exposed electrical wiring is visible near the utility pole close to a bus stop.",
    ],
    "sparking": [
        "The junction box on the pole has been sparking intermittently.",
        "A transformer near the market has been making a loud buzzing and sparking sound.",
    ],
    "fallen_tree": [
        "A large tree has fallen across the road and is blocking traffic.",
        "A tree branch has come down and is partially blocking the footpath.",
    ],
    "playground": [
        "The swing set at the park has a broken chain and is unsafe for children.",
        "The slide in the playground has a sharp broken edge.",
    ],
    "park_maintenance": [
        "The park benches are broken and the hedges are severely overgrown.",
        "The park fencing is damaged and the walking path has uneven paving.",
    ],
    "stray_animal": [
        "A pack of stray dogs has been aggressive toward pedestrians on this street.",
        "Stray cattle have been blocking traffic and grazing near the market.",
    ],
    "mosquito": [
        "Stagnant water has collected in a construction pit and is breeding mosquitoes.",
        "An uncovered water tank on public land is a mosquito breeding ground.",
    ],
    "unsanitary": [
        "There is a persistent foul smell and unsanitary conditions near the market.",
        "Garbage and standing water have created an unsanitary public health hazard here.",
    ],
    "traffic_signal": [
        "The traffic signal at this junction has been stuck on red for both directions.",
        "The traffic light is blinking yellow constantly and causing confusion.",
    ],
    "illegal_parking": [
        "Vehicles are illegally parked on the footpath, blocking pedestrian access.",
        "Encroaching stalls have taken over half the road, causing daily congestion.",
    ],
    "illegal_construction": [
        "An unauthorized structure is being built that appears to encroach on public land.",
        "Construction is proceeding without a visible permit notice on site.",
    ],
    "unsafe_structure": [
        "An old building nearby has visible cracks and looks structurally unsafe.",
        "A boundary wall is leaning and looks at risk of collapse onto the footpath.",
    ],
    "damaged_property": [
        "The public bus shelter has a broken roof panel and shattered glass.",
        "A public bench and railing near the plaza have been damaged.",
    ],
    "public_toilet": [
        "The public toilet facility is out of order and needs urgent cleaning and repair.",
        "The public restroom has a broken door and non-functional plumbing.",
    ],
    "noise": [
        "A commercial loudspeaker has been running late into the night, disturbing residents.",
        "Construction noise from a nearby site continues well past permitted hours.",
    ],
    "pollution": [
        "A nearby workshop is emitting thick smoke that is affecting air quality on the street.",
        "Dust and fumes from an industrial unit are affecting nearby residents.",
    ],
}

# (name, code, lat, lng) -- fictional Rivermoor city bounding box
WARDS_ALL = [
    ("Lakeside Ward", "LAKESIDE", 38.912, -94.703),
    ("Old Town Ward", "OLDTOWN", 38.935, -94.681),
    ("Riverside Ward", "RIVERSIDE", 38.897, -94.652),
    ("Greenfield Ward", "GREENFIELD", 38.958, -94.640),
    ("Northgate Ward", "NORTHGATE", 38.971, -94.610),
    ("Hilltop Ward", "HILLTOP", 38.884, -94.598),
    ("Eastbrook Ward", "EASTBROOK", 38.921, -94.573),
    ("Southport Ward", "SOUTHPORT", 38.862, -94.635),
    ("Millpond Ward", "MILLPOND", 38.947, -94.706),
    ("Fairview Ward", "FAIRVIEW", 38.903, -94.590),
    ("Westbridge Ward", "WESTBRIDGE", 38.930, -94.723),
    ("Cedar Heights Ward", "CEDARHEIGHTS", 38.978, -94.665),
]

STREETS = [
    "Elm Street", "Maple Avenue", "5th Cross Road", "Church Street", "Station Road",
    "Lake View Road", "Hilltop Lane", "Market Street", "Riverside Drive", "Oak Street",
    "Cedar Lane", "Broadway", "Mill Road", "Harbor Street", "Willow Court",
]

FIRST_NAMES = [
    "James", "Maria", "Ahmed", "Priya", "David", "Sofia", "Wei", "Fatima", "Daniel",
    "Elena", "Michael", "Aisha", "Noah", "Grace", "Lucas", "Amara", "Ethan", "Yuki",
    "Olivia", "Carlos", "Hannah", "Ravi", "Emma", "Kofi", "Isabella", "Sam", "Nadia",
    "Liam", "Chloe", "Omar",
]
LAST_NAMES = [
    "Whitfield", "Nguyen", "Okafor", "Patel", "Larsen", "Rossi", "Chen", "Haddad",
    "Novak", "Sullivan", "Kowalski", "Diallo", "Sato", "Fernandez", "O'Brien",
    "Andersson", "Mensah", "Ivanov", "Reyes", "Kimura", "Duarte", "Osei", "Bianchi",
    "Malik", "Frost", "Nakamura",
]

DESIGNATIONS = [
    "Field Inspector", "Maintenance Technician", "Field Engineer",
    "Sanitation Supervisor", "Line Technician", "Horticulture Officer",
    "Junior Engineer", "Field Officer",
]

RESOLUTION_HOURS = {"critical": 4, "high": 24, "medium": 72, "low": 168}
ESCALATION_HOURS = {p: max(1, round(h * 0.6)) for p, h in RESOLUTION_HOURS.items()}

STATUSES = ["submitted", "ai_analyzed", "assigned", "in_progress", "resolved", "verified", "closed", "reopened"]
STATUS_WEIGHTS = [0.10, 0.08, 0.10, 0.15, 0.20, 0.14, 0.18, 0.05]
PRIORITIES = ["low", "medium", "high", "critical"]
PRIORITY_WEIGHTS = [0.20, 0.40, 0.25, 0.15]

TABLES_TO_TRUNCATE = [
    "audit_logs", "notifications", "citizen_feedback", "resolution_verifications",
    "resolution_evidence", "sla_instances", "sla_policies", "duplicate_matches",
    "ai_recommendations", "ai_analyses", "complaint_status_history",
    "complaint_assignments", "complaint_attachments", "complaints",
    "complaint_categories", "officers", "user_roles", "wards", "departments", "users",
]

counts = {}


def bump(table, n=1):
    counts[table] = counts.get(table, 0) + n


# ============================================================
# Small helpers
# ============================================================

def _normalize_dsn(raw: str) -> str:
    for prefix in ("postgresql+psycopg2://", "postgresql+psycopg://"):
        if raw.startswith(prefix):
            return "postgresql://" + raw[len(prefix):]
    return raw


def get_dsn() -> str:
    raw = os.environ.get("DATABASE_URL", DEFAULT_DSN)
    return _normalize_dsn(raw)


def new_id() -> uuid.UUID:
    return uuid.uuid4()


def get_counts(volume: str) -> dict:
    if volume == "full":
        return {
            "departments": 10,
            "wards": 12,
            "officers": 50,
            "citizens": 500,
            "complaints": 520,
            "duplicate_pairs": 20,
        }
    return {
        "departments": 8,
        "wards": 8,
        "officers": 18,
        "citizens": 25,
        "complaints": 80,
        "duplicate_pairs": 7,
    }


def rand_name():
    return random.choice(FIRST_NAMES), random.choice(LAST_NAMES)


def jitter(value: float, spread: float = 0.008) -> float:
    return value + random.uniform(-spread, spread)


def mock_embedding(text: str):
    """
    Best-effort local embedding, mirroring the approach the backend's mock
    embedding provider is expected to use (see backend/app/ai/embeddings_mock.py
    once written): scikit-learn's HashingVectorizer to a fixed 1536-dim
    space, L2-normalized. Only used if --with-mock-embeddings is passed.
    Returns a JSON array literal string like "[0.1,0.2,...]" (cast to jsonb
    on insert -- see SQL_UPDATE_COMPLAINT_EMBEDDING), or None if
    scikit-learn isn't installed.
    """
    try:
        from sklearn.feature_extraction.text import HashingVectorizer
    except ImportError:
        return None
    vectorizer = HashingVectorizer(n_features=1536, alternate_sign=False, norm="l2")
    vec = vectorizer.transform([text]).toarray()[0]
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


# ============================================================
# SQL statements
# ============================================================

SQL_INSERT_DEPARTMENTS = """
INSERT INTO departments (id, name, code, description, keywords, default_sla_hours)
VALUES (%s, %s, %s, %s, %s::text[], %s)
"""

SQL_INSERT_WARDS = """
INSERT INTO wards (id, name, code, city, center_lat, center_lng)
VALUES (%s, %s, %s, %s, %s, %s)
"""

SQL_INSERT_USERS = """
INSERT INTO users (id, email, full_name, phone, preferred_language, auth_provider, external_auth_id, is_active, created_at, updated_at)
VALUES (%s, %s, %s, %s, %s, %s::auth_provider_enum, %s, %s, %s, %s)
"""

SQL_INSERT_USER_ROLES = """
INSERT INTO user_roles (id, user_id, role_id, department_id)
VALUES (%s, %s, %s, %s)
"""

SQL_INSERT_OFFICERS = """
INSERT INTO officers (id, user_id, department_id, ward_id, designation, is_available, max_active_complaints)
VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

SQL_INSERT_CATEGORIES = """
INSERT INTO complaint_categories (id, name, department_id, parent_category_id, keywords)
VALUES (%s, %s, %s, %s, %s::text[])
"""

SQL_INSERT_COMPLAINTS = """
INSERT INTO complaints (
  id, citizen_id, category_id, department_id, ward_id, title, description,
  status, priority, location_lat, location_lng, location_address, language,
  source, created_at, updated_at, resolved_at
) VALUES (
  %s, %s, %s, %s, %s, %s, %s,
  %s::complaint_status_enum, %s::complaint_priority_enum, %s, %s, %s, %s,
  %s::complaint_source_enum, %s, %s, %s
)
"""

SQL_UPDATE_COMPLAINT_EMBEDDING = "UPDATE complaints SET embedding = %s::jsonb WHERE id = %s"

SQL_INSERT_ATTACHMENTS = """
INSERT INTO complaint_attachments (id, complaint_id, file_url, file_type, uploaded_by, is_before_photo, is_after_photo, created_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

SQL_INSERT_ASSIGNMENTS = """
INSERT INTO complaint_assignments (id, complaint_id, officer_id, assigned_by, assignment_reason, status, assigned_at, accepted_at, completed_at)
VALUES (%s, %s, %s, %s, %s, %s::assignment_status_enum, %s, %s, %s)
"""

SQL_INSERT_STATUS_HISTORY = """
INSERT INTO complaint_status_history (id, complaint_id, old_status, new_status, changed_by, notes, created_at)
VALUES (%s, %s, %s::complaint_status_enum, %s::complaint_status_enum, %s, %s, %s)
"""

SQL_INSERT_AI_ANALYSES = """
INSERT INTO ai_analyses (id, complaint_id, provider, suggested_category_id, suggested_department_id, suggested_priority, sentiment, summary, confidence_score, raw_response, created_at)
VALUES (%s, %s, %s::ai_provider_enum, %s, %s, %s::complaint_priority_enum, %s::sentiment_enum, %s, %s, %s::jsonb, %s)
"""

SQL_INSERT_DUPLICATES = """
INSERT INTO duplicate_matches (id, complaint_id, matched_complaint_id, similarity_score, method, status, created_at)
VALUES (%s, %s, %s, %s, %s::duplicate_method_enum, %s::duplicate_status_enum, %s)
"""

SQL_INSERT_SLA_POLICIES = """
INSERT INTO sla_policies (id, department_id, category_id, priority, resolution_hours, escalation_hours, created_at)
VALUES (%s, %s, %s, %s::complaint_priority_enum, %s, %s, %s)
"""

SQL_INSERT_SLA_INSTANCES = """
INSERT INTO sla_instances (id, complaint_id, sla_policy_id, due_at, escalated_at, breached, status)
VALUES (%s, %s, %s, %s, %s, %s, %s::sla_status_enum)
"""

SQL_INSERT_RESOLUTION_EVIDENCE = """
INSERT INTO resolution_evidence (id, complaint_id, officer_id, evidence_type, file_url, notes, created_at)
VALUES (%s, %s, %s, %s::evidence_type_enum, %s, %s, %s)
"""

SQL_INSERT_RESOLUTION_VERIFICATIONS = """
INSERT INTO resolution_verifications (id, complaint_id, method, match_score, verified, verified_by, notes, created_at)
VALUES (%s, %s, %s::verification_method_enum, %s, %s, %s, %s, %s)
"""

SQL_INSERT_CITIZEN_FEEDBACK = """
INSERT INTO citizen_feedback (id, complaint_id, citizen_id, rating, comment, created_at)
VALUES (%s, %s, %s, %s, %s, %s)
"""


# ============================================================
# Reset
# ============================================================

def reset_db(cur):
    print("--reset passed: truncating seed-owned tables (roles table is left intact)...")
    table_list = ", ".join(TABLES_TO_TRUNCATE)
    cur.execute(f"TRUNCATE TABLE {table_list} RESTART IDENTITY CASCADE")
    cur.execute("ALTER SEQUENCE complaint_number_seq RESTART WITH 1001")


# ============================================================
# Seeding steps
# ============================================================

def seed_departments(cur, n_departments):
    rows = []
    dept_ids = []
    dept_meta = {}  # code -> dict(id, name, default_sla_hours)
    for name, code, description, keywords, default_sla_hours in DEPARTMENTS_ALL[:n_departments]:
        dept_id = new_id()
        rows.append((dept_id, name, code, description, keywords, default_sla_hours))
        dept_ids.append(dept_id)
        dept_meta[code] = {"id": dept_id, "name": name, "default_sla_hours": default_sla_hours}
    cur.executemany(SQL_INSERT_DEPARTMENTS, rows)
    bump("departments", len(rows))
    return dept_meta


def seed_wards(cur, n_wards):
    rows = []
    wards = []
    for name, code, lat, lng in WARDS_ALL[:n_wards]:
        ward_id = new_id()
        rows.append((ward_id, name, code, CITY_NAME, lat, lng))
        wards.append({"id": ward_id, "name": name, "code": code, "lat": lat, "lng": lng})
    cur.executemany(SQL_INSERT_WARDS, rows)
    bump("wards", len(rows))
    return wards


def seed_categories(cur, dept_meta):
    rows = []
    categories = []  # list of dict(id, name, department_id, department_code, group, keywords)
    for code, cat_list in CATEGORIES_BY_DEPT_CODE.items():
        if code not in dept_meta:
            continue
        dept_id = dept_meta[code]["id"]
        for name, group, keywords in cat_list:
            cat_id = new_id()
            rows.append((cat_id, name, dept_id, None, keywords))
            categories.append({
                "id": cat_id, "name": name, "department_id": dept_id,
                "department_code": code, "group": group, "keywords": keywords,
            })
    cur.executemany(SQL_INSERT_CATEGORIES, rows)
    bump("complaint_categories", len(rows))
    return categories


def fetch_roles(cur):
    cur.execute("SELECT id, name FROM roles")
    return {name: role_id for role_id, name in cur.fetchall()}


def seed_staff(cur, roles, dept_meta, wards, n_officers):
    """Seeds field officers, department managers, government admins, and one
    super admin. Returns (officers list, dept_manager_map[dept_id]->user_id)."""
    user_rows = []
    user_role_rows = []
    officer_rows = []
    officers = []  # list of dict(id, user_id, department_id, ward_id, full_name)
    dept_manager_map = {}
    email_counter = 0

    dept_codes = list(dept_meta.keys())

    # --- field officers, spread across departments ---
    base = n_officers // len(dept_codes)
    remainder = n_officers % len(dept_codes)
    for i, code in enumerate(dept_codes):
        n_for_dept = base + (1 if i < remainder else 0)
        dept_id = dept_meta[code]["id"]
        for _ in range(n_for_dept):
            email_counter += 1
            first, last = rand_name()
            email = f"officer.{first.lower()}.{last.lower()}{email_counter}@example.com"
            phone = f"+1-555-{1000 + email_counter:04d}"
            user_id = new_id()
            user_rows.append((user_id, email, f"{first} {last}", phone, "en", "email", None, True,
                               datetime.now(timezone.utc), datetime.now(timezone.utc)))
            user_role_rows.append((new_id(), user_id, roles["field_officer"], dept_id))
            ward = random.choice(wards)
            officer_id = new_id()
            officer_rows.append((
                officer_id, user_id, dept_id, ward["id"],
                random.choice(DESIGNATIONS), True, random.choice([10, 12, 15, 18, 20]),
            ))
            officers.append({
                "id": officer_id, "user_id": user_id, "department_id": dept_id,
                "ward_id": ward["id"], "full_name": f"{first} {last}",
            })

    # --- department managers, one per department ---
    for code in dept_codes:
        email_counter += 1
        first, last = rand_name()
        email = f"manager.{code.lower()}{email_counter}@example.com"
        phone = f"+1-555-{2000 + email_counter:04d}"
        user_id = new_id()
        user_rows.append((user_id, email, f"{first} {last}", phone, "en", "email", None, True,
                           datetime.now(timezone.utc), datetime.now(timezone.utc)))
        user_role_rows.append((new_id(), user_id, roles["department_manager"], dept_meta[code]["id"]))
        dept_manager_map[dept_meta[code]["id"]] = {"user_id": user_id, "full_name": f"{first} {last}"}

    # --- government admins (2) ---
    gov_admin_ids = []
    for i in range(2):
        email_counter += 1
        first, last = rand_name()
        email = f"admin{email_counter}@example.com"
        phone = f"+1-555-{3000 + email_counter:04d}"
        user_id = new_id()
        user_rows.append((user_id, email, f"{first} {last}", phone, "en", "email", None, True,
                           datetime.now(timezone.utc), datetime.now(timezone.utc)))
        user_role_rows.append((new_id(), user_id, roles["government_admin"], None))
        gov_admin_ids.append(user_id)

    # --- super admin (1), fixed demo-login-friendly email ---
    super_admin_id = new_id()
    user_rows.append((super_admin_id, "superadmin@example.com", "Alex Sterling", "+1-555-9000", "en",
                       "email", None, True, datetime.now(timezone.utc), datetime.now(timezone.utc)))
    user_role_rows.append((new_id(), super_admin_id, roles["super_admin"], None))

    cur.executemany(SQL_INSERT_USERS, user_rows)
    bump("users", len(user_rows))
    cur.executemany(SQL_INSERT_USER_ROLES, user_role_rows)
    bump("user_roles", len(user_role_rows))
    cur.executemany(SQL_INSERT_OFFICERS, officer_rows)
    bump("officers", len(officer_rows))

    return officers, dept_manager_map, gov_admin_ids, super_admin_id


def seed_citizens(cur, roles, n_citizens):
    user_rows = []
    user_role_rows = []
    citizens = []
    for i in range(n_citizens):
        first, last = rand_name()
        email = f"citizen.{first.lower()}.{last.lower()}{i}@example.com"
        phone = f"+1-555-{5000 + i:04d}"
        auth_provider = random.choices(["email", "google"], weights=[0.85, 0.15])[0]
        external_auth_id = f"google-oauth2|{uuid.uuid4().hex[:16]}" if auth_provider == "google" else None
        created_at = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 90))
        user_id = new_id()
        user_rows.append((user_id, email, f"{first} {last}", phone, "en", auth_provider, external_auth_id, True,
                           created_at, created_at))
        user_role_rows.append((new_id(), user_id, roles["citizen"], None))
        citizens.append({"id": user_id, "full_name": f"{first} {last}"})
    cur.executemany(SQL_INSERT_USERS, user_rows)
    bump("users", len(user_rows))
    cur.executemany(SQL_INSERT_USER_ROLES, user_role_rows)
    bump("user_roles", len(user_role_rows))
    return citizens


def build_description(category_name, group, street, ward_name, priority):
    detail = random.choice(DETAILS.get(group, [
        "A resident has reported this issue and it needs inspection.",
    ]))
    text = f"{detail} Location: near {street}, {ward_name}, {CITY_NAME}."
    if priority in ("high", "critical"):
        text += " This is a safety concern and needs prompt attention."
    return text


def seed_complaints(cur, categories, wards, citizens, total_complaints, num_duplicate_pairs, now):
    """Generates `total_complaints - num_duplicate_pairs` base complaints,
    then clones `num_duplicate_pairs` of them into near-duplicate reports.
    Returns the full list of complaint dicts (base + duplicates)."""
    base_count = max(1, total_complaints - num_duplicate_pairs)
    complaints = []

    for _ in range(base_count):
        cat = random.choice(categories)
        ward = random.choice(wards)
        citizen = random.choice(citizens)
        street = random.choice(STREETS)
        priority = random.choices(PRIORITIES, weights=PRIORITY_WEIGHTS)[0]
        status = random.choices(STATUSES, weights=STATUS_WEIGHTS)[0]
        created_at = now - timedelta(
            days=random.uniform(0, 45), hours=random.uniform(0, 23), minutes=random.uniform(0, 59)
        )
        description = build_description(cat["name"], cat["group"], street, ward["name"], priority)
        title = f"{cat['name']} - {street}"[:255]
        lat = jitter(ward["lat"])
        lng = jitter(ward["lng"])
        source = random.choices(["web", "voice"], weights=[0.85, 0.15])[0]

        complaints.append({
            "id": new_id(),
            "citizen_id": citizen["id"],
            "category_id": cat["id"],
            "department_id": cat["department_id"],
            "department_code": cat["department_code"],
            "ward_id": ward["id"],
            "ward_name": ward["name"],
            "category_name": cat["name"],
            "group": cat["group"],
            "title": title,
            "description": description,
            "status": status,
            "priority": priority,
            "lat": lat,
            "lng": lng,
            "address": f"{street}, {ward['name']}, {CITY_NAME}",
            "source": source,
            "created_at": created_at,
            "street": street,
        })

    # a handful of complaints deliberately backdated far enough that they'll
    # read as at_risk / breached against today's SLA clock, regardless of
    # priority
    force_stale_count = min(6, len(complaints))
    for c in random.sample(complaints, force_stale_count):
        c["created_at"] = now - timedelta(days=random.uniform(20, 44))
        if c["status"] in ("resolved", "verified", "closed", "reopened"):
            c["status"] = random.choice(["assigned", "in_progress"])

    # ensure every status and priority value appears at least twice
    def top_up(field, values):
        present = {c[field] for c in complaints}
        missing = [v for v in values if v not in present]
        for v in missing:
            random.choice(complaints)[field] = v

    top_up("status", STATUSES)
    top_up("priority", PRIORITIES)

    # --- near-duplicate pairs ---
    candidates = [c for c in complaints if c["status"] != "closed"] or complaints
    originals = random.sample(candidates, min(num_duplicate_pairs, len(candidates)))
    duplicates = []
    for orig in originals:
        dup_citizen = random.choice(citizens)
        dup_created = orig["created_at"] + timedelta(hours=random.uniform(0.5, 30))
        if dup_created > now:
            dup_created = now - timedelta(minutes=random.uniform(5, 120))
        dup = dict(orig)
        dup["id"] = new_id()
        dup["citizen_id"] = dup_citizen["id"]
        dup["created_at"] = dup_created
        dup["status"] = random.choices(STATUSES, weights=STATUS_WEIGHTS)[0]
        dup["lat"] = jitter(orig["lat"], spread=0.001)
        dup["lng"] = jitter(orig["lng"], spread=0.001)
        variation = random.choice([
            "Also noticed by another resident nearby - ",
            "Reporting the same issue again, still not fixed - ",
            "",
        ])
        dup["description"] = variation + orig["description"]
        dup["title"] = orig["title"]
        dup["_duplicate_of"] = orig["id"]
        duplicates.append(dup)

    complaints.extend(duplicates)

    rows = []
    for c in complaints:
        resolved_at = compute_resolved_at(c["created_at"], c["priority"], c["status"], now)
        c["resolved_at"] = resolved_at
        c["updated_at"] = resolved_at or c["created_at"]
        rows.append((
            c["id"], c["citizen_id"], c["category_id"], c["department_id"], c["ward_id"],
            c["title"], c["description"], c["status"], c["priority"],
            c["lat"], c["lng"], c["address"], "en", c["source"],
            c["created_at"], c["updated_at"], c["resolved_at"],
        ))
    cur.executemany(SQL_INSERT_COMPLAINTS, rows)
    bump("complaints", len(rows))

    return complaints, [(d["_duplicate_of"], d["id"]) for d in duplicates]


def compute_resolved_at(created_at, priority, status, now):
    """complaints.resolved_at reflects *current* resolution state -- NULL
    for anything not currently resolved, including 'reopened' (since a
    reopened complaint is unresolved again)."""
    if status in ("resolved", "verified", "closed"):
        resolution_hours = RESOLUTION_HOURS[priority]
        factor = random.uniform(0.25, 1.6)  # sometimes within SLA, sometimes late
        resolved_at = created_at + timedelta(hours=resolution_hours * factor)
        if resolved_at > now:
            resolved_at = now - timedelta(hours=random.uniform(0, 2))
        return resolved_at
    return None


def seed_attachments(cur, complaints):
    rows = []
    for c in complaints:
        if random.random() < 0.5:
            rows.append((
                new_id(), c["id"],
                f"https://storage.civicpulse.local/mock/complaints/{c['id']}/citizen_photo.jpg",
                "image/jpeg", c["citizen_id"], False, False,
                c["created_at"] + timedelta(minutes=random.uniform(1, 20)),
            ))
    cur.executemany(SQL_INSERT_ATTACHMENTS, rows)
    bump("complaint_attachments", len(rows))


def seed_ai_analyses(cur, complaints, categories_by_id):
    rows = []
    for c in complaints:
        matches_original = random.random() < 0.85
        if matches_original:
            suggested_category_id = c["category_id"]
            suggested_department_id = c["department_id"]
        else:
            alt = random.choice([cat for cat in categories_by_id.values() if cat["department_id"] == c["department_id"]] or [None])
            suggested_category_id = alt["id"] if alt else c["category_id"]
            suggested_department_id = c["department_id"]

        if random.random() < 0.8:
            suggested_priority = c["priority"]
        else:
            suggested_priority = random.choices(PRIORITIES, weights=PRIORITY_WEIGHTS)[0]

        if c["priority"] in ("critical", "high"):
            sentiment = random.choices(["negative", "neutral"], weights=[0.75, 0.25])[0]
        elif c["priority"] == "medium":
            sentiment = random.choices(["negative", "neutral", "positive"], weights=[0.4, 0.45, 0.15])[0]
        else:
            sentiment = random.choices(["neutral", "positive", "negative"], weights=[0.5, 0.3, 0.2])[0]

        confidence = round(random.uniform(0.62, 0.97), 3)
        summary = (
            f"Citizen reports \"{c['category_name'].lower()}\" near {c['street']} in "
            f"{c['ward_name']}. AI suggests {suggested_priority} priority, routed to the "
            f"relevant department."
        )
        raw_response = json.dumps({
            "model": "mock-triage-v1",
            "matched_keywords": [c["group"]],
            "suggested_category_id": str(suggested_category_id),
            "suggested_priority": suggested_priority,
            "confidence": confidence,
        })
        created_at = c["created_at"] + timedelta(minutes=random.uniform(1, 15))
        rows.append((
            new_id(), c["id"], "mock", suggested_category_id, suggested_department_id,
            suggested_priority, sentiment, summary, confidence, raw_response, created_at,
        ))
    cur.executemany(SQL_INSERT_AI_ANALYSES, rows)
    bump("ai_analyses", len(rows))


def seed_duplicate_matches(cur, pairs, complaints_by_id):
    rows = []
    for orig_id, dup_id in pairs:
        dup = complaints_by_id[dup_id]
        similarity = round(random.uniform(0.84, 0.97), 3)
        status = random.choices(["pending_review", "confirmed", "rejected"], weights=[0.55, 0.35, 0.10])[0]
        rows.append((
            new_id(), dup_id, orig_id, similarity, "mock_vector", status,
            dup["created_at"] + timedelta(minutes=random.uniform(1, 10)),
        ))
    cur.executemany(SQL_INSERT_DUPLICATES, rows)
    bump("duplicate_matches", len(rows))


def seed_sla_policies(cur, dept_meta):
    rows = []
    policy_map = {}  # (department_id, priority) -> policy_id
    now = datetime.now(timezone.utc)
    for code, meta in dept_meta.items():
        dept_id = meta["id"]
        for priority in PRIORITIES:
            policy_id = new_id()
            resolution_hours = RESOLUTION_HOURS[priority]
            escalation_hours = ESCALATION_HOURS[priority]
            rows.append((policy_id, dept_id, None, priority, resolution_hours, escalation_hours, now))
            policy_map[(dept_id, priority)] = {
                "id": policy_id, "resolution_hours": resolution_hours, "escalation_hours": escalation_hours,
            }
    cur.executemany(SQL_INSERT_SLA_POLICIES, rows)
    bump("sla_policies", len(rows))
    return policy_map


def seed_sla_instances(cur, complaints, policy_map, now):
    rows = []
    for c in complaints:
        policy = policy_map.get((c["department_id"], c["priority"]))
        if not policy:
            continue
        resolution_hours = policy["resolution_hours"]
        escalation_hours = policy["escalation_hours"]
        created_at = c["created_at"]
        due_at = created_at + timedelta(hours=resolution_hours)
        escalation_at = created_at + timedelta(hours=escalation_hours)

        if c["status"] in ("resolved", "verified", "closed"):
            resolved_at = c["resolved_at"]
            if resolved_at and resolved_at <= due_at:
                sla_status, breached = "met", False
                escalated_at = escalation_at if resolved_at > escalation_at else None
            else:
                sla_status, breached = "breached", True
                escalated_at = escalation_at
        elif c["status"] == "reopened":
            # SLA clock restarted at reopen time; approximate reopen time as
            # shortly after the original creation + resolution window
            reopen_at = created_at + timedelta(hours=resolution_hours * random.uniform(0.5, 1.3))
            if reopen_at > now:
                reopen_at = now - timedelta(hours=random.uniform(1, 5))
            due_at = reopen_at + timedelta(hours=resolution_hours)
            escalation_at = reopen_at + timedelta(hours=escalation_hours)
            if now > due_at:
                sla_status, breached, escalated_at = "breached", True, escalation_at
            elif now > escalation_at:
                sla_status, breached, escalated_at = "at_risk", False, escalation_at
            else:
                sla_status, breached, escalated_at = "on_track", False, None
        else:
            if now > due_at:
                sla_status, breached, escalated_at = "breached", True, escalation_at
            elif now > escalation_at:
                sla_status, breached, escalated_at = "at_risk", False, escalation_at
            else:
                sla_status, breached, escalated_at = "on_track", False, None

        rows.append((new_id(), c["id"], policy["id"], due_at, escalated_at, breached, sla_status))
    cur.executemany(SQL_INSERT_SLA_INSTANCES, rows)
    bump("sla_instances", len(rows))


def seed_assignments_and_history(cur, complaints, officers, dept_manager_map, now):
    officers_by_dept = {}
    for o in officers:
        officers_by_dept.setdefault(o["department_id"], []).append(o)

    assignment_rows = []
    history_rows = []

    for c in complaints:
        created_at = c["created_at"]
        citizen_id = c["citizen_id"]

        # every complaint gets a "submitted" history event
        history_rows.append((new_id(), c["id"], None, "submitted", citizen_id,
                              "Complaint submitted by citizen.", created_at))

        status = c["status"]
        if status == "submitted":
            continue

        candidates = officers_by_dept.get(c["department_id"], [])
        same_ward = [o for o in candidates if o["ward_id"] == c["ward_id"]]
        officer = random.choice(same_ward or candidates) if candidates else None
        manager = dept_manager_map.get(c["department_id"])
        manager_user_id = manager["user_id"] if manager else None
        officer_user_id = officer["user_id"] if officer else None

        # ai_analyzed step happens for everything past 'submitted'
        t = created_at + timedelta(hours=random.uniform(0.1, 1))
        history_rows.append((new_id(), c["id"], "submitted", "ai_analyzed", None,
                              "AI triage suggested category, department, and priority.", t))

        if status == "ai_analyzed":
            continue

        # assigned
        t_assigned = t + timedelta(hours=random.uniform(0.5, 4))
        if c["resolved_at"] and t_assigned > c["resolved_at"]:
            t_assigned = created_at + timedelta(hours=1)
        history_rows.append((new_id(), c["id"], "ai_analyzed", "assigned", manager_user_id,
                              "Assigned to a field officer.", t_assigned))

        assignment_status_for = {
            "assigned": "assigned",
            "in_progress": "in_progress",
            "resolved": "completed",
            "verified": "completed",
            "closed": "completed",
            "reopened": "reassigned",
        }
        accepted_at = t_assigned + timedelta(minutes=random.uniform(10, 90)) if officer else None
        completed_at = c["resolved_at"] if status in ("resolved", "verified", "closed") else None

        if officer:
            assignment_rows.append((
                new_id(), c["id"], officer["id"], manager_user_id,
                "Routed based on department and ward keyword match.",
                assignment_status_for.get(status, "assigned"),
                t_assigned, accepted_at, completed_at,
            ))

        if status == "assigned":
            continue

        # in_progress
        t_in_progress = t_assigned + timedelta(hours=random.uniform(1, 6))
        if c["resolved_at"] and t_in_progress > c["resolved_at"]:
            t_in_progress = t_assigned + timedelta(hours=0.5)
        history_rows.append((new_id(), c["id"], "assigned", "in_progress", officer_user_id,
                              "Field officer accepted and started work.", t_in_progress))

        if status == "in_progress":
            continue

        # resolved
        t_resolved = c["resolved_at"] or (t_in_progress + timedelta(hours=random.uniform(2, 24)))
        if t_resolved > now:
            t_resolved = now
        history_rows.append((new_id(), c["id"], "in_progress", "resolved", officer_user_id,
                              "Officer marked the issue resolved with evidence.", t_resolved))

        if status == "resolved":
            continue

        # verified
        t_verified = t_resolved + timedelta(hours=random.uniform(1, 20))
        if t_verified > now:
            t_verified = now
        history_rows.append((new_id(), c["id"], "resolved", "verified", manager_user_id,
                              "Resolution evidence verified.", t_verified))

        if status == "verified":
            continue

        if status == "closed":
            t_closed = t_verified + timedelta(hours=random.uniform(1, 12))
            if t_closed > now:
                t_closed = now
            history_rows.append((new_id(), c["id"], "verified", "closed", manager_user_id,
                                  "Complaint closed after citizen confirmation window.", t_closed))
            continue

        if status == "reopened":
            t_reopened = t_verified + timedelta(hours=random.uniform(1, 48))
            if t_reopened > now:
                t_reopened = now
            history_rows.append((new_id(), c["id"], "verified", "reopened", citizen_id,
                                  "Citizen reopened complaint; issue was not actually fixed.", t_reopened))
            if officer:
                assignment_rows.append((
                    new_id(), c["id"], officer["id"], manager_user_id,
                    "Reassigned after citizen reopened the complaint.",
                    "assigned", t_reopened, None, None,
                ))

    cur.executemany(SQL_INSERT_ASSIGNMENTS, assignment_rows)
    bump("complaint_assignments", len(assignment_rows))
    cur.executemany(SQL_INSERT_STATUS_HISTORY, history_rows)
    bump("complaint_status_history", len(history_rows))


def seed_resolution_and_feedback(cur, complaints, officers, dept_manager_map, now):
    officers_by_dept = {}
    for o in officers:
        officers_by_dept.setdefault(o["department_id"], []).append(o)

    evidence_rows = []
    verification_rows = []
    feedback_rows = []

    for c in complaints:
        if c["status"] not in ("resolved", "verified", "closed", "reopened"):
            continue

        candidates = officers_by_dept.get(c["department_id"], [])
        same_ward = [o for o in candidates if o["ward_id"] == c["ward_id"]]
        officer = random.choice(same_ward or candidates) if candidates else None
        if not officer:
            continue

        base_time = c["resolved_at"] or (c["created_at"] + timedelta(hours=RESOLUTION_HOURS[c["priority"]]))
        if base_time > now:
            base_time = now
        after_time = base_time
        before_time = c["created_at"] + timedelta(minutes=random.uniform(5, 60))
        if before_time >= after_time:
            before_time = after_time - timedelta(minutes=15)

        evidence_rows.append((
            new_id(), c["id"], officer["id"], "before_photo",
            f"https://storage.civicpulse.local/mock/complaints/{c['id']}/before.jpg",
            "Site condition on arrival, matches citizen's report.", before_time,
        ))
        evidence_rows.append((
            new_id(), c["id"], officer["id"], "after_photo",
            f"https://storage.civicpulse.local/mock/complaints/{c['id']}/after.jpg",
            "Completed repair, issue addressed.", after_time,
        ))
        evidence_rows.append((
            new_id(), c["id"], officer["id"], "note", None,
            "Standard repair completed using departmental materials on hand; no further action expected.",
            after_time,
        ))

        manager = dept_manager_map.get(c["department_id"])
        manager_user_id = manager["user_id"] if manager else None
        reopened = c["status"] == "reopened"
        verified_flag = False if reopened else random.random() < 0.9
        match_score = round(random.uniform(0.4, 0.65) if not verified_flag else random.uniform(0.75, 0.98), 3)
        verification_rows.append((
            new_id(), c["id"], "mock", match_score, verified_flag, manager_user_id,
            "Automated before/after comparison." if verified_flag else "Comparison did not confirm resolution; citizen disputed the fix.",
            after_time + timedelta(hours=random.uniform(1, 10)),
        ))

        if c["status"] in ("resolved", "verified", "closed") and random.random() < 0.7:
            if c["priority"] in ("critical", "high"):
                rating = random.choices([2, 3, 4, 5], weights=[0.15, 0.25, 0.3, 0.3])[0]
            else:
                rating = random.choices([3, 4, 5], weights=[0.2, 0.4, 0.4])[0]
            comments = {
                5: "Fixed quickly and the crew was professional. Thank you!",
                4: "Resolved well, took a little longer than expected but good result.",
                3: "Issue was addressed but could have been communicated better.",
                2: "Took a while to get resolved, but it's fixed now.",
            }
            feedback_rows.append((
                new_id(), c["id"], c["citizen_id"], rating, comments.get(rating, "Thanks for resolving this."),
                after_time + timedelta(days=random.uniform(0.2, 3)),
            ))

    cur.executemany(SQL_INSERT_RESOLUTION_EVIDENCE, evidence_rows)
    bump("resolution_evidence", len(evidence_rows))
    cur.executemany(SQL_INSERT_RESOLUTION_VERIFICATIONS, verification_rows)
    bump("resolution_verifications", len(verification_rows))
    cur.executemany(SQL_INSERT_CITIZEN_FEEDBACK, feedback_rows)
    bump("citizen_feedback", len(feedback_rows))


def seed_embeddings(cur, complaints):
    updated = 0
    for c in complaints:
        vec_literal = mock_embedding(c["description"])
        if vec_literal is None:
            print("  scikit-learn not available -- skipping --with-mock-embeddings request.")
            return
        cur.execute(SQL_UPDATE_COMPLAINT_EMBEDDING, (vec_literal, c["id"]))
        updated += 1
    print(f"  set mock embeddings on {updated} complaints")


# ============================================================
# Main
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Seed the CivicPulse AI database with dev/demo data.")
    parser.add_argument("--volume", choices=["small", "full"], default="small",
                         help="small = quick dev dataset (default), full = larger demo dataset")
    parser.add_argument("--reset", action="store_true",
                         help="truncate seed-owned tables before reseeding")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--with-mock-embeddings", action="store_true",
                         help="best-effort: compute HashingVectorizer embeddings for complaints (needs scikit-learn)")
    args = parser.parse_args()

    random.seed(args.seed)
    now = datetime.now(timezone.utc)
    vol = get_counts(args.volume)

    dsn = get_dsn()
    print(f"Connecting to {dsn.split('@')[-1]} ...")

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            if args.reset:
                reset_db(cur)

            roles = fetch_roles(cur)
            missing_roles = {"citizen", "field_officer", "department_manager", "government_admin", "super_admin"} - set(roles)
            if missing_roles:
                raise RuntimeError(
                    f"roles table is missing expected role(s): {missing_roles}. "
                    "Has backend/db/init/001_schema.sql been applied?"
                )

            print(f"Seeding volume={args.volume}: {vol}")

            dept_meta = seed_departments(cur, vol["departments"])
            wards = seed_wards(cur, vol["wards"])
            categories = seed_categories(cur, dept_meta)
            categories_by_id = {c["id"]: c for c in categories}

            officers, dept_manager_map, gov_admin_ids, super_admin_id = seed_staff(
                cur, roles, dept_meta, wards, vol["officers"]
            )
            citizens = seed_citizens(cur, roles, vol["citizens"])

            complaints, duplicate_pairs = seed_complaints(
                cur, categories, wards, citizens, vol["complaints"], vol["duplicate_pairs"], now
            )
            complaints_by_id = {c["id"]: c for c in complaints}

            seed_attachments(cur, complaints)
            seed_ai_analyses(cur, complaints, categories_by_id)
            seed_duplicate_matches(cur, duplicate_pairs, complaints_by_id)

            policy_map = seed_sla_policies(cur, dept_meta)
            seed_sla_instances(cur, complaints, policy_map, now)

            seed_assignments_and_history(cur, complaints, officers, dept_manager_map, now)
            seed_resolution_and_feedback(cur, complaints, officers, dept_manager_map, now)

            if args.with_mock_embeddings:
                print("Computing best-effort mock embeddings for complaints...")
                seed_embeddings(cur, complaints)

        conn.commit()

    print("\nDone. Rows inserted per table:")
    for table, n in sorted(counts.items()):
        print(f"  {table:28s} {n}")

    print(f"\nDemo logins (all seeded users share no real password -- auth is handled by the")
    print(f"backend's auth flow; these are just realistic accounts to log in as):")
    print(f"  super_admin:       superadmin@example.com")
    print(f"  government_admin:  (see admin*@example.com rows)")
    print(f"  department_manager:(see manager.<DEPTCODE>*@example.com rows)")
    print(f"  field_officer:     (see officer.*@example.com rows)")
    print(f"  citizen:           (see citizen.*@example.com rows)")


if __name__ == "__main__":
    main()

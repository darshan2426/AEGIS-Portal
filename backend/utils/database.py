"""
AEGIS Local Database — SQLite
Persists all user actions (claims, bookings, payments, OTPs) to a local file.
Zero setup needed — SQLite is built into Python.
Database file: backend/aegis_local.db  (created automatically on first run)

In production: swap this module for PostgreSQL (Neon) + MongoDB (Atlas)
by changing the connection strings in .env — all function signatures stay the same.
"""

import sqlite3
import json
import os
from datetime import datetime, timezone
from pathlib import Path

# Database file lives next to main.py
DB_PATH = Path(__file__).parent.parent / "aegis_local.db"


def get_conn() -> sqlite3.Connection:
    """Return a connection with Row factory so results come back as dicts."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # safe concurrent reads
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create all tables if they don't exist yet. Called once on startup."""
    with get_conn() as conn:
        conn.executescript("""
            -- OTP sessions (replaces in-memory dict)
            CREATE TABLE IF NOT EXISTS otp_sessions (
                session_id   TEXT PRIMARY KEY,
                chassis      TEXT NOT NULL,
                otp          TEXT NOT NULL,
                expires_at   REAL NOT NULL,
                created_at   TEXT DEFAULT (datetime('now'))
            );

            -- Insurance claims raised by the user
            CREATE TABLE IF NOT EXISTS claims (
                id              TEXT PRIMARY KEY,
                chassis         TEXT NOT NULL,
                claim_number    TEXT NOT NULL,
                incident_type   TEXT NOT NULL,
                incident_date   TEXT,
                location        TEXT,
                description     TEXT,
                status          TEXT DEFAULT 'submitted',
                claimed_amount  REAL DEFAULT 0,
                created_at      TEXT DEFAULT (datetime('now'))
            );

            -- Dealer service bookings
            CREATE TABLE IF NOT EXISTS bookings (
                id                   TEXT PRIMARY KEY,
                chassis              TEXT NOT NULL,
                dealer_id            TEXT NOT NULL,
                dealer_name          TEXT,
                service_type         TEXT NOT NULL,
                preferred_date       TEXT,
                preferred_time       TEXT,
                notes                TEXT,
                status               TEXT DEFAULT 'confirmed',
                booking_reference    TEXT NOT NULL,
                created_at           TEXT DEFAULT (datetime('now'))
            );

            -- Payment transactions
            CREATE TABLE IF NOT EXISTS payments (
                id               TEXT PRIMARY KEY,
                chassis          TEXT NOT NULL,
                due_id           TEXT,
                description      TEXT,
                amount_rs        REAL NOT NULL,
                payment_method   TEXT,
                status           TEXT DEFAULT 'pending',
                transaction_id   TEXT,
                created_at       TEXT DEFAULT (datetime('now'))
            );

            -- Dealer ratings/reviews
            CREATE TABLE IF NOT EXISTS reviews (
                id          TEXT PRIMARY KEY,
                chassis     TEXT NOT NULL,
                dealer_id   TEXT NOT NULL,
                rating      INTEGER NOT NULL,
                review_text TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            );

            -- Uploaded documents metadata
            CREATE TABLE IF NOT EXISTS documents (
                id           TEXT PRIMARY KEY,
                chassis      TEXT NOT NULL,
                name         TEXT NOT NULL,
                category     TEXT,
                file_path    TEXT,
                expiry_date  TEXT,
                created_at   TEXT DEFAULT (datetime('now'))
            );

            -- Smart charge schedules
            CREATE TABLE IF NOT EXISTS charge_schedules (
                id              TEXT PRIMARY KEY,
                chassis         TEXT NOT NULL,
                departure_time  TEXT,
                scheduled_start TEXT,
                scheduled_end   TEXT,
                target_soc      INTEGER DEFAULT 80,
                active          INTEGER DEFAULT 1,
                created_at      TEXT DEFAULT (datetime('now'))
            );

            -- Geofences
            CREATE TABLE IF NOT EXISTS geofences (
                id          TEXT PRIMARY KEY,
                chassis     TEXT NOT NULL,
                name        TEXT NOT NULL,
                center_lat  REAL,
                center_lon  REAL,
                radius_km   REAL DEFAULT 2,
                active      INTEGER DEFAULT 1,
                created_at  TEXT DEFAULT (datetime('now'))
            );

            -- Notification preferences
            CREATE TABLE IF NOT EXISTS notification_prefs (
                chassis         TEXT PRIMARY KEY,
                insurance_alerts INTEGER DEFAULT 1,
                maintenance_alerts INTEGER DEFAULT 1,
                battery_alerts  INTEGER DEFAULT 1,
                security_alerts INTEGER DEFAULT 1,
                charging_alerts INTEGER DEFAULT 1,
                software_alerts INTEGER DEFAULT 1,
                quiet_start     TEXT DEFAULT '22:00',
                quiet_end       TEXT DEFAULT '07:00',
                updated_at      TEXT DEFAULT (datetime('now'))
            );
        """)
    print(f"✅ AEGIS DB initialised at: {DB_PATH}")


# ── OTP sessions ──────────────────────────────────────────────────────────────
def db_store_otp(session_id: str, otp: str, chassis: str, expires_at: float) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO otp_sessions (session_id, chassis, otp, expires_at) VALUES (?,?,?,?)",
            (session_id, chassis, otp, expires_at)
        )

def db_verify_otp(session_id: str, otp: str) -> tuple[bool, str]:
    """Returns (is_valid, chassis | error_message)"""
    import time
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM otp_sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        if not row:
            return False, "Invalid or expired session"
        if row["expires_at"] < time.time():
            conn.execute("DELETE FROM otp_sessions WHERE session_id = ?", (session_id,))
            return False, "OTP expired. Please request a new one."
        if row["otp"] != otp:
            return False, "Incorrect OTP. Please try again."
        conn.execute("DELETE FROM otp_sessions WHERE session_id = ?", (session_id,))
        return True, row["chassis"]

def db_purge_expired_otps() -> None:
    import time
    with get_conn() as conn:
        conn.execute("DELETE FROM otp_sessions WHERE expires_at < ?", (time.time(),))


# ── Claims ────────────────────────────────────────────────────────────────────
def db_save_claim(claim: dict) -> None:
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO claims
              (id, chassis, claim_number, incident_type, incident_date,
               location, description, status, claimed_amount)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            claim["id"], claim["chassis"], claim["claim_number"],
            claim["incident_type"], claim.get("incident_date"),
            claim.get("location"), claim.get("description"),
            claim.get("status", "submitted"), claim.get("claimed_amount", 0)
        ))

def db_get_claims(chassis: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM claims WHERE chassis = ? ORDER BY created_at DESC", (chassis,)
        ).fetchall()
        return [dict(r) for r in rows]


# ── Bookings ──────────────────────────────────────────────────────────────────
def db_save_booking(booking: dict) -> None:
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO bookings
              (id, chassis, dealer_id, dealer_name, service_type,
               preferred_date, preferred_time, notes, booking_reference)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            booking["id"], booking["chassis"], booking["dealer_id"],
            booking.get("dealer_name"), booking["service_type"],
            booking.get("preferred_date"), booking.get("preferred_time"),
            booking.get("notes"), booking["booking_reference"]
        ))

def db_get_bookings(chassis: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM bookings WHERE chassis = ? ORDER BY created_at DESC", (chassis,)
        ).fetchall()
        return [dict(r) for r in rows]


# ── Payments ──────────────────────────────────────────────────────────────────
def db_save_payment(payment: dict) -> None:
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO payments
              (id, chassis, due_id, description, amount_rs,
               payment_method, status, transaction_id)
            VALUES (?,?,?,?,?,?,?,?)
        """, (
            payment["id"], payment["chassis"], payment.get("due_id"),
            payment.get("description"), payment["amount_rs"],
            payment.get("payment_method"), payment.get("status", "pending"),
            payment.get("transaction_id")
        ))

def db_get_payments(chassis: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM payments WHERE chassis = ? ORDER BY created_at DESC", (chassis,)
        ).fetchall()
        return [dict(r) for r in rows]


# ── Reviews ───────────────────────────────────────────────────────────────────
def db_save_review(review: dict) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO reviews (id, chassis, dealer_id, rating, review_text) VALUES (?,?,?,?,?)",
            (review["id"], review["chassis"], review["dealer_id"],
             review["rating"], review.get("review_text", ""))
        )

def db_get_reviews(dealer_id: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM reviews WHERE dealer_id = ? ORDER BY created_at DESC", (dealer_id,)
        ).fetchall()
        return [dict(r) for r in rows]


# ── Geofences ─────────────────────────────────────────────────────────────────
def db_save_geofence(fence: dict) -> None:
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO geofences (id, chassis, name, center_lat, center_lon, radius_km)
            VALUES (?,?,?,?,?,?)
        """, (fence["id"], fence["chassis"], fence["name"],
              fence.get("center_lat"), fence.get("center_lon"),
              fence.get("radius_km", 2)))

def db_get_geofences(chassis: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM geofences WHERE chassis = ? AND active = 1", (chassis,)
        ).fetchall()
        return [dict(r) for r in rows]

def db_toggle_geofence(fence_id: str, active: bool) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE geofences SET active = ? WHERE id = ?", (1 if active else 0, fence_id)
        )


# ── Charge schedules ──────────────────────────────────────────────────────────
def db_save_charge_schedule(schedule: dict) -> None:
    with get_conn() as conn:
        # Only one active schedule per vehicle at a time
        conn.execute("UPDATE charge_schedules SET active = 0 WHERE chassis = ?",
                     (schedule["chassis"],))
        conn.execute("""
            INSERT INTO charge_schedules
              (id, chassis, departure_time, scheduled_start, scheduled_end, target_soc)
            VALUES (?,?,?,?,?,?)
        """, (schedule["id"], schedule["chassis"], schedule.get("departure_time"),
              schedule.get("scheduled_start"), schedule.get("scheduled_end"),
              schedule.get("target_soc", 80)))

def db_get_active_schedule(chassis: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM charge_schedules WHERE chassis = ? AND active = 1", (chassis,)
        ).fetchone()
        return dict(row) if row else None


# ── Notification preferences ──────────────────────────────────────────────────
def db_save_notification_prefs(chassis: str, prefs: dict) -> None:
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO notification_prefs (chassis, insurance_alerts, maintenance_alerts,
              battery_alerts, security_alerts, charging_alerts, software_alerts,
              quiet_start, quiet_end, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,datetime('now'))
            ON CONFLICT(chassis) DO UPDATE SET
              insurance_alerts   = excluded.insurance_alerts,
              maintenance_alerts = excluded.maintenance_alerts,
              battery_alerts     = excluded.battery_alerts,
              security_alerts    = excluded.security_alerts,
              charging_alerts    = excluded.charging_alerts,
              software_alerts    = excluded.software_alerts,
              quiet_start        = excluded.quiet_start,
              quiet_end          = excluded.quiet_end,
              updated_at         = excluded.updated_at
        """, (chassis,
              prefs.get("insurance_alerts", 1), prefs.get("maintenance_alerts", 1),
              prefs.get("battery_alerts", 1),   prefs.get("security_alerts", 1),
              prefs.get("charging_alerts", 1),  prefs.get("software_alerts", 1),
              prefs.get("quiet_start", "22:00"), prefs.get("quiet_end", "07:00")))

def db_get_notification_prefs(chassis: str) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM notification_prefs WHERE chassis = ?", (chassis,)
        ).fetchone()
        return dict(row) if row else {}
#!/usr/bin/env python3
"""
Coop AI Termux Execution Console (`coop_termux_console.py`)
Self-contained interactive CLI for Termux / Python 3:
1. Displays Track 1 platform links & ready-to-copy profile/screening blocks
2. Displays Track 2 client outreach scripts ($0-Setup, $450 Setup, $600 Audit)
3. Logs submissions, sent pitches, and verified payouts (Cash App, PayPal, eCheck)
   into a local SQLite database (`coop_live_tracker.sqlite3`) without touching
   any existing files or databases.
"""

import os
import sqlite3
from datetime import datetime

DB_FILE = "coop_live_tracker.sqlite3"

TRACK1_PLATFORMS = [
    ("OpenTrain AI", "https://www.opentrain.ai/jobs/", "$20-$65/hr", "US Business Analyst / AI Agent Eval & RLHF"),
    ("Outlier (Scale AI)", "https://app.outlier.ai/", "$15-$35/hr", "AI Writing Evaluation, RLHF & Fact-Checking"),
    ("DataAnnotation", "https://www.dataannotation.tech/", "$20-$40/hr", "Conversational AI Eval & Structured Rubrics"),
    ("micro1", "https://www.micro1.ai/", "$30-$90/hr", "Vetted Domain & Generalist AI Data Contracts"),
    ("AfterQuery", "https://aitraining.jobs/", "$30-$100/hr", "Expert Reasoning Rubrics & Workflow Review"),
    ("Braintrust", "https://www.usebraintrust.com/", "$30-$100/hr", "Vetted AI Training & Enterprise Contracts"),
]

COPY_BLOCKS = {
    "1": (
        "FIELD 1: Applicant Headline & Profile Summary",
        "Headline: U.S. AI Evaluation, RLHF Rubric Specialist & Business Operations Analyst (Central Time)\n\n"
        "Profile Summary: Detail-oriented, self-directed U.S.-based AI evaluator and operations specialist "
        "located in Dallas, Texas (Central Time). Experienced in structured rubric grading, factuality and "
        "source verification, multi-step business workflow testing, and clear written reasoning. Thorough and "
        "consistent in evaluating AI agent outputs, ranking model responses, identifying edge-case failures, "
        "and producing high-accuracy documentation under strict project guidelines."
    ),
    "2": (
        "FIELD 2: Standard Screening Answers",
        "Location & Time Zone: Dallas, Texas - Central Time (CST/CDT); flexible daily scheduling around active task batches.\n"
        "Work Style & Strengths: Detail-oriented, self-directed, and thorough with technical research, structured rubrics, fact-checking, and data organization.\n"
        "Evaluation Approach: Verify every factual claim independently against primary sources, check strict adherence to prompt constraints, distinguish unsupported assumptions from verified facts, and write concise, objective justifications tied directly to the grading rubric."
    ),
    "3": (
        "FIELD 3: Starter Rubric Critique Template",
        "Response A is stronger overall because it directly answers all parts of the user prompt, maintains accurate numerical figures without unsupported claims, and structures the steps clearly. Response B introduces an unverified assumption in paragraph two and omits the requested constraint, reducing overall helpfulness and factual reliability."
    ),
    "4": (
        "PITCH 1: SMS / DM - $450 AI Intake & Operations Setup",
        "Hey [Name], this is Steven in Dallas. I build practical AI intake and workflow setups that capture leads, organize quotes, and track daily job/slot status without messy spreadsheets. I charge a flat $450 setup fee to plug a live system into your workflow—open to a quick 10-minute look today or tomorrow?"
    ),
    "5": (
        "PITCH 2: Email - $600 AI Output QA & Hallucination Audit Sprint",
        "Subject: Quick AI output QA & accuracy audit for [Company Name]\n\n"
        "Hi [Name],\n\n"
        "Teams using AI assistants or automated workflows often lose hours fixing inconsistent outputs, missed edge cases, and inaccurate responses.\n\n"
        "I run fixed-scope AI QA & rubric evaluation sprints ($600 flat) where I stress-test your prompts and workflows against real scenarios, flag failure modes, and deliver concrete prompt and guardrail fixes.\n\n"
        "Are you open to a brief 10-minute walkthrough this week to see if it fits [Company Name]?\n\n"
        "Best,\nSteven Cooper\nDallas, TX | Central Time"
    ),
}


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            track TEXT NOT NULL,
            target TEXT NOT NULL,
            action_type TEXT NOT NULL,
            status TEXT NOT NULL,
            notes TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS verified_payouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            settled_date TEXT NOT NULL,
            source_name TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_rail TEXT NOT NULL,
            transaction_ref TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def show_platforms():
    print("\n=== TRACK 1: REMOTE AI EVALUATION & RLHF PLATFORMS ===")
    for idx, (name, url, rate, focus) in enumerate(TRACK1_PLATFORMS, 1):
        print(f"{idx}. {name} ({rate}) -> {url}")
        print(f"   Focus: {focus}")


def show_scripts():
    print("\n=== COPY-PASTE APPLICATION & CLIENT PITCH BLOCKS ===")
    for key, (title, _) in COPY_BLOCKS.items():
        print(f"[{key}] {title}")
    choice = input("\nEnter number (1-5) to display full text (or Enter to go back): ").strip()
    if choice in COPY_BLOCKS:
        title, body = COPY_BLOCKS[choice]
        print(f"\n--- {title} ---")
        print(body)
        print("-" * 50)


def log_submission():
    print("\n=== LOG APPLICATION SUBMISSION OR CLIENT PITCH ===")
    track = input("Track (1 = Track 1 Platform, 2 = Track 2 Client): ").strip() or "1"
    target = input("Platform or Business/Contact Name: ").strip()
    action_type = input("Action (e.g., Applied, Screening Done, Sent SMS, Sent Email): ").strip()
    status = input("Status (Submitted / Sent / In Review / Call Booked): ").strip() or "Submitted"
    notes = input("Notes (optional): ").strip()

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO activity_log (timestamp, track, target, action_type, status, notes) VALUES (?, ?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), f"Track {track}", target, action_type, status, notes),
    )
    conn.commit()
    conn.close()
    print(f"Saved: Track {track} | {target} | {action_type} ({status})")


def log_payout():
    print("\n=== LOG VERIFIED PAYOUT (CASH APP / PAYPAL / ECHECK / DIRECT) ===")
    settled_date = input(f"Date [{datetime.now().strftime('%Y-%m-%d')}]: ").strip() or datetime.now().strftime("%Y-%m-%d")
    source_name = input("Platform or Client Name: ").strip()
    amount_raw = input("Amount ($): ").strip().replace("$", "")
    try:
        amount = float(amount_raw)
    except ValueError:
        print("Invalid amount. Cancelled.")
        return
    payment_rail = input("Payment Method (Cash App / PayPal / eCheck / Direct Deposit): ").strip() or "Cash App"
    tx_ref = input("Transaction Reference ID (required for verified status): ").strip()
    status = "Verified & Settled" if tx_ref else "Pending Reference"

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO verified_payouts (settled_date, source_name, amount, payment_rail, transaction_ref, status) VALUES (?, ?, ?, ?, ?, ?)",
        (settled_date, source_name, amount, payment_rail, tx_ref or "NONE", status),
    )
    conn.commit()
    conn.close()
    print(f"Recorded: ${amount:,.2f} from {source_name} via {payment_rail} [{status}]")


def view_summary():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    print("\n=== RECENT SUBMISSIONS & OUTREACH ===")
    cur.execute("SELECT id, timestamp, track, target, action_type, status FROM activity_log ORDER BY id DESC LIMIT 10")
    rows = cur.fetchall()
    if not rows:
        print("No submissions logged yet.")
    else:
        for r in rows:
            print(f"#{r[0]} [{r[1]}] {r[2]} | {r[3]} -> {r[4]} ({r[5]})")

    print("\n=== VERIFIED PAYOUTS ===")
    cur.execute("SELECT id, settled_date, source_name, amount, payment_rail, transaction_ref, status FROM verified_payouts ORDER BY id DESC")
    payouts = cur.fetchall()
    total = 0.0
    if not payouts:
        print("No payouts logged yet.")
    else:
        for p in payouts:
            print(f"#{p[0]} [{p[1]}] {p[2]}: ${p[3]:,.2f} ({p[4]}) | Ref: {p[5]} | {p[6]}")
            if p[6] == "Verified & Settled":
                total += p[3]
    print(f"Total Verified & Settled Revenue: ${total:,.2f}")
    conn.close()


def main():
    init_db()
    while True:
        print("\n==========================================")
        print(" COOP AI TERMUX EXECUTION CONSOLE")
        print("==========================================")
        print("1. View Track 1 AI Evaluation Platforms & Links")
        print("2. View Copy-Paste Application & Pitch Scripts")
        print("3. Log a Submission or Client Pitch")
        print("4. Log a Settled Payout (Cash App / PayPal / eCheck)")
        print("5. View Activity & Verified Revenue Summary")
        print("0. Exit")
        cmd = input("Select option: ").strip()
        if cmd == "1":
            show_platforms()
        elif cmd == "2":
            show_scripts()
        elif cmd == "3":
            log_submission()
        elif cmd == "4":
            log_payout()
        elif cmd == "5":
            view_summary()
        elif cmd == "0":
            print("Done.")
            break
        else:
            print("Choose 0-5.")


if __name__ == "__main__":
    main()

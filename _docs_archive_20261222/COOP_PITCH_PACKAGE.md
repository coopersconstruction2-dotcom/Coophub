# Coop — Product & Architecture Overview

## One-Line Pitch
Coop is a local-first Python and SQLite task automation and agent runtime built to discover, score, queue, and execute structured workflows—designed with edge/Android (Termux) execution and self-diagnostic/repair mechanics.

## Core Capabilities
- **Discovery & Scoring:** Scans, filters, and ranks incoming opportunities/tasks against configurable criteria before execution.
- **Persistent State & Queuing:** Uses local relational storage (SQLite) to track task lifecycles, worker state, and background execution queues.
- **Modular Execution & Repair Harnesses:** Separates orchestration, workers, dispatchers, and diagnostic/audit checks so components can be inspected, tested, and maintained independently.
- **Edge / Mobile-Friendly Runtime:** Built around lightweight Python 3, SQLite, and shell/bridge scripts suited to local or mobile-first (Termux) environments.

## Buyer & Partner Angles
- **Workflow & Task Platforms:** Automated opportunity intake, qualification, and queue routing to reduce manual triage.
- **AI Agent & Automation Builders:** A local state, queueing, and recovery pattern for background workers and repeatable task pipelines.
- **Technical Founders / Solo Operators:** A working Python and SQLite foundation with task runners, discovery pipelines, and diagnostic scripts already wired up.

## Current Status & Handover Notes
- **Stage:** Iterative prototype / active build with runner scripts, SQLite schemas, and diagnostic/repair tooling.
- **Included in Handover:** Core Python modules, database schema/state files, sanitized configuration templates (secrets removed), and runner/diagnostic scripts.
- **Transparency Notes:** Because the project has gone through rapid iteration and multiple repair/backup cycles, a clean handover includes identifying the canonical entrypoints, verifying environment setup, and confirming target-platform terms/compliance.

## Outreach Template
Subject: Coop — local Python/SQLite task & agent automation runtime

Hi [Name],

I've been building Coop, a local-first Python and SQLite automation system focused on task/opportunity discovery, qualification, queueing, and background execution—including lightweight Termux/edge environment support and diagnostic/repair utilities.

Given [Company Name]'s work in [automation / agents / task workflows / developer tooling], I wanted to see if a modular local execution runtime or workflow components would be relevant to your team—whether for acquisition, licensing, or technical collaboration.

Happy to share a short architecture summary and walk through how it's built if there's interest.

Best,
[Your Name]

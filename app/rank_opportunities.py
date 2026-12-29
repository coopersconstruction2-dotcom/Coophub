#!/usr/bin/env python3
"""Evidence-led opportunity ranking. Heuristic only; never sends outreach."""
import argparse, csv, json

def score(row):
    status = row['status'].strip()
    evidence = row['fit_evidence'].lower()
    if status == 'research_source':
        return {'score': 0, 'tier': 'NOT_A_PROSPECT', 'reasons': ['Research source only; find individual businesses.']}
    if row['already_contacted'].strip().lower() == 'true':
        return {'score': 0, 'tier': 'HOLD_NO_RESEND', 'reasons': ['Already contacted; do not resend automatically.']}
    value, reasons = 0, []
    if any(x in evidence for x in ('content creation', 'content partnerships', 'creator partnerships')):
        value += 5; reasons.append('Official site explicitly invites content/creator partnerships (+5).')
    elif 'social links' in evidence or 'promotional copy' in evidence:
        value += 2; reasons.append('Public business presence suggests possible copy need, not confirmed (+2).')
    if 'dallas' in evidence:
        value += 2; reasons.append('Local Dallas-area prospect (+2).')
    if row['contact_route'].strip():
        value += 2; reasons.append('Public contact route identified (+2).')
    if row['paid_buyer_confirmed'].strip().lower() != 'true':
        reasons.append('Payment intent is unverified; score is fit, not probability of payment.')
    tier = 'A_RESEARCH_FIRST' if value >= 8 else 'B_RESEARCH' if value >= 4 else 'C_LOW_EVIDENCE'
    return {'score': value, 'tier': tier, 'reasons': reasons}

def rank(input_path, output_path):
    with open(input_path, newline='', encoding='utf-8') as f: rows = list(csv.DictReader(f))
    ranked = [{**r, **score(r)} for r in rows]
    ranked.sort(key=lambda r: (r['score'], r['name'].lower()), reverse=True)
    fields = list(ranked[0].keys()) if ranked else []
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for r in ranked:
            reasons = r.get('reasons') or []
            if isinstance(reasons, str):
                reasons = [reasons]
            row_out = {**r, 'reasons': ' '.join(str(x) for x in reasons)}
            w.writerow(row_out)
    return ranked

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('--input', default='opportunity_queue.csv'); p.add_argument('--output', default='ranked_opportunities.csv'); p.add_argument('--json', action='store_true'); a=p.parse_args()
    result=rank(a.input,a.output)
    if a.json: print(json.dumps(result, indent=2))
    else:
        for r in result: print(f"{r['tier']} | {r['score']} | {r['name']} | {r['status']}")

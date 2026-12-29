#!/usr/bin/env python3
"""Coop first-run launcher: check encryption dependency, initialize, then show a simple menu."""
from pathlib import Path
import os, subprocess, sys
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

MENU_COMMANDS = {
    '1': ['coop.py', 'opportunities'],
    '2': ['coop.py', 'drafts'],
    '4': ['coop.py', 'lessons'],
    '5': ['coop_control.py', 'status'],
    '6': ['coop_control.py', 'verify'],
    '7': ['coop_control.py', 'snapshot'],
    '9': ['coop_tasks.py', 'list'],
    '10': ['coop_self_diagnostic.py'],
    '12': ['coop_brain_console.py'],
    '13': ['coop_duplicate_review_console.py', '--review'],
    '15': ['coop_staffing.py', 'menu'],
}

def run(args):
    return subprocess.run([sys.executable, *args], cwd=ROOT).returncode

def ensure_crypto():
    try:
        import cryptography.fernet  # noqa: F401
        return True
    except ImportError:
        print("Coop needs its encryption library. Trying to install the package listed in requirements.txt...")
        try:
            rc = run(['-m', 'pip', 'install', '-r', str(ROOT / 'requirements.txt')])
        except Exception as exc:
            print(f"Automatic installation could not run: {exc}")
            return False
        try:
            import cryptography.fernet  # noqa: F401
            return True
        except ImportError:
            print("Encryption library is still unavailable. No private data was saved.")
            return False


def growth_menu():
    """Open the local continuity, knowledge, and idea tools."""
    print('\nCOOP GROWTH — local tools')
    print(' 1) Resume project')
    print(' 2) Status / integrity check')
    print(' 3) Knowledge statistics')
    print(' 4) Run growth tests')
    print(' 5) Create recovery snapshot')
    print(' 6) Search knowledge')
    print(' 7) Record knowledge')
    print(' 8) Generate and evaluate ideas')
    print(' 9) Record an outcome / lesson')
    print('10) Record a project event')
    print(' q) Return to main menu')
    while True:
        try:
            choice = input('Growth choice: ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            print('\nReturning to main menu.')
            return
        if choice in ('q', '0', ''):
            return
        if choice == '1':
            run(['coop_growth.py', 'resume'])
        elif choice == '2':
            run(['coop_growth.py', 'check'])
        elif choice == '3':
            run(['coop_growth.py', 'stats'])
        elif choice == '4':
            run(['coop_growth.py', 'test'])
        elif choice == '5':
            run(['coop_growth.py', 'snapshot'])
        elif choice == '6':
            query = input('Search phrase: ').strip()
            if query:
                run(['coop_growth.py', 'search', query])
        elif choice == '7':
            topic = input('Topic: ').strip()
            claim = input('Claim to record: ').strip()
            source = input('Source or URL (blank if unknown): ').strip()
            status = input('Status unverified/supported/verified/disputed/obsolete [unverified]: ').strip().lower() or 'unverified'
            confidence = input('Confidence 0-100 [20]: ').strip() or '20'
            limitations = input('Limitations / caveats (blank if none): ').strip()
            if topic and claim:
                run(['coop_growth.py', 'learn', '--topic', topic, '--claim', claim,
                     '--source', source, '--status', status, '--confidence', confidence,
                     '--limitations', limitations])
            else:
                print('Not saved: topic and claim are required.')
        elif choice == '8':
            problem = input('Problem to solve: ').strip()
            constraints = input('Constraints / budget / safety limits: ').strip()
            if problem:
                run(['coop_growth.py', 'forge', problem, '--constraints', constraints])
        elif choice == '9':
            action = input('Action/task: ').strip()
            result = input('Actual result: ').strip()
            lesson = input('Lesson learned: ').strip()
            evidence = input('Evidence reference (blank if none): ').strip()
            verified = input('Is the result backed by evidence? type yes/no [no]: ').strip().lower() == 'yes'
            if action and result:
                args = ['coop_growth.py', 'outcome', '--action', action,
                        '--result', result, '--lesson', lesson, '--evidence', evidence]
                if verified:
                    args.append('--verified')
                run(args)
            else:
                print('Not saved: action and result are required.')
        elif choice == '10':
            event = input('Event name: ').strip()
            detail = input('What happened? ').strip()
            status = input('Status [recorded]: ').strip() or 'recorded'
            if event and detail:
                run(['coop_growth.py', 'log', event, detail, '--status', status])
            else:
                print('Not saved: event and detail are required.')
        else:
            print('Choose 1–10 or q.')

if __name__ == '__main__':
    print('COOP — first-run setup')
    print('Checking required encryption support...')
    if not ensure_crypto():
        print('Setup stopped safely. Install dependencies with: python -m pip install -r requirements.txt')
        sys.exit(1)
    rc = run(['coop.py', 'setup'])
    if rc:
        sys.exit(rc)
    print('\nLoading saved Coop continuity...')
    run(['coop_growth.py', 'resume'])
    print('\nCoop is initialized. Choose a task:')
    print('  1) Show opportunities')
    print('  2) Show saved drafts')
    print('  3) Search private memory')
    print('  4) Review learned outcomes')
    print('  5) Inspect system health')
    print('  6) Run verification tests')
    print('  7) Create private recovery snapshot')
    print('  8) Assign a task to Coop')
    print('  9) List assigned tasks')
    print(' 10) Run full read-only self-diagnostic')
    print('11) Open Coop Growth tools')
    print('12) Open Coop Brain (local reasoning)')
    print('13) Owner Duplicate Review')
    print('14) Process queued local verification tasks safely')
    print('15) Staffing & Onboarding')
    print('  q) Quit')
    if not sys.stdin.isatty():
        print("Non-interactive session detected; skipping menu.")
    else:
        commands = MENU_COMMANDS
        while True:
            try:
                choice = input('\nChoose 1–15 or q: ').strip().lower()
            except (EOFError, KeyboardInterrupt, OSError):
                print('\nCoop closed.')
                break
            if choice == 'q':
                print('Coop closed.')
                break
            elif choice == '3':
                query = input('Search phrase: ').strip()
                if query:
                    run(['coop.py', 'memory-search', '--query', query])
            elif choice == '8':
                title = input('Task title: ').strip()
                details = input('What should Coop do? ').strip()
                priority = input('Priority low/normal/high/urgent [normal]: ').strip().lower() or 'normal'
                if title and details and priority in {'low', 'normal', 'high', 'urgent'}:
                    run(['coop_tasks.py', 'add', '--title', title, '--details', details, '--priority', priority])
                else:
                    print('Task not saved. Provide a title, details, and valid priority.')
            elif choice == '11':
                growth_menu()
            elif choice == '14':
                run(['coop_tasks.py', 'process'])
            elif choice in commands:
                run(commands[choice])
            else:
                print('Please choose 1–15 or q.')

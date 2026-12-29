#!/usr/bin/env python3
"""Coop hands: phone actions through Shizuku (rish) or ADB.
Prefers rish (~/bin/rish, PATH, or ~/coop/app/rish); falls back to adb shell.
Anything that looks like send/buy/pay/delete is refused unless --approve is given."""
import os, re, shlex, shutil, subprocess, sys, xml.etree.ElementTree as ET

RISKY = ('send', 'buy', 'pay', 'purchase', 'delete', 'remove', 'submit', 'confirm', 'order', 'transfer')

def find_rish():
    p = os.path.expanduser('~/bin/rish')
    if os.path.isfile(p) and os.access(p, os.X_OK):
        return p
    w = shutil.which('rish')
    if w:
        return w
    p = os.path.expanduser('~/coop/app/rish')
    if os.path.isfile(p) and os.access(p, os.X_OK):
        return p
    return None

def adb(*args, timeout=30):
    rish = find_rish()
    if rish:
        r = subprocess.run([rish, '-c', ' '.join(shlex.quote(a) for a in args)],
                           text=True, capture_output=True, timeout=timeout)
    else:
        r = subprocess.run(['adb', 'shell', *args], text=True, capture_output=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or 'shell failed')
    return r.stdout

def backend():
    rish = find_rish()
    return ('rish', rish) if rish else ('adb', shutil.which('adb') or 'adb')

def connected():
    rish = find_rish()
    if rish:
        try:
            r = subprocess.run([rish, '-c', 'id'], text=True, capture_output=True, timeout=15)
            return 'uid=2000(shell)' in ((r.stdout or '') + (r.stderr or ''))
        except Exception:
            return False
    try:
        out = subprocess.run(['adb', 'devices'], text=True, capture_output=True, timeout=15).stdout
        return any(line.strip().endswith('device') for line in out.splitlines()[1:])
    except Exception:
        return False

def check():
    kind, path = backend()
    ok = connected()
    print(f'backend: {kind} ({path})')
    if kind == 'rish':
        try:
            r = subprocess.run([path, '-c', 'id'], text=True, capture_output=True, timeout=15)
            out = ((r.stdout or '') + (r.stderr or '')).strip() or f'exit {r.returncode}'
        except Exception as e:
            out = str(e)
        line = out.splitlines()[0] if out else 'no output'
        print(f'connected: {"yes" if ok else "no"} ({line})')
        if not ok:
            print('Open Shizuku, tap Start, allow Termux if prompted, then retry.')
    else:
        print(f'connected: {"yes" if ok else "no"}')
        print('rish not found; export rish from Shizuku and run setup_rish.sh')

def find_package(name):
    pkgs = [l.replace('package:', '').strip() for l in adb('pm', 'list', 'packages').splitlines()]
    name = name.casefold().strip()
    exact = [p for p in pkgs if p.casefold() == name]
    if exact: return exact[0]
    hits = [p for p in pkgs if name.replace(' ', '') in p.casefold()]
    if not hits: raise LookupError(f'No installed app matches "{name}"')
    return sorted(hits, key=len)[0]

def open_app(name):
    pkg = name if '.' in name else find_package(name)
    adb('monkey', '-p', pkg, '-c', 'android.intent.category.LAUNCHER', '1')
    return f'Opened {pkg}'

def screen_buttons():
    adb('uiautomator', 'dump', '/sdcard/coop_ui.xml')
    xml = adb('cat', '/sdcard/coop_ui.xml')
    items = []
    for n in ET.fromstring(xml[xml.find('<'):]).iter('node'):
        label = (n.get('text') or n.get('content-desc') or '').strip()
        m = re.findall(r'\d+', n.get('bounds', ''))
        if label and len(m) == 4:
            x1, y1, x2, y2 = map(int, m)
            items.append((label, (x1 + x2) // 2, (y1 + y2) // 2))
    return items

def tap_button(label, approve=False):
    if any(re.search(rf'\b{re.escape(w)}\b', label.casefold()) for w in RISKY) and not approve:
        raise PermissionError(f'"{label}" looks risky; needs owner approval (--approve)')
    want = label.casefold()
    items = screen_buttons()
    match = [i for i in items if i[0].casefold() == want] or [i for i in items if want in i[0].casefold()]
    if not match: raise LookupError(f'No button "{label}" on screen. Seen: ' + ', '.join(i[0] for i in items[:25]))
    text, x, y = match[0]
    adb('input', 'tap', str(x), str(y))
    return f'Tapped "{text}" at {x},{y}'

def type_text(text):
    adb('input', 'text', text.replace(' ', '%s'))
    return f'Typed {len(text)} characters'

def run_steps(script, approve=False):
    """One step per line: open <app> | tap <label> | type <text> | wait <seconds> | back | home"""
    import time
    if not connected():
        kind, _ = backend()
        if kind == 'rish':
            raise RuntimeError('Shizuku shell not ready; open Shizuku, tap Start, allow Termux if prompted, then retry')
        raise RuntimeError('No ADB device connected; pair and connect first')
    log = []
    for raw in script.splitlines():
        line = raw.strip()
        if not line: continue
        verb, _, arg = line.partition(' ')
        verb = verb.casefold()
        if verb == 'open': log.append(open_app(arg))
        elif verb == 'tap': log.append(tap_button(arg, approve))
        elif verb == 'type': log.append(type_text(arg))
        elif verb == 'wait': time.sleep(float(arg or 1)); log.append(f'Waited {arg or 1}s')
        elif verb == 'back': adb('input', 'keyevent', '4'); log.append('Back')
        elif verb == 'home': adb('input', 'keyevent', '3'); log.append('Home')
        else: raise ValueError(f'Unknown step: {line}')
        time.sleep(1)
    return log

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('steps', nargs='?', help='steps separated by ";", e.g. "open calculator; tap 2"')
    p.add_argument('--buttons', action='store_true', help='list buttons on the current screen')
    p.add_argument('--approve', action='store_true')
    p.add_argument('--check', action='store_true', help='print which shell backend is active')
    a = p.parse_args()
    if a.check:
        check()
    elif a.buttons:
        for t, x, y in screen_buttons(): print(f'{t}  ({x},{y})')
    elif a.steps:
        for s in run_steps(a.steps.replace(';', '\n'), a.approve): print(s)
    else: p.print_help()

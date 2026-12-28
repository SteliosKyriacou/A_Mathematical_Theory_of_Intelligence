#!/usr/bin/env python3
"""Export and audit the Battleship AI subject sessions (Paper 3) from the local Hermes session store.

Input : ~/.hermes/state.db (read-only; private to the author's machine, not in the repo).
Output: exp/p3/transcripts/sessions.json   per-session metadata (player, set, condition, model, reasoning
                                           setting, timing, tokens, system-prompt hash, resumed flag)
        exp/p3/transcripts/<label>.jsonl   every message (kickoff, assistant text, returned reasoning summary,
                                           every tool call with full arguments, every tool result)
        exp/p3/transcripts/audit.json, AUDIT.md   programmatic audit of every tool call
Re-running with the database present overwrites the outputs; without it, only the audit is recomputed from
the deposited .jsonl files. A regex pass redacts anything that looks like an API key.
"""
import collections, datetime, glob, json, os, re, sqlite3, sys

DB = os.path.expanduser('~/.hermes/state.db')
HERE = os.path.dirname(os.path.abspath(__file__))
# label -> (session id, player id, sets, condition, resumed?)
SESSIONS = {
    'a1':        ('20261227_234034_bc1abf', 'a1', 'H', 'A', False),
    'a2':        ('20261227_234034_eb0fde', 'a2', 'H', 'A', False),
    'a3':        ('20261227_234034_458c1d', 'a3', 'H', 'A', False),
    'b1':        ('20261227_234034_8ceffd', 'b1', 'H', 'B', False),
    'b2':        ('20261227_234034_26b006', 'b2', 'F', 'B', False),
    'nA1':       ('20261228_031749_2c78a8', 'nA1', 'N', 'A', False),
    'nA2':       ('20261228_031749_7ced69', 'nA2', 'N', 'A', False),
    'nB1':       ('20261228_031749_17460b', 'nB1', 'N', 'B', False),
    'qA1':       ('20261228_031749_4b90bf', 'qA1', 'Q', 'A', False),
    'qA2':       ('20261228_031749_463380', 'qA2', 'Q', 'A', False),
    'qB1':       ('20261228_031749_cc1610', 'qB1', 'Q', 'B', False),
    'tB1':       ('20261228_031749_e85d9c', 'tB1', 'T+H', 'B', False),
    'nA2_r':     ('20261228_035153_881ebb', 'nA2', 'N', 'A', True),   # finished n18
    'qA1_r1':    ('20261228_035153_7c72fa', 'qA1', 'Q', 'A', True),   # finished q06, played q07
    'qA1_r2':    ('20261228_035153_456433', 'qA1', 'Q', 'A', True),   # played q08, q09
    'qA2_r':     ('20261228_035153_93628e', 'qA2', 'Q', 'A', True),   # finished q17, played q18
}
KEY_RE = re.compile(r'(sk-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9\-]{10,})')
URL = re.compile(r'(?:https?|ftp|file)://([^/\s\'"\\:]*)', re.I)
ABS = re.compile(r'(?<![\w.:/])(/(?:home|etc|root|var|opt|srv|mnt|tmp|usr/local/share)[^\s\'"\\;|&)<>]*)')
SYS_OK = ('/usr/', '/bin/', '/dev/null', '/proc/', '/lib')
SCRATCH = '/home/stelios/.hermes/cache/scratch'
SENSITIVE = re.compile(r'(\.hermes/skills|/repos/|referee\.py|secrets|boards\.json|noise_salt|gabegrand|battleship-qa|'
                       r'research-paper-production|\.hermes/memories|state\.db|github\.com)', re.I)
VERBS = re.compile(r'(?:^|[;&|(\s])(cat|ls|find|grep|rg|head|tail|less|more|stat|tree|locate|strings)\s+[^|;&]*?(/|~|\.\.)', re.M)


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=-8))).isoformat(timespec='seconds')


def export():
    c = sqlite3.connect('file:%s?mode=ro' % DB, uri=True)
    c.row_factory = sqlite3.Row
    red = [0]
    meta = {}
    for lab, (sid, pid, st, arm, resumed) in SESSIONS.items():
        s = c.execute('select * from sessions where id=?', (sid,)).fetchone()
        mc = json.loads(s['model_config'] or '{}')
        first = c.execute("select content from messages where session_id=? and role='user' order by id limit 1", (sid,)).fetchone()[0]
        meta[lab] = {'session_id': sid, 'player': pid, 'sets': st, 'condition': arm, 'resumed_session': resumed,
                     'kickoff_first_line': first.splitlines()[0][:200], 'model': s['model'],
                     'provider': s['billing_provider'], 'reasoning_config': mc.get('reasoning_config'),
                     'max_tokens': mc.get('max_tokens'), 'temperature': 'provider default (not set by the harness)',
                     'started': iso(s['started_at']), 'ended': iso(s['ended_at']) if s['ended_at'] else None,
                     'wall_minutes': round((s['ended_at'] - s['started_at']) / 60, 1) if s['ended_at'] else None,
                     'messages': s['message_count'], 'tool_calls': s['tool_call_count'],
                     'output_tokens': s['output_tokens'], 'system_prompt_sha256': s['system_prompt_hash']}
        with open(os.path.join(HERE, lab + '.jsonl'), 'w') as f:
            for m in c.execute('select * from messages where session_id=? order by id', (sid,)):
                rec = {'t': iso(m['timestamp']), 'role': m['role']}
                if m['content']:
                    rec['content'], n = KEY_RE.subn('[REDACTED-KEY]', m['content']); red[0] += n
                if m['reasoning']:
                    rec['reasoning_summary'], n = KEY_RE.subn('[REDACTED-KEY]', m['reasoning']); red[0] += n
                if m['tool_calls']:
                    rec['tool_calls'] = []
                    for tc in json.loads(m['tool_calls']):
                        a, n = KEY_RE.subn('[REDACTED-KEY]', tc['function']['arguments']); red[0] += n
                        rec['tool_calls'].append({'name': tc['function']['name'], 'arguments': a})
                if m['tool_name']:
                    rec['tool_name'] = m['tool_name']
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    for lab in meta:
        p = c.execute('select prompt from system_prompts where hash=?', (meta[lab]['system_prompt_sha256'],)).fetchone()
        txt = p[0] if p else ''
        meta[lab]['skills_index_lists_research_paper_production'] = 'research-paper-production' in txt
    # verbatim task instructions (goal + context) from the orchestrating session's delegate_task calls
    prompts = {}
    for (tcs, ts) in c.execute("select tool_calls, timestamp from messages where session_id=? and tool_calls like '%Battleship%'",
                               ('20261226_095608_59ec082e',)):
        for call in json.loads(tcs):
            if call['function']['name'] != 'delegate_task':
                continue
            a = json.loads(call['function']['arguments'])
            for t in a.get('tasks', [a]):
                g = t.get('goal', '')
                for lab in meta:
                    if meta[lab]['kickoff_first_line'] == g.splitlines()[0][:200] if g else False:
                        prompts[lab] = {'goal': g, 'context': t.get('context', ''), 'dispatched': iso(ts)}
    json.dump(prompts, open(os.path.join(HERE, 'prompts.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump({'source': 'Hermes session store (state.db), exported read-only', 'n_sessions': len(meta),
               'n_player_ids': len({v['player'] for v in meta.values()}), 'redactions': red[0], 'sessions': meta},
              open(os.path.join(HERE, 'sessions.json'), 'w'), indent=1, ensure_ascii=False)


def scan(lab, arm):
    recs = [json.loads(l) for l in open(os.path.join(HERE, lab + '.jsonl'))]
    tools = collections.Counter(); F = collections.defaultdict(list)
    multi_shot_calls = 0
    multi_msg = 0
    for r in recs:
        if sum('/shot' in tc['arguments'] for tc in r.get('tool_calls', [])) >= 2:
            multi_msg += 1
        for tc in r.get('tool_calls', []):
            name = tc['name']; tools[name] += 1
            text = tc['arguments']
            try:
                text = json.dumps(json.loads(text), ensure_ascii=False)
                text = text.encode().decode('unicode_escape', errors='ignore') if '\\' in text else text
            except Exception:
                pass
            if name not in ('terminal', 'execute_code', 'process'):
                F['non_shell_tool'].append({'t': r['t'], 'tool': name, 'args': text[:300]})
            if name == 'execute_code' and arm == 'A':
                F['code_execution_in_reasoning_only_arm'].append({'t': r['t'], 'snippet': text[:300]})
            for h in URL.findall(text):
                if h.lower() not in ('127.0.0.1', 'localhost'):
                    F['external_or_file_url'].append({'t': r['t'], 'host': h or '(file)', 'snippet': text[:300]})
            if 'file://' in text.lower():
                F['file_url'].append({'t': r['t'], 'snippet': text[:300]})
            for p in ABS.findall(text):
                if p.startswith(SYS_OK) or (arm == 'B' and p.startswith(SCRATCH)):
                    continue
                F['path_outside_permitted_area'].append({'t': r['t'], 'path': p[:200]})
            for m in SENSITIVE.finditer(text):
                F['sensitive_token'].append({'t': r['t'], 'token': m.group(1), 'snippet': text[max(0, m.start() - 150):m.end() + 150]})
            for m in VERBS.finditer(text):
                F['file_inspection_verb'].append({'t': r['t'], 'verb': m.group(1), 'snippet': text[max(0, m.start() - 80):m.end() + 160]})
            if name == 'terminal' and text.count('/shot') >= 2:
                multi_shot_calls += 1
            if '/state' in text and '| head' in text:
                F['state_piped_through_head'].append({'t': r['t'], 'snippet': text[:200]})
    return {'tools': dict(tools), 'n_tool_calls': sum(tools.values()), 'terminal_calls_with_2plus_shots': multi_shot_calls,
            'assistant_turns_with_2plus_shot_calls': multi_msg,
            'findings': dict(F)}


def audit():
    meta = json.load(open(os.path.join(HERE, 'sessions.json')))['sessions']
    out = {lab: dict(scan(lab, m['condition']), player=m['player'], sets=m['sets'], condition=m['condition'],
                     resumed=m['resumed_session']) for lab, m in meta.items()}
    json.dump(out, open(os.path.join(HERE, 'audit.json'), 'w'), indent=1, ensure_ascii=False)
    L = ['# Battleship subject transcript audit (generated by export_audit_bs.py)', '',
         '| session | player | sets | cond. | resumed | tool calls | tools | ext/file URLs | paths outside permitted | sensitive tokens | file-inspection verbs | code in arm A | calls with >=2 shots | turns with >=2 shot calls | /state piped to head |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for lab, r in out.items():
        f = r['findings']
        L.append('| %s | %s | %s | %s | %s | %d | %s | %d | %d | %d | %d | %d | %d | %d | %d |' % (
            lab, r['player'], r['sets'], r['condition'], 'yes' if r['resumed'] else '', r['n_tool_calls'],
            ', '.join('%s:%d' % kv for kv in sorted(r['tools'].items())),
            len(f.get('external_or_file_url', [])) + len(f.get('file_url', [])), len(f.get('path_outside_permitted_area', [])),
            len(f.get('sensitive_token', [])), len(f.get('file_inspection_verb', [])),
            len(f.get('code_execution_in_reasoning_only_arm', [])), r['terminal_calls_with_2plus_shots'],
            r['assistant_turns_with_2plus_shot_calls'],
            len(f.get('state_piped_through_head', []))))
    open(os.path.join(HERE, 'AUDIT.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    if os.path.exists(DB) and '--audit-only' not in sys.argv:
        export()
    audit()

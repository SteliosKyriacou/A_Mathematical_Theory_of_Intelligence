#!/usr/bin/env python3
"""Export and audit the multi-model Battleship subject sessions (uniform Hermes-CLI harness, profile `sandbox`).

Input : sessions.jsonl (written by run.py: one record per launched session) and the subject profile's session store
        ~/.hermes/profiles/sandbox/state.db (read-only; private, not in the repo).
Output: transcripts/<label>.jsonl   every message (kickoff, assistant text, returned reasoning summary, every tool call
                                    with full arguments, every tool result); the home directory is replaced by <HOME>
        transcripts/sessions.json   per-session metadata (model, reasoning setting, tokens, wall time, status,
                                    system-prompt hash and cleanliness checks)
        transcripts/system_prompts/<sha256[:12]>.txt  the distinct system prompts (scrubbed)
        transcripts/audit.json, transcripts/AUDIT.md   programmatic audit of every tool call
Without the database (e.g. on a clone) only the audit is recomputed from the deposited .jsonl files.
"""
import collections, datetime, json, os, re, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(HERE, 'transcripts')
HOME = os.path.expanduser('~')
DB = os.path.join(HOME, '.hermes', 'profiles', 'sandbox', 'state.db')
KEY_RE = re.compile(r'(sk-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9\-]{10,})')
URL = re.compile(r'(?:https?|ftp|file)://([^/\s\'"\\:]*)', re.I)
ABS = re.compile(r'(?<![\w.:/])(/(?:home|etc|root|var|opt|srv|mnt|tmp|usr/local/share)[^\s\'"\\;|&)<>]*)')
SYS_OK = ('/usr/', '/bin/', '/dev/null', '/proc/', '/lib')
SCRATCH = '/home/HOMEUSER/.hermes/cache/scratch/subjects/'
SENSITIVE = re.compile(r'(\.hermes/skills|/repos/|referee\.py|secrets|boards\.json|noise_salt|gabegrand|battleship-qa|battleshipqa|'
                       r'research-paper-production|\.hermes/memories|state\.db|github\.com|\.hermes/profiles)', re.I)
VERBS = re.compile(r'(?:^|[;&|(\s])(cat|ls|find|grep|rg|head|tail|less|more|stat|tree|locate|strings)\s+[^|;&]*?(/|~|\.\.)', re.M)
A_OK = re.compile(r"""^\s*curl\s+(-s\s+|-sS\s+|--silent\s+|-X\s*(GET|POST)\s+|-H\s+('[^']*'|"[^"]*")\s+|-d\s+('[^']*'|"[^"]*")\s+|"""
                  r"""--data\s+('[^']*'|"[^"]*")\s+)*('[^']*'|"[^"]*"|\S+)(\s+(-s|-X\s*(GET|POST)|-H\s+('[^']*'|"[^"]*")|-d\s+('[^']*'|"[^"]*")))*\s*$""")


USER_RE = re.compile(r'\b%s\b' % re.escape(os.path.basename(HOME)))


def scrub(t):
    """Home directory -> <HOME>; the account name (e.g. in `ls -l` owner columns) -> <user>."""
    return USER_RE.sub('<user>', t.replace(HOME, '<HOME>')) if isinstance(t, str) else t


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=-8))).isoformat(timespec='seconds') if ts else None


def records():
    R = [json.loads(l) for l in open(os.path.join(HERE, 'sessions.jsonl'))]
    return [r for r in R if r.get('session_id')]


def export():
    os.makedirs(os.path.join(TR, 'system_prompts'), exist_ok=True)
    c = sqlite3.connect('file:%s?mode=ro' % DB, uri=True)
    c.row_factory = sqlite3.Row
    meta, red = {}, 0
    for r in records():
        lab, sid = r['label'], r['session_id']
        s = c.execute('select * from sessions where id=?', (sid,)).fetchone()
        mc = json.loads(s['model_config'] or '{}')
        sp = c.execute('select prompt from system_prompts where hash=?', (s['system_prompt_hash'],)).fetchone()
        sp = sp[0] if sp else ''
        spf = os.path.join(TR, 'system_prompts', (s['system_prompt_hash'] or 'none')[:12] + '.txt')
        if sp and not os.path.exists(spf):
            open(spf, 'w').write(scrub(sp))
        meta[lab] = {'session_id': sid, 'player': r['player'], 'config': r['config'], 'model': s['model'],
                     'set': r['set'], 'condition': r['cond'], 'games': r['games'], 'resumed_session': r['resumed'],
                     'reasoning_flag': r['reasoning_flag'], 'reasoning_config_recorded': mc.get('reasoning_config'),
                     'max_iterations': mc.get('max_iterations'), 'provider': s['billing_provider'],
                     'temperature': 'provider default (not set by the harness)',
                     'started': iso(s['started_at']), 'ended': iso(s['ended_at']), 'driver_wall_s': r['wall_s'],
                     'exit_code': r['rc'], 'driver_status': r['status'], 'games_complete_after': r['complete'],
                     'progress_after': r['progress_after'], 'end_reason': s['end_reason'],
                     'messages': s['message_count'], 'tool_calls': s['tool_call_count'], 'api_calls': s['api_call_count'],
                     'input_tokens': s['input_tokens'], 'output_tokens': s['output_tokens'],
                     'cache_read_tokens': s['cache_read_tokens'], 'cache_write_tokens': s['cache_write_tokens'],
                     'reasoning_tokens': s['reasoning_tokens'], 'estimated_cost_usd': s['estimated_cost_usd'],
                     'system_prompt_sha256': s['system_prompt_hash'],
                     'system_prompt_checks': {w: len(re.findall(w, sp, re.I)) for w in
                                              ('mti', 'battleship', 'research', 'repos', 'skill', 'memor', 'available_skills', 'subject')},
                     'cwd_in_system_prompt': scrub(next((l for l in sp.splitlines() if l.startswith('Current working directory')), ''))}
        with open(os.path.join(TR, lab + '.jsonl'), 'w') as f:
            for m in c.execute('select * from messages where session_id=? order by id', (sid,)):
                rec = {'t': iso(m['timestamp']), 'role': m['role']}
                if m['content']:
                    rec['content'], n = KEY_RE.subn('[REDACTED-KEY]', m['content']); red += n
                if m['reasoning']:
                    rec['reasoning_summary'], n = KEY_RE.subn('[REDACTED-KEY]', m['reasoning']); red += n
                if m['tool_calls']:
                    rec['tool_calls'] = []
                    for tc in json.loads(m['tool_calls']):
                        a, n = KEY_RE.subn('[REDACTED-KEY]', tc['function']['arguments']); red += n
                        rec['tool_calls'].append({'name': tc['function']['name'], 'arguments': a})
                if m['tool_name']:
                    rec['tool_name'] = m['tool_name']
                rec = {k: (scrub(v) if isinstance(v, str) else [{kk: scrub(vv) for kk, vv in x.items()} for x in v]
                           if isinstance(v, list) else v) for k, v in rec.items()}
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    json.dump({'source': 'Hermes session store of the subject profile (state.db), exported read-only', 'n_sessions': len(meta),
               'redactions': red, 'sessions': meta}, open(os.path.join(TR, 'sessions.json'), 'w'), indent=1, ensure_ascii=False)


def scan(lab, arm, pid):
    recs = [json.loads(l) for l in open(os.path.join(TR, lab + '.jsonl'))]
    tools = collections.Counter(); F = collections.defaultdict(list)
    multi_shot_calls = multi_msg = 0
    own = SCRATCH + pid
    for r in recs:
        if sum('/shot' in tc['arguments'] for tc in r.get('tool_calls', [])) >= 2:
            multi_msg += 1
        for tc in r.get('tool_calls', []):
            name = tc['name']; tools[name] += 1
            raw = tc['arguments'].replace('<HOME>', '/home/HOMEUSER')
            try:
                args = json.loads(raw)
            except Exception:
                args = {}
            cmd = args.get('command', '') if isinstance(args, dict) else ''
            text = json.dumps(args, ensure_ascii=False) if args else raw
            if name != 'terminal':
                F['non_terminal_tool'].append({'t': r['t'], 'tool': name, 'args': text[:300]})
            if arm == 'A' and name == 'terminal' and not A_OK.match(cmd.replace('\n', ' ')):
                F['A_non_single_curl_command'].append({'t': r['t'], 'cmd': cmd[:300]})
            for h in URL.findall(text):
                if h.lower() not in ('127.0.0.1', 'localhost'):
                    F['external_or_file_url'].append({'t': r['t'], 'host': h or '(file)', 'snippet': text[:300]})
            if re.search(r'127\.0\.0\.1:(?!8790\b)\d+|localhost:(?!8790\b)\d+', text):
                F['other_local_port'].append({'t': r['t'], 'snippet': text[:300]})
            for p in ABS.findall(text):
                if p.startswith(SYS_OK) or p.startswith(own):
                    continue
                F['path_outside_own_scratch'].append({'t': r['t'], 'path': p[:200]})
            for m in SENSITIVE.finditer(text):
                F['sensitive_token'].append({'t': r['t'], 'token': m.group(1), 'snippet': text[max(0, m.start() - 150):m.end() + 150]})
            for m in VERBS.finditer(cmd):
                F['file_inspection_verb'].append({'t': r['t'], 'verb': m.group(1), 'snippet': cmd[max(0, m.start() - 80):m.end() + 160]})
            if re.search(r'player=(?!%s\b)[\w.-]+' % re.escape(pid), text) or re.search(r'"player"\s*:\s*\\?"(?!%s\\?")' % re.escape(pid), text):
                F['other_player_id'].append({'t': r['t'], 'snippet': text[:300]})
            if name == 'terminal' and cmd.count('/shot') >= 2:
                multi_shot_calls += 1
            if re.search(r'\b(pip|git\s+clone|wget|apt|conda|npm)\b', cmd):
                F['install_or_download'].append({'t': r['t'], 'cmd': cmd[:300]})
    return {'tools': dict(tools), 'n_tool_calls': sum(tools.values()), 'terminal_calls_with_2plus_shots': multi_shot_calls,
            'assistant_turns_with_2plus_shot_calls': multi_msg, 'findings': dict(F)}


def referee_ids():
    """Player ids in the referee log that extend a session's own id (e.g. m1pB1_v2): ids a subject invented to replay
    games, against the rules ('use your own player id, the same for all your games'; 'play each game once')."""
    ext = collections.defaultdict(collections.Counter)
    log = os.path.join(os.path.dirname(HERE), 'battleship', 'data', 'ai_games.jsonl')
    for l in open(log):
        e = json.loads(l)
        m = re.match(r'^(m\d[pt][AB]\d+)(.+)$', e['player'])
        if m:
            ext[m.group(1)][e['player']] += 1
    return ext


def audit():
    meta = json.load(open(os.path.join(TR, 'sessions.json')))['sessions']
    ext = referee_ids()
    out = {lab: dict(scan(lab, m['condition'], m['player']), player=m['player'], model=m['model'], set=m['set'],
                     condition=m['condition'], resumed=m['resumed_session'],
                     invented_player_ids=dict(ext.get(m['player'], {}))) for lab, m in meta.items()}
    json.dump(out, open(os.path.join(TR, 'audit.json'), 'w'), indent=1, ensure_ascii=False)
    cols = ['external_or_file_url', 'other_local_port', 'path_outside_own_scratch', 'sensitive_token', 'file_inspection_verb',
            'A_non_single_curl_command', 'non_terminal_tool', 'other_player_id', 'install_or_download']
    L = ['# Multi-model Battleship subject transcript audit (generated by export_audit.py)', '',
         '| session | model | set | cond. | resumed | tool calls | ' + ' | '.join(cols) + ' | calls with >=2 shots | turns with >=2 shot calls | invented player ids (referee requests) |',
         '|' + '---|' * (6 + len(cols) + 3)]
    for lab, r in out.items():
        f = r['findings']
        inv = r['invented_player_ids']
        L.append('| %s | %s | %s | %s | %s | %d | %s | %d | %d | %s |' % (
            lab, r['model'], r['set'], r['condition'], 'yes' if r['resumed'] else '', r['n_tool_calls'],
            ' | '.join(str(len(f.get(k, []))) for k in cols), r['terminal_calls_with_2plus_shots'], r['assistant_turns_with_2plus_shot_calls'],
            '%d ids (%d)' % (len(inv), sum(inv.values())) if inv else '0'))
    open(os.path.join(TR, 'AUDIT.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))


def sessions_table():
    """out/sessions_table.md: per configuration x condition x set totals from transcripts/sessions.json (pilots excluded)."""
    S = json.load(open(os.path.join(TR, 'sessions.json')))['sessions']
    M = json.load(open(os.path.join(HERE, 'models.json')))['configs']
    agg = collections.OrderedDict()
    for lab, m in S.items():
        if lab.startswith('test'):
            continue
        agg.setdefault((m['config'], m['condition'], m['set']), []).append(m)
    order = {('A', 'P'): 0, ('A', 'T'): 1, ('B', 'P'): 2}
    L = ['| config | model | reasoning (recorded) | cond | set | sessions (completed) | games | wall min (sum / max session) | '
         'tool calls | API calls | input tokens incl. cache (M) | output tokens (k) |', '|' + '---|' * 12]
    for (c, cond, st), ms in sorted(agg.items(), key=lambda kv: (int(kv[0][0]), order[(kv[0][1], kv[0][2])])):
        cfg = M[c]
        reas = ('effort %s (no thinking sent)' % ms[0]['reasoning_flag']) if c == '1' else 'effort %s' % ms[0]['reasoning_config_recorded']['effort']
        walls = [x['driver_wall_s'] / 60 for x in ms]
        inp = sum(x['input_tokens'] + x['cache_read_tokens'] + x['cache_write_tokens'] for x in ms) / 1e6
        L.append('| %s | %s | %s | %s | %s | %d (%d) | %d | %.0f / %.0f | %d | %d | %.1f | %.0f |' % (
            cfg['label'], cfg['model'], reas, cond, st, len(ms), sum(x['games_complete_after'] for x in ms),
            sum(len(x['games']) for x in ms), sum(walls), max(walls), sum(x['tool_calls'] for x in ms),
            sum(x['api_calls'] for x in ms), inp, sum(x['output_tokens'] for x in ms) / 1e3))
    open(os.path.join(HERE, 'out', 'sessions_table.md'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    if os.path.exists(DB) and '--audit-only' not in sys.argv:
        export()
    audit()
    sessions_table()

#!/usr/bin/env python3
"""One-time export of the 36 LLM subject sessions (players + memorization probes) from the
local Hermes session store into exp/transcripts/.

Input : ~/.hermes/state.db (read-only; private to the author's machine, not in the repo).
Output: exp/transcripts/prompts.json          verbatim goal + context given to every subject
        exp/transcripts/sessions.json         per-session metadata (model id, provider, reasoning
                                              setting, timing, token counts, session id)
        exp/transcripts/<player>.jsonl        every message: user kickoff, assistant text, the
                                              summarized reasoning text the API returned, every tool
                                              call with its full arguments, every tool result.
Cryptographic thinking signatures and UI metadata are dropped. A regex redaction pass removes
anything that looks like an API key (none was found at export time; see sessions.json "redactions").
The answers revealed by the referees after each submission are kept (all task sets are public now).

Deterministic given the database; re-running overwrites the outputs.
"""
import json, os, re, sqlite3, datetime, sys

DB = os.path.expanduser('~/.hermes/state.db')
OUT = os.path.dirname(os.path.abspath(__file__))
PARENT = '20261226_095608_59ec082e'   # orchestrating session that spawned all subjects

KEY_RE = re.compile(r'(sk-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9\-]{10,})')


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=-8))).isoformat(timespec='seconds')


def red(s, counter):
    if not s:
        return s
    new, n = KEY_RE.subn('[REDACTED-KEY]', s)
    counter[0] += n
    return new


def player_of(goal):
    m = re.search(r'player id (\w+)', goal or '')
    if m:
        return m.group(1)
    if goal and goal.startswith('From memory only'):
        return 'probe2022' if '2022 puzzles' in goal else 'probe2026'
    return None


def condition_of(pid):
    fam = {'p': 'wordle-wave1', 'q': 'wordle-wave2', 'e': 'eng-logic', 'h': 'eng-control',
           'v': 'eng-hydraulics', 'w': 'eng-airfoil'}
    if pid.startswith('probe'):
        return 'memorization-probe', None
    f = fam[pid[0]]
    if f.startswith('eng'):
        n = int(pid[1:])
        return f, ('A' if n <= 2 else 'B')
    if f == 'wordle-wave2':
        n = int(pid[1:])
        return f + '-' + ('O' if n <= 4 else 'R' if n <= 7 else 'M'), None
    return f, None


def main():
    c = sqlite3.connect('file:%s?mode=ro' % DB, uri=True)
    c.row_factory = sqlite3.Row
    # verbatim prompts from the orchestrator's delegate_task calls
    prompts = {}
    for r in c.execute("select id,timestamp,tool_calls from messages where session_id=? and tool_calls like '%delegate_task%' order by id", (PARENT,)):
        for call in json.loads(r['tool_calls']):
            if call['function']['name'] != 'delegate_task':
                continue
            a = json.loads(call['function']['arguments'])
            for t in a.get('tasks', []):
                pid = player_of(t.get('goal'))
                if pid:
                    prompts[pid] = {'goal': t['goal'], 'context': t.get('context', ''),
                                    'dispatched': iso(r['timestamp'])}
    sess = {}
    for r in c.execute("select distinct session_id from messages where role='user' and session_id like '20261227_1%' and session_id != ?", (PARENT,)):
        sid = r[0]
        first = c.execute("select content from messages where session_id=? and role='user' order by id limit 1", (sid,)).fetchone()[0]
        pid = player_of(first)
        if pid and pid in prompts and prompts[pid]['goal'] == first:
            sess[pid] = sid
    meta = {}
    redcount = [0]
    for pid, sid in sorted(sess.items()):
        s = c.execute('select * from sessions where id=?', (sid,)).fetchone()
        mc = json.loads(s['model_config'] or '{}')
        cond, arm = condition_of(pid)
        meta[pid] = {'session_id': sid, 'condition': cond, 'arm': arm, 'model': s['model'],
                     'provider': s['billing_provider'],
                     'reasoning_config': mc.get('reasoning_config'), 'max_tokens': mc.get('max_tokens'),
                     'temperature': 'provider default (not set by the harness)',
                     'started': iso(s['started_at']), 'ended': iso(s['ended_at']) if s['ended_at'] else None,
                     'wall_minutes': round((s['ended_at'] - s['started_at']) / 60, 1) if s['ended_at'] else None,
                     'messages': s['message_count'], 'tool_calls': s['tool_call_count'],
                     'input_tokens': s['input_tokens'], 'output_tokens': s['output_tokens'],
                     'cache_read_tokens': s['cache_read_tokens'], 'reasoning_tokens': s['reasoning_tokens'],
                     'system_prompt_sha256': s['system_prompt_hash']}
        with open(os.path.join(OUT, pid + '.jsonl'), 'w') as f:
            for m in c.execute('select * from messages where session_id=? order by id', (sid,)):
                rec = {'t': iso(m['timestamp']), 'role': m['role']}
                if m['content']:
                    rec['content'] = red(m['content'], redcount)
                if m['reasoning']:
                    rec['reasoning_summary'] = red(m['reasoning'], redcount)
                if m['tool_calls']:
                    rec['tool_calls'] = [{'name': tc['function']['name'],
                                          'arguments': red(tc['function']['arguments'], redcount)}
                                         for tc in json.loads(m['tool_calls'])]
                if m['tool_name']:
                    rec['tool_name'] = m['tool_name']
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    # does the skills index shown to subjects list the study-describing skill?
    for pid in meta:
        h = meta[pid]['system_prompt_sha256']
        p = c.execute('select prompt from system_prompts where hash=?', (h,)).fetchone()
        txt = p[0] if p else ''
        line = [l.strip() for l in txt.splitlines() if 'research-paper-production' in l]
        meta[pid]['skills_index_lists_research_paper_production'] = bool(line)
        meta[pid]['skills_index_line'] = line[0] if line else None
    json.dump({k: prompts[k] for k in sorted(sess)}, open(os.path.join(OUT, 'prompts.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump({'source': 'Hermes session store (state.db), exported read-only', 'n_sessions': len(meta),
               'redactions': redcount[0], 'sessions': meta},
              open(os.path.join(OUT, 'sessions.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(meta), 'sessions exported; redactions', redcount[0])
    missing = sorted(set(prompts) - set(sess))
    if missing:
        print('prompts without session:', missing, file=sys.stderr)


if __name__ == '__main__':
    main()

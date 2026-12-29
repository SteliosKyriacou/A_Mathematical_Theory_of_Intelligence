#!/usr/bin/env python3
"""Uniform multi-model subject harness for the P3 Battleship referee (http://127.0.0.1:8790).

Every subject session is one headless Hermes CLI run in the dedicated, empty profile `sandbox`
(no memories, no skills, no MCP, terminal toolset only) started with a scrubbed environment
(no inherited HERMES_* / TERMINAL_* variables of the orchestrating agent) and cwd = its own scratch dir
<HOME>/.hermes/cache/scratch/subjects/<player>/ .

Prompts: the exact player prompts of the earlier opus-5-5 subagent runs (transcripts/prompts.json: pA1 for
condition A on set P, pB1 for condition B on set P, tA1 for condition A on set T) with only the player id,
the game list (and for B the scratch path) substituted. In the earlier runs the 'goal' was the user message and
the 'context' sat in the subagent's system prompt; here both go into the single user message (goal, blank
line, context). Player ids are neutral: m<config><set><cond><k>, e.g. m3pA2.

Usage:
  run.py plan                      list all sessions
  run.py pilot                     one game (p01, condition A) per config, player ids test_m<c>pilot
  run.py run [--only m1pA1,...] [--configs 1,2] [--jobs 6]
                                   run / resume sessions (skips completed ones; incomplete sessions are resumed
                                   with the same player id and a prompt that first GETs its own /state)
  run.py status                    referee progress of every planned session
The referee is only read (GET /state) by this driver; subjects POST to it themselves.
"""
import argparse, concurrent.futures as cf, datetime, json, os, re, sqlite3, subprocess, sys, threading, time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_P3 = os.path.dirname(HERE)
HOME = os.path.expanduser('~')
REF = 'http://127.0.0.1:8790'
PROFILE = 'sandbox'
PROFILE_DB = os.path.join(HOME, '.hermes', 'profiles', PROFILE, 'state.db')
SCRATCH = os.path.join(HOME, '.hermes', 'cache', 'scratch', 'subjects')
SESS_DIR = os.path.join(HERE, 'sessions')
PROMPTS = json.load(open(os.path.join(REPO_P3, 'transcripts', 'prompts.json')))
MAX_TURNS = 250
HARD_TIMEOUT = {'A': 150 * 60, 'B': 240 * 60}

# config code -> (model, reasoning effort passed via --reasoning). Release dates/tier for the scaling plot are in
# analysis (models.json).
CONFIGS = {
    '1': ('claude-haiku-4-5', 'medium'),   # NB Hermes sends no thinking parameter to Haiku <= 4.5 (adapter policy)
    '2': ('claude-haiku-5-5', 'medium'),
    '3': ('claude-sonnet-5-6', 'medium'),
    '4': ('claude-opus-5-6', 'medium'),
    '5': ('claude-opus-5-5', 'low'),
    '6': ('claude-opus-5-5', 'medium'),    # harness check vs the earlier subagent runs: 5 P games, condition A only
    '7': ('claude-opus-5-5', 'medium'),    # round-4 addition: medium effort, full condition-A design on P and T
}                                          # (new player ids m7pA1-4 / m7tA1-4; within-harness effort and harness contrasts)
SPLIT = [range(1, 6), range(6, 11), range(11, 15), range(15, 19)]   # as pA1-pA4 / tA1-tA4


def plan():
    S = {}
    for c in CONFIGS:
        if c == '6':
            S['m6pA1'] = dict(config=c, set='P', cond='A', games=['p%02d' % i for i in SPLIT[0]])
            continue
        if c == '7':
            for k, r in enumerate(SPLIT, 1):
                S['m7pA%d' % k] = dict(config=c, set='P', cond='A', games=['p%02d' % i for i in r])
                S['m7tA%d' % k] = dict(config=c, set='T', cond='A', games=['t%02d' % i for i in r])
            continue
        for k, r in enumerate(SPLIT, 1):
            S['m%spA%d' % (c, k)] = dict(config=c, set='P', cond='A', games=['p%02d' % i for i in r])
        S['m%spB1' % c] = dict(config=c, set='P', cond='B', games=['p%02d' % i for i in range(1, 19)])
        for k, r in enumerate(SPLIT, 1):
            S['m%stA%d' % (c, k)] = dict(config=c, set='T', cond='A', games=['t%02d' % i for i in r])
    return S


def pilot_plan():
    return {'test_m%spilot' % c: dict(config=c, set='P', cond='A', games=['p01']) for c in CONFIGS if c not in ('6', '7')}


def _sub(text, old_pid, pid, old_games, games):
    text = text.replace(', '.join(old_games), ', '.join(games))
    text = text.replace('<HOME>/.hermes/cache/scratch/%s/' % old_pid, '<HOME>/.hermes/cache/scratch/subjects/%s/' % pid)
    text = re.sub(r'\b%s\b' % re.escape(old_pid), pid, text)
    return text.replace('<HOME>', HOME)


def fresh_prompt(pid, s):
    if s['set'] == 'P' and s['cond'] == 'A':
        src, old = PROMPTS['pA1'], ['p01', 'p02', 'p03', 'p04', 'p05']
        goal = _sub(src['goal'], 'pA1', pid, old, s['games'])
        ctx = _sub(src['context'], 'pA1', pid, old, s['games'])
    elif s['set'] == 'P' and s['cond'] == 'B':
        src, old = PROMPTS['pB1'], ['p%02d' % i for i in range(1, 19)]
        goal = _sub(src['goal'], 'pB1', pid, old, s['games'])
        ctx = _sub(src['context'], 'pB1', pid, old, s['games'])
    elif s['set'] == 'T' and s['cond'] == 'A':
        src, old = PROMPTS['tA1'], ['t01', 't02', 't03', 't04', 't05']
        goal = src['goal'].replace('t01-t05', '%s-%s' % (s['games'][0], s['games'][-1]))
        goal = _sub(goal, 'tA1', pid, old, s['games'])
        ctx = _sub(src['context'], 'tA1', pid, old, s['games'])
    else:
        raise ValueError(s)
    assert ', '.join(s['games']) in ctx and pid in ctx, (pid, ctx)
    return goal + '\n\n' + ctx


def resume_prompt(pid, s, inprog, remaining):
    """Resumed session (same player id), modelled on the earlier resume prompts (prompts.json qA1_res1)."""
    base = fresh_prompt(pid, s)
    ground = base[base.index('Ground rules (important):'):]
    rules = "%s/rules?set=P" % REF if s['set'] == 'P' else "%s/rules" % REF
    games = "%s/games?set=P" % REF if s['set'] == 'P' else "%s/games" % REF
    rest = [g for g in remaining if g != inprog]
    if inprog:
        goal = 'Finish Battleship game %s%s as player %s.' % (inprog, (' and play ' + ', '.join(rest)) if rest else '', pid)
        tasks = ("(1) finish game %s, already in progress \u2014 first GET '%s/state?player=%s&game=%s' to see its full "
                 "history (shots, questions and answers), then continue to completion" % (inprog, REF, pid, inprog))
        if rest:
            tasks += '; (2) then play %s in the order listed, one at a time, each to completion' % ', '.join(rest)
    else:
        goal = 'Play Battleship games %s as player %s.' % (', '.join(rest), pid)
        tasks = 'play %s in the order listed, one at a time, each to completion' % ', '.join(rest)
    ctx = ("A Battleship game server is running at %s . Read the rules: curl -s '%s' (also GET '%s'). You are "
           "continuing as player id \"%s\" (a previous session of this player was interrupted). Your tasks: %s. Try to "
           "sink all ships in as few shots as possible. Be economical: one curl call per action, no wasted status "
           "calls.\n\n" % (REF, rules, games, pid, tasks)) + ground
    return goal + '\n\n' + ctx


def state(pid, g):
    with urllib.request.urlopen('%s/state?player=%s&game=%s' % (REF, pid, g), timeout=20) as r:
        return json.load(r)


def progress(pid, s):
    out = {}
    for g in s['games']:
        st = state(pid, g)
        out[g] = 'done' if st['game_over'] else ('inprog' if st['shots_used'] or st['questions_used'] else 'new')
    return out


def clean_env(scratch):
    env = {k: os.environ[k] for k in ('HOME', 'USER', 'LOGNAME', 'LANG', 'LC_ALL', 'SHELL') if k in os.environ}
    env.update(PATH='%s/.local/bin:/usr/local/bin:/usr/bin:/bin' % HOME, TERM='dumb', TERMINAL_CWD=scratch,
               PYTHONUNBUFFERED='1')
    return env


def session_meta(sid):
    c = sqlite3.connect('file:%s?mode=ro' % PROFILE_DB, uri=True)
    c.row_factory = sqlite3.Row
    r = c.execute('select * from sessions where id=?', (sid,)).fetchone()
    if r is None:
        return {}
    d = dict(r)
    mc = json.loads(d.get('model_config') or '{}')
    keep = ['model', 'started_at', 'ended_at', 'end_reason', 'message_count', 'tool_call_count', 'api_call_count',
            'input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_write_tokens', 'reasoning_tokens',
            'estimated_cost_usd', 'billing_provider', 'cwd', 'system_prompt_hash']
    m = {k: d.get(k) for k in keep}
    m['reasoning_config'] = mc.get('reasoning_config')
    m['max_iterations'] = mc.get('max_iterations')
    return m


LOCK = threading.Lock()


def append_record(rec):
    with LOCK:
        with open(os.path.join(HERE, 'sessions.jsonl'), 'a') as f:
            f.write(json.dumps(rec) + '\n')


def run_one(pid, s, attempt):
    model, effort = CONFIGS[s['config']]
    scratch = os.path.join(SCRATCH, pid)
    os.makedirs(scratch, exist_ok=True)
    d = os.path.join(SESS_DIR, pid)
    os.makedirs(d, exist_ok=True)
    pr = progress(pid, s)
    if all(v == 'done' for v in pr.values()):
        return pid, 'already_complete'
    started_any = any(v != 'new' for v in pr.values())
    if started_any:
        inprog = next((g for g, v in pr.items() if v == 'inprog'), None)
        remaining = [g for g, v in pr.items() if v != 'done']
        prompt = resume_prompt(pid, s, inprog, remaining)
        label = '%s_res%d' % (pid, attempt)
    else:
        prompt = fresh_prompt(pid, s)
        label = pid
    qf = os.path.join(d, label + '.prompt.txt')
    open(qf, 'w').write(prompt)
    cmd = ['hermes', '-p', PROFILE, 'chat', '--oneshot', '-Q', '--query-file', qf, '-m', model, '--provider',
           'anthropic', '-t', 'terminal', '--max-turns', str(MAX_TURNS), '--reasoning', effort, '--source', 'tool']
    t0 = time.time()
    log = open(os.path.join(d, label + '.log'), 'w')
    log.write('# %s\n# cmd: %s\n# cwd: %s\n\n' % (datetime.datetime.now().isoformat(timespec='seconds'), ' '.join(cmd), scratch))
    log.flush()
    status = 'exited'
    try:
        p = subprocess.run(cmd, cwd=scratch, env=clean_env(scratch), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=HARD_TIMEOUT[s['cond']])
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        out, rc, status = (e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or ''), None, 'timeout'
    log.write(out)
    log.close()
    wall = time.time() - t0
    m = re.findall(r'session_id:\s*(\S+)', out)
    sid = m[-1] if m else None
    pr2 = progress(pid, s)
    rec = dict(label=label, player=pid, config=s['config'], model=model, reasoning_flag=effort, set=s['set'],
               cond=s['cond'], games=s['games'], resumed=started_any, attempt=attempt, session_id=sid, rc=rc,
               status=status, wall_s=round(wall, 1), progress_before=pr, progress_after=pr2,
               complete=all(v == 'done' for v in pr2.values()),
               finished=datetime.datetime.now().isoformat(timespec='seconds'))
    if sid:
        try:
            rec['hermes'] = session_meta(sid)
        except Exception as ex:  # db busy etc.
            rec['hermes_error'] = repr(ex)
    append_record(rec)
    return pid, 'complete' if rec['complete'] else 'incomplete'


def run_session(pid, s, max_attempts=3):
    res = None
    for a in range(1, max_attempts + 1):
        pid, res = run_one(pid, s, a)
        print(time.strftime('%H:%M:%S'), pid, 'attempt', a, res, flush=True)
        if res in ('complete', 'already_complete'):
            break
        time.sleep(30)
    return pid, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'pilot', 'run', 'status'])
    ap.add_argument('--only', default='')
    ap.add_argument('--configs', default='')
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    P = pilot_plan() if a.cmd == 'pilot' else plan()
    if a.only:
        P = {k: v for k, v in P.items() if k in a.only.split(',')}
    if a.configs:
        P = {k: v for k, v in P.items() if v['config'] in a.configs.split(',')}
    if a.cmd == 'plan':
        for k, v in P.items():
            print(k, CONFIGS[v['config']], v['set'], v['cond'], ' '.join(v['games']))
        print(len(P), 'sessions')
        return
    if a.cmd == 'status':
        for k, v in P.items():
            pr = progress(k, v)
            print('%-8s %-20s %s%s %s' % (k, CONFIGS[v['config']][0] + '/' + CONFIGS[v['config']][1], v['set'], v['cond'],
                                          ' '.join('%s:%s' % (g, st[0]) for g, st in pr.items())))
        return
    assert a.jobs <= 6
    # interleave configs so concurrent sessions spread over models (B sessions first: they are the longest)
    keys = sorted(P, key=lambda k: (P[k]['cond'] != 'B', P[k]['set'] == 'T', k[-1], P[k]['config']))
    print('queue:', keys, flush=True)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for pid, res in ex.map(lambda k: run_session(k, P[k]), keys):
            pass
    print('all done', flush=True)


if __name__ == '__main__':
    main()

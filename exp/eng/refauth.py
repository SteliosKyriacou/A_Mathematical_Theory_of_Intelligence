"""Shared configuration, optional player authentication and rules versioning for the four hidden-world referees.

Added in the round-2 revision (review R2 M3/M5, R1 minor 5-6).  DEFAULT BEHAVIOUR IS UNCHANGED: with no
configuration a referee runs exactly as in the pilot (open mode: self-declared player ids, rules version 1 served
verbatim, family-specific port/log/task paths).  The live pilot referees therefore keep serving the pilot rules.

Configuration (command-line flags or environment variables; flags win):
  --host H            MTI_HOST           bind address (default 127.0.0.1)
  --port N            MTI_PORT           port (default: the family's pilot port 8781-8784)
  --log PATH          MTI_LOG            append-only request log (default: the family's pilot log under data/)
  --tasks PATH        MTI_TASKS          task file (default secrets/tasks.json; fresh private sets are written to
                                         secrets/private/<tag>/tasks.json by the generators, see exp/eng/fresh_set.py)
  --tokens PATH       MTI_TOKENS         token file -> AUTHENTICATED mode (below)
  --rules-version V   MTI_RULES_VERSION  1 = pilot wording (default), 2 = corrected wording for future releases
  --allow-test        MTI_ALLOW_TEST=1   accept player ids with a reserved prefix (default: refused in auth mode)

Authenticated mode (a token file is given).  The file is JSON:
  {"version": 1,
   "admin_token_sha256": "<hex, optional; enables POST /admin/issue>",
   "players": {"<player id>": {"token_sha256": "<hex>", "K": <optional per-player budget <= family K>,
                               "tasks": [<optional list of task ids this player may play>]}}}
Tokens are random 256-bit strings; only their SHA-256 is stored.  Issue them offline with
  python exp/eng/refauth.py issue --tokens tokens.json --player p01 [--K 4] [--tasks t1,t2]
(prints the token once), or online with POST /admin/issue {"player":..,"K":..,"tasks":[..]} and header
"Authorization: Bearer <admin token>".  In authenticated mode every /query, /submit and /state request must carry
"Authorization: Bearer <token>" (or "X-Player-Token: <token>", or a JSON/query field "token"); the player is the
token's player (a "player" field, if present, must match), unknown tokens are rejected (401), /state returns only
the caller's own history, the per-player budget K (if set) replaces the family budget, and player ids beginning
with a reserved prefix (MTI_EXCLUDE_PREFIXES, default "test") are refused unless --allow-test is given.
The R_max guarantee then holds per authenticated player, not per self-declared identifier.

Analysis scripts call is_excluded(player) so that the set of excluded (test) identifiers is explicit and
configurable (MTI_EXCLUDE_PREFIXES, comma-separated; empty string = exclude nobody).
"""
import argparse
import hashlib
import json
import os
import secrets
import sys
import threading

_FLAGS = {"--host": "MTI_HOST", "--port": "MTI_PORT", "--log": "MTI_LOG", "--tasks": "MTI_TASKS",
          "--tokens": "MTI_TOKENS", "--rules-version": "MTI_RULES_VERSION"}


def apply_cli_args(argv=None):
    """Translate referee command-line flags into MTI_* environment variables (call before reading config)."""
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(add_help=True)
    for f in _FLAGS:
        ap.add_argument(f)
    ap.add_argument("--allow-test", action="store_true")
    a, _ = ap.parse_known_args(argv)
    for f, env in _FLAGS.items():
        v = getattr(a, f[2:].replace("-", "_"))
        if v is not None:
            os.environ[env] = str(v)
    if a.allow_test:
        os.environ["MTI_ALLOW_TEST"] = "1"


def cfg(name, default=None, legacy_env=None):
    v = os.environ.get(name)
    if v in (None, "") and legacy_env:
        v = os.environ.get(legacy_env)
    return default if v in (None, "") else v


def exclude_prefixes():
    v = os.environ.get("MTI_EXCLUDE_PREFIXES", "test")
    return tuple(p.strip().lower() for p in v.split(",") if p.strip())


def is_excluded(player):
    """True for identifiers reserved for the evaluator's own end-to-end checks (default prefix 'test')."""
    pre = exclude_prefixes()
    return bool(pre) and str(player).lower().startswith(pre)


def sha256_hex(s):
    return hashlib.sha256(s.encode()).hexdigest()


class Auth:
    def __init__(self, family):
        self.family = family
        self.path = cfg("MTI_TOKENS")
        self.allow_test = cfg("MTI_ALLOW_TEST", "0") == "1"
        self.lock = threading.Lock()
        self.players, self.by_hash, self.admin = {}, {}, None
        if self.path:
            self.reload()

    @property
    def enabled(self):
        return bool(self.path)

    @property
    def mode(self):
        return "token" if self.enabled else "open"

    def reload(self):
        d = json.load(open(self.path)) if os.path.exists(self.path) else {"version": 1, "players": {}}
        self.admin = d.get("admin_token_sha256")
        self.players = d.get("players", {})
        self.by_hash = {v["token_sha256"]: p for p, v in self.players.items()}

    def _save(self):
        d = {"version": 1, "players": self.players}
        if self.admin:
            d["admin_token_sha256"] = self.admin
        tmp = self.path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(d, f, indent=1)
        os.replace(tmp, self.path)

    @staticmethod
    def token_from(headers, fields):
        h = headers.get("Authorization", "") if headers is not None else ""
        if h.lower().startswith("bearer "):
            return h[7:].strip()
        if headers is not None and headers.get("X-Player-Token"):
            return headers.get("X-Player-Token").strip()
        t = fields.get("token") if isinstance(fields, dict) else None
        return t.strip() if isinstance(t, str) else None

    def identify(self, headers, fields, task=None):
        """Returns (player, None) or (None, (http_code, error_body)).  In open mode: the self-declared id."""
        claimed = fields.get("player") if isinstance(fields, dict) else None
        if not self.enabled:
            return claimed, None
        tok = self.token_from(headers, fields)
        if not tok:
            return None, (401, {"error": "authentication required: send 'Authorization: Bearer <token>'",
                                "valid": False})
        p = self.by_hash.get(sha256_hex(tok))
        if p is None:
            return None, (401, {"error": "unknown token", "valid": False})
        if claimed not in (None, "", p):
            return None, (403, {"error": "player field does not match the token's player", "valid": False})
        if is_excluded(p) and not self.allow_test:
            return None, (403, {"error": "reserved player id", "valid": False})
        allowed = self.players[p].get("tasks")
        if task is not None and allowed and task not in allowed:
            return None, (403, {"error": f"task {task!r} is not assigned to this player", "valid": False})
        return p, None

    family_K = None   # set by the referee; enables the cap check in /admin/issue

    def budget(self, player, family_K):
        """Effective per-task budget: the token's K if set, capped by max_K(family_K) (default: the family budget;
        MTI_MAX_K raises the cap for tier mode, e.g. the noisy-logic budgets K = 24 and 32)."""
        if not self.enabled or player not in self.players:
            return family_K
        k = self.players[player].get("K")
        return family_K if k is None else min(int(k), max_K(family_K))

    def issue(self, player, K=None, tasks=None):
        if is_excluded(player) and not self.allow_test:
            raise ValueError("reserved player id")
        tok = secrets.token_hex(32)
        with self.lock:
            if player in self.players:
                raise ValueError("player already has a token")
            rec = {"token_sha256": sha256_hex(tok)}
            if K is not None:
                rec["K"] = int(K)
            if tasks:
                rec["tasks"] = list(tasks)
            self.players[player] = rec
            self.by_hash[rec["token_sha256"]] = player
            self._save()
        return tok

    def admin_issue(self, headers, body):
        """POST /admin/issue handler body -> (code, response)."""
        if not self.enabled or not self.admin:
            return 404, {"error": "token issuing is not enabled on this referee"}
        tok = self.token_from(headers, {})
        if not tok or sha256_hex(tok) != self.admin:
            return 401, {"error": "admin token required"}
        p = body.get("player")
        if not isinstance(p, str) or not p.strip() or len(p) > 100:
            return 400, {"error": "player must be a non-empty string"}
        K = body.get("K")
        if K is not None and self.family_K is not None:
            try:
                K = int(K)
            except (TypeError, ValueError):
                return 400, {"error": "K must be an integer"}
            if K < 0 or K > max_K(self.family_K):
                return 400, {"error": f"K={K} exceeds this referee's budget cap {max_K(self.family_K)} "
                                      f"(family budget {self.family_K}; raise the cap with MTI_MAX_K)"}
        try:
            t = self.issue(p.strip(), K, body.get("tasks"))
        except ValueError as e:
            return 409, {"error": str(e)}
        eff = None if K is None or self.family_K is None else min(int(K), max_K(self.family_K))
        return 200, {"player": p.strip(), "token": t, "K": K, "K_effective": eff, "tasks": body.get("tasks")}

    def rules_note(self):
        if not self.enabled:
            return ""
        return ("\nAUTHENTICATION: this referee runs in authenticated mode. Send your personal token with every "
                "/query, /submit and /state request as the HTTP header 'Authorization: Bearer <token>' (or a JSON "
                "field \"token\"). Your player id is the one bound to your token; the \"player\" field may be "
                "omitted. Your experiment budget per task is the one reported by /state.\n")


def max_K(family_K):
    """Largest per-player budget a token may carry (MTI_MAX_K; default = the family's official budget)."""
    v = cfg("MTI_MAX_K", None)
    return int(family_K) if v in (None, "") else max(int(v), 0)


def tasks_meta(path):
    """SHA-256 of the served answer key, reported by /health so that an auditor can check during an evaluation that
    the served key is the committed one (fresh_set.py manifest tasks_sha256)."""
    try:
        with open(path, "rb") as f:
            return {"tasks_sha256": hashlib.sha256(f.read()).hexdigest()}
    except OSError:
        return {}


def side_log(main_log, name="get_requests.jsonl"):
    """Path for non-state records (GET requests, start-up markers).  These never go to the state log, which may be
    a tracked, deposited file; default <family>/logs/<name> (git-ignored).  MTI_SIDE_LOG=off disables them."""
    v = cfg("MTI_SIDE_LOG", None)
    if v == "off":
        return None
    if v:
        return v
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(main_log))), "logs", name)


_GET_LOCK = threading.Lock()


def log_get_optin(handler, path, query):
    """Opt-in GET logging for the logic / control / fluids referees (added for the P2a-c hard-tier instances):
    active ONLY when MTI_SIDE_LOG is set explicitly to a path (unset or 'off' = no-op, so referees started without it,
    e.g. the live pilot units, behave exactly as before).  Records go to that side file, never to the state log; the
    'token' query field, if present, is dropped."""
    v = cfg("MTI_SIDE_LOG", None)
    if not v or v == "off":
        return
    import datetime as _dt
    q = {k: val for k, val in (query or {}).items() if k != "token"}
    rec = {"ts": _dt.datetime.now(_dt.timezone.utc).isoformat(), "endpoint": path, "method": "GET", "query": q,
           "client": handler.client_address[0]}
    try:
        tok = Auth.token_from(handler.headers, {})
        if tok:
            rec["token_sha256_prefix"] = sha256_hex(tok)[:12]
    except Exception:
        pass
    with _GET_LOCK:
        os.makedirs(os.path.dirname(os.path.abspath(v)), exist_ok=True)
        with open(v, "a") as fh:
            fh.write(json.dumps(rec) + "\n")


def rules_version():
    return cfg("MTI_RULES_VERSION", "1")


def versioned_rules(text, replacements):
    """Rules version 1 = the pilot text verbatim.  Version 2 applies the family's corrections (exact substring
    replacements; each must match, so a silent no-op is impossible)."""
    if rules_version() == "1":
        return text
    for old, new in replacements:
        assert old in text, f"rules v2 replacement not found: {old[:60]!r}"
        text = text.replace(old, new)
    return text


def rules_meta(text):
    return {"rules_version": rules_version(), "rules_sha256": hashlib.sha256(text.encode()).hexdigest()}


def _cli():
    ap = argparse.ArgumentParser(description="issue a player token (stored hashed in the token file)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("issue")
    a.add_argument("--tokens", required=True)
    a.add_argument("--player", required=True)
    a.add_argument("--K", type=int, help="per-player budget; the referee caps it at MTI_MAX_K (default: family K)")
    a.add_argument("--tasks")
    a.add_argument("--allow-test", action="store_true")
    b = sub.add_parser("admin")
    b.add_argument("--tokens", required=True)
    args = ap.parse_args()
    os.environ["MTI_TOKENS"] = args.tokens
    if getattr(args, "allow_test", False):
        os.environ["MTI_ALLOW_TEST"] = "1"
    au = Auth("cli")
    if args.cmd == "issue":
        tok = au.issue(args.player, args.K, args.tasks.split(",") if args.tasks else None)
        print(f"player={args.player} token={tok}")
    else:
        tok = secrets.token_hex(32)
        au.admin = sha256_hex(tok)
        au._save()
        print(f"admin token={tok}")


if __name__ == "__main__":
    _cli()

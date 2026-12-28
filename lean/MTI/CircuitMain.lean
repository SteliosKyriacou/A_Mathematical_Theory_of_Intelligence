import MTI.Circuit

open MTI.Circuit

/-!
`circuit_eval`: reads lines from stdin, one command per line.

* `TT <n> <out> <TYPE:a:b> ...`   prints the truth table as `2^n` characters `0`/`1`
  (character `r` = output on row `r`, input `i` = bit `i` of `r`), via the verified `output`.
* `EQ <n> <netlist> | <netlist>` with `<netlist> = <out> <TYPE:a:b> ...` prints `1`/`0` from the
  verified exhaustive checker `equiv` (sound and complete by `equiv_iff`).
Gate types: AND OR XOR NAND NOR NOT (NOT uses `a`; `b` is ignored but must be present).
Malformed lines print `ERR`.
-/

def parseType : String → Option GateType
  | "AND" => some .and
  | "OR" => some .or
  | "XOR" => some .xor
  | "NAND" => some .nand
  | "NOR" => some .nor
  | "NOT" => some .not
  | _ => none

def parseGate (s : String) : Option Gate :=
  match s.splitOn ":" with
  | [t, a, b] => do
      let ty ← parseType t
      let a ← a.toNat?
      let b ← b.toNat?
      pure ⟨ty, a, b⟩
  | _ => none

def parseNetlist (ws : List String) : Option Netlist :=
  match ws with
  | o :: gs => do
      let out ← o.toNat?
      let gates ← gs.mapM parseGate
      pure ⟨gates, out⟩
  | [] => none

def bits (l : List Bool) : String := String.ofList (l.map fun b => if b then '1' else '0')

def handle (line : String) : String :=
  let ws := (line.trimAscii.toString.splitOn " ").filter (· ≠ "")
  match ws with
  | "TT" :: n :: rest =>
      match n.toNat?, parseNetlist rest with
      | some n, some c => bits (truthTable n c)
      | _, _ => "ERR"
  | "EQ" :: n :: rest =>
      let parts := rest.splitOn "|"
      match n.toNat?, parts with
      | some n, [p1, p2] =>
          match parseNetlist p1, parseNetlist p2 with
          | some c1, some c2 => if equiv n c1 c2 then "1" else "0"
          | _, _ => "ERR"
      | _, _ => "ERR"
  | _ => "ERR"

partial def loop (stdin : IO.FS.Stream) (stdout : IO.FS.Stream) : IO Unit := do
  let line ← stdin.getLine
  if line.isEmpty then return
  stdout.putStrLn (handle line)
  loop stdin stdout

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)

import MTI.Wordle

open MTI.Wordle

/-- Reads lines `guess answer` from stdin, prints the G/Y/B feedback string per line
(or `ERR` for malformed lines). -/
partial def loop (stdin : IO.FS.Stream) (stdout : IO.FS.Stream) : IO Unit := do
  let line ← stdin.getLine
  if line.isEmpty then return
  let ws := (line.trimAscii.toString.splitOn " ").filter (· ≠ "")
  match ws with
  | g :: a :: _ =>
    match ofString? 5 g, ofString? 5 a with
    | some gw, some aw => stdout.putStrLn (feedbackString gw aw)
    | _, _ => stdout.putStrLn "ERR"
  | _ => stdout.putStrLn "ERR"
  loop stdin stdout

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)

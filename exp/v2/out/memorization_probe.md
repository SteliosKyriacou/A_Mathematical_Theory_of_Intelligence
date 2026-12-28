# Memorization probe (fresh Claude instances, no tools, answers from memory only)

Protocol: two fresh subagent instances, told to use no tools and recall NYT Wordle answers given
(contest number, date); forced best guess + confidence 0-100. Run 2026-12-27.

## Old set (40 contests from the g01..g40 games, 2022)
Exact recall: 6/40 = 15% (comma, frame, mount, shame, solar, tangy).
Chance under uniform 2315 prior: 40/2315 ≈ 0.017 expected hits.
Additionally 6 wrong-day answers were other words of the same 40-word set (libel@513, story@319,
doubt@466, other@246, exist@502, aloud@518) -> the model has partial memory of the 2022 answer
sequence (it reported reconstructing order from anchors: #196 on 2022-01-01, #259 CLOTH, #317 LARVA).
Interpretation under T1: with a date cue, memory supplies >= log2(0.15*2315) ≈ 8.4 bits of
out-of-game information about the answer. In the games no date/contest was given, so this cue was
unavailable; observed first-guess hits in the 40 games: 0/40.

## Recent set (contests #1987..#2016, 2026-11-27..2026-12-26)
Exact recall: 0/30; none of the 30 guesses is any answer of the set. Instance stated its memory of
actual answers stops ~2024-early 2025 (all confidences = 1).

Raw answers: delegation transcripts deleg_16ac1189 task-0 / task-1 (copied below by orchestrator).
Old: 498 FLOOR 209 TANGY 247 THORN 486 STING 355 FLOOD 513 LIBEL 317 LARVA 222 MOUNT 283 HARRY 423 SMEAR 497 UNSET 483 SCORN 540 SNARL 382 EGRET 460 LOFTY 407 TRYST 319 STORY 453 GULLY 475 LIEGE 472 SOOTH 273 RENEW 211 SOLAR 466 DOUBT 291 COMMA 259 CLOTH 418 COYLY 452 CHARM 254 RUPEE 314 HASTY 519 PHOTO 234 FRAME 553 GLYPH 246 OTHER 300 SHAME 502 EXIST 402 FLOCK 518 ALOUD 388 FLACK 358 PIETY 327 BUTCH
Recent (1987..2016): slate brine clove frown guild plumb shard tweak mound crisp flint badge quota party grove spicy latch ember dwell knack prism torch vapor blaze solar frost carol merry gifts cheer

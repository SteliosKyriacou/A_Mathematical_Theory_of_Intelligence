# Humans (WordleBot) vs LLM on the same 40 Wordle answers

## all40 (40 words; median WordleBot plays per word 93379)

| group | games | s1 | s2 | s3 | s4 | s5 | s6 | mean guesses | Gamma_1 = log2(s2/s0) | Gamma_2 |
|---|---|---|---|---|---|---|---|---|---|---|
| humans (WordleBot day-mean) | – | 0.0033 | 0.0630 | 0.3731 | 0.7268 | 0.9152 | 0.9813 | 3.937 | 7.19 | 9.75 |
| LLM wave1 | 40 | 0.000 | 0.050 | 0.600 | 0.975 | 1.000 | 1.000 | 3.375 | 6.85 | 10.44 |
| LLM O | 40 | 0.000 | 0.050 | 0.450 | 0.825 | 1.000 | 1.000 | 3.675 | 6.85 | 10.02 |

* LLM wave1 − humans, mean guesses per word: -0.562 [-0.714, -0.402] (instance-cluster bootstrap); words LLM better/worse: 33/7

* LLM O − humans, mean guesses per word: -0.262 [-0.428, -0.097] (instance-cluster bootstrap); words LLM better/worse: 27/13

## post_launch (29 words; median WordleBot plays per word 116947)

| group | games | s1 | s2 | s3 | s4 | s5 | s6 | mean guesses | Gamma_1 = log2(s2/s0) | Gamma_2 |
|---|---|---|---|---|---|---|---|---|---|---|
| humans (WordleBot day-mean) | – | 0.0035 | 0.0657 | 0.3493 | 0.6996 | 0.9033 | 0.9775 | 4.001 | 7.25 | 9.66 |
| LLM wave1 | 29 | 0.000 | 0.034 | 0.517 | 0.966 | 1.000 | 1.000 | 3.483 | 6.32 | 10.23 |
| LLM O | 29 | 0.000 | 0.034 | 0.379 | 0.828 | 1.000 | 1.000 | 3.759 | 6.32 | 9.78 |

* LLM wave1 − humans, mean guesses per word: -0.518 [-0.689, -0.345] (instance-cluster bootstrap); words LLM better/worse: 23/6

* LLM O − humans, mean guesses per word: -0.242 [-0.443, -0.107] (instance-cluster bootstrap); words LLM better/worse: 19/10


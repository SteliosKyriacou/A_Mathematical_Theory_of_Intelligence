# Data sources

All downloads made 2026-12-27 (PST). Raw files are in `data/raw/`; hashes are also in `data/SOURCES.sha256` (checked by `run_all.sh`).

| file | source URL | sha256 | notes |
|---|---|---|---|
| raw/answers_cfreshman.txt | https://gist.githubusercontent.com/cfreshman/a03ef2cba789d8cf00c08f767e0fad7b/raw/wordle-answers-alphabetical.txt | 5209b35f823f8b80f0404f863bd80df06d6a966c6eb1016d69f38badc6eed5d0 | original NYT/Wardle answer list, 2315 words (no trailing newline) |
| raw/allowed_cfreshman.txt | https://gist.githubusercontent.com/cfreshman/cdcdf777450c5b5301e439061d29694c/raw/wordle-allowed-guesses.txt | 99be2e38dadf3e26952af7cb4d963f65b632d5de91aa99e5ce308e4dc9617b65 | 10657 extra allowed guesses (disjoint from answers) |
| raw/mcm_bowenXuu.xlsx | https://github.com/bowenXuu/2023_MCM-ICM_Thesis/raw/master/problem/Problem_C_Data_Wordle.xlsx | 9294c0f57f23ae832d459e4e33584f7006f88f3b1d8e70599d7abc69ddb2b7ae | **primary** copy of COMAP 2023 MCM Problem C data. Original layout (empty col A, data B–M); contains the known misspellings (`rprobe`, `naïve`, `clen`, `tash`, `marxh`, `favor `) => word column unmodified. One extra analyst-added column P ("frequency") is ignored. |
| raw/mcm_donaldlin30.xlsx | https://github.com/donaldlin30/Wordle-Predictor/raw/main/Problem_C_Data_Wordle.xlsx | 05102caf35b35a5bea54cd6c7b78960acc6b3cfd36e1924d9fa6d545e7a95068 | cross-check mirror. Identical to primary in all 359×12 numeric/text cells except 2 rows where `rprobe`→`probe`, `naïve`→`naive` were already hand-fixed. |
| raw/wordle_today_2022.html | https://wordle.today/answers/2022 | 02a66666979d9744a4d681c9b241e4695cf83ffbed72bbc3deb747af9c80722d | independent archive of 2022 answers by puzzle number (365 entries parsed); used only to validate the MCM word labels |
| raw/fiveforks.html | https://www.fiveforks.com/wordle/ | 7f8ee9979bf8eaf08efdc35681ec07388b8c85b37446d449a5062137f9d9311e | second independent answer archive (used to confirm the one relabelling) |

The official COMAP zip (`2023_MCM_Problem_C_Data.zip`, https://www.comap.org/membership/member-resources/item/predicting-wordle-results) is behind a member login and was not downloaded; a third party reports its sha256 as `4003df562d56030176cc2610e54a07c49c9fdfa9418b0abc0dfd6d14c01f21e1` (not verified here). COMAP describes the data as mined from results posted on Twitter, 7 Jan–31 Dec 2022, percentages rounded to integers.

Derived files: `answers.txt` (2315, sha256 f40e4797…), `allowed.txt` (12972 = answers ∪ extra, sorted, sha256 feacc549…), `human_mcm_raw.csv` (primary xlsx as CSV), `human_mcm.csv` (cleaned, 358 rows, sha256 52c5c12d…), `fb_vectors.txt` (sha256 ce40a11f…).

# Experiment 3: tie-rate dial

## MATH main (417 mixed pools), GPT Luna's answers

### GPT Luna (417 problems, 5 calls); random-ballot q = 0.3759, distinct value = 0.2262

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.8758 | 34.9 | 31.8 | 24.3 | 25.6 | 39.2 | 34.5 |
| 3 | 0.8695 | 35.0 | 32.2 | 24.5 | 25.9 | 39.3 | 34.6 |
| 5 | 0.859 | 34.8 | 31.8 | 24.5 | 25.9 | 38.9 | 34.1 |
| 11 | 0.8532 | 34.6 | 31.4 | 24.5 | 25.8 | 38.7 | 33.3 |
| 101 | 0.8331 | 34.2 | 30.7 | 24.5 | 25.6 | 37.9 | 31.9 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -0.9, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 1.0, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0061, 0.0037], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

### GPT Terra (417 problems, 5 calls); random-ballot q = 0.3759, distinct value = 0.2262

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.6719 | 54.0 | 62.1 | 46.6 | 58.2 | 58.7 | 64.1 |
| 3 | 0.6719 | 54.0 | 62.1 | 46.6 | 58.2 | 58.7 | 64.1 |
| 5 | 0.6715 | 53.9 | 62.1 | 46.6 | 58.2 | 58.6 | 64.1 |
| 11 | 0.671 | 53.9 | 62.1 | 46.6 | 58.2 | 58.6 | 64.1 |
| 101 | 0.5813 | 53.1 | 60.4 | 46.9 | 57.9 | 56.4 | 61.3 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": 0.8947, "P4a refuted": true, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 1.0, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0079, 0.0057], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`
## MATH main, 100 pools with a second batch of five GPT Luna calls

### GPT Luna, 10 calls (100 problems, 10 calls); random-ballot q = 0.3291, distinct value = 0.1871

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.899 | 29.6 | 27.7 | 19.8 | 23.1 | 34.7 | 29.0 |
| 3 | 0.898 | 29.6 | 27.7 | 19.7 | 23.1 | 34.8 | 29.0 |
| 5 | 0.896 | 29.6 | 27.7 | 19.7 | 23.1 | 34.8 | 29.0 |
| 11 | 0.89 | 29.5 | 27.2 | 19.8 | 23.0 | 34.4 | 28.0 |
| 101 | 0.859 | 29.0 | 25.2 | 19.9 | 22.1 | 33.6 | 26.0 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -0.6, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.4, "P4b expected sign": 1, "P4b refuted": true, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0201, 0.0114], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`
## Multiplication, Gemini's answers

### Gemini (66 problems, 5 calls); random-ballot q = 0.3596, distinct value = 0.1744

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.897 | 46.8 | 77.2 | 28.3 | 66.1 | 60.9 | 83.3 |
| 3 | 0.897 | 46.8 | 77.2 | 28.3 | 66.1 | 60.9 | 83.3 |
| 5 | 0.897 | 46.8 | 77.2 | 28.3 | 66.1 | 60.9 | 83.3 |
| 11 | 0.897 | 46.8 | 77.2 | 28.3 | 66.1 | 60.9 | 83.3 |
| 101 | 0.897 | 46.5 | 75.8 | 28.2 | 65.3 | 60.6 | 81.8 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": null, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": null, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0113, 0.0064], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

### GPT Luna (66 problems, 5 calls); random-ballot q = 0.3596, distinct value = 0.1744

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.7939 | 32.8 | 30.9 | 21.3 | 24.0 | 37.7 | 31.8 |
| 3 | 0.7939 | 32.8 | 30.9 | 21.3 | 24.0 | 37.7 | 31.8 |
| 5 | 0.7939 | 32.8 | 31.0 | 21.3 | 24.3 | 37.7 | 31.8 |
| 11 | 0.7909 | 32.8 | 31.0 | 21.3 | 24.3 | 37.7 | 31.8 |
| 101 | 0.7515 | 31.3 | 26.8 | 20.9 | 22.9 | 36.5 | 27.3 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -0.2294, "P4a refuted": true, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.6882, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0272, 0.0098], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

### Jev (66 problems, 5 calls); random-ballot q = 0.3596, distinct value = 0.1744

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.9636 | 40.2 | 41.3 | 21.8 | 23.3 | 51.7 | 52.3 |
| 3 | 0.9061 | 45.3 | 45.9 | 26.2 | 27.8 | 56.7 | 55.3 |
| 5 | 0.8515 | 46.8 | 48.5 | 29.7 | 31.9 | 55.8 | 59.1 |
| 11 | 0.7182 | 44.3 | 42.0 | 31.8 | 33.6 | 51.7 | 50.8 |
| 101 | 0.3485 | 33.5 | 33.6 | 30.0 | 32.6 | 35.4 | 34.8 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": 0.3, "P4a refuted": true, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.9, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0397, 0.0112], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`
## Multiplication, GPT Luna's answers (128 per problem)

### GPT Luna (27 problems, 5 calls); random-ballot q = 0.3264, distinct value = 0.0962

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.9111 | 34.0 | 35.9 | 15.3 | 19.1 | 40.4 | 40.7 |
| 3 | 0.9111 | 34.0 | 35.9 | 15.3 | 19.1 | 40.4 | 40.7 |
| 5 | 0.9111 | 34.1 | 36.4 | 15.4 | 20.1 | 40.4 | 40.7 |
| 11 | 0.9111 | 34.1 | 36.4 | 15.4 | 20.1 | 40.4 | 40.7 |
| 101 | 0.8741 | 33.1 | 33.1 | 15.1 | 18.9 | 38.9 | 37.0 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": 0.7454, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.7454, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0226, 0.0089], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

### Jev (27 problems, 1 calls); random-ballot q = 0.3264, distinct value = 0.0962

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 1.0 | 35.8 | 35.8 | 12.6 | 12.6 | 46.3 | 46.3 |
| 3 | 0.9259 | 38.1 | 38.1 | 18.6 | 18.6 | 48.1 | 48.1 |
| 5 | 0.8519 | 45.8 | 45.8 | 24.6 | 24.6 | 53.7 | 53.7 |
| 11 | 0.8519 | 47.4 | 47.4 | 25.9 | 25.9 | 55.6 | 55.6 |
| 101 | 0.5926 | 44.7 | 44.7 | 37.5 | 37.5 | 48.1 | 48.1 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -0.6669, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.6669, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0, 0.0], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`
## Trivia, GPT Luna's answers

### GPT Luna (52 problems, 5 calls); random-ballot q = 0.2641, distinct value = 0.1646

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.9692 | 27.5 | 27.3 | 17.8 | 18.3 | 37.7 | 35.6 |
| 3 | 0.9577 | 26.3 | 25.1 | 17.5 | 17.4 | 35.2 | 31.7 |
| 5 | 0.8615 | 24.4 | 27.2 | 17.1 | 20.2 | 31.7 | 35.6 |
| 11 | 0.7462 | 23.1 | 20.1 | 16.6 | 16.2 | 29.2 | 24.0 |
| 101 | 0.4231 | 16.7 | 14.0 | 14.9 | 14.1 | 18.5 | 13.5 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -0.9, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 1.0, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0582, 0.0391], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

### Jev (52 problems, 1 calls); random-ballot q = 0.2641, distinct value = 0.1646

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.9038 | 21.9 | 21.9 | 14.5 | 14.5 | 29.8 | 29.8 |
| 3 | 1.0 | 27.0 | 27.0 | 16.9 | 16.9 | 37.5 | 37.5 |
| 5 | 0.9038 | 25.3 | 25.3 | 16.5 | 16.5 | 31.7 | 31.7 |
| 11 | 0.6154 | 15.9 | 15.9 | 13.2 | 13.2 | 20.2 | 20.2 |
| 101 | 0.1731 | 15.2 | 15.2 | 13.9 | 13.9 | 15.4 | 15.4 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -0.9747, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.9747, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0, 0.0], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`
## MATH pilot (60 MATH-500 problems), GPT Luna's answers

### GPT Luna (26 problems, 5 calls); random-ballot q = 0.3528, distinct value = 0.2314

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.8154 | 39.6 | 43.0 | 29.7 | 35.9 | 38.9 | 46.2 |
| 3 | 0.8154 | 39.6 | 43.0 | 29.9 | 35.9 | 38.9 | 46.2 |
| 5 | 0.8154 | 39.6 | 43.0 | 29.9 | 35.9 | 38.9 | 46.2 |
| 11 | 0.8077 | 38.9 | 42.7 | 29.7 | 35.1 | 38.1 | 46.2 |
| 101 | 0.8 | 38.6 | 42.7 | 29.7 | 35.1 | 37.3 | 46.2 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": 0.9177, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": 0.9177, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0068, 0.0073], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

### GPT Terra (26 problems, 5 calls); random-ballot q = 0.3528, distinct value = 0.2314

| Levels | one-call tie share | A_1 drawn | A_K drawn | A_1 distinct | A_K distinct | A_1 mode | A_K mode |
|---|---|---|---|---|---|---|---|
| 2 | 0.5692 | 60.3 | 67.0 | 57.1 | 64.6 | 59.2 | 66.7 |
| 3 | 0.5692 | 60.3 | 67.0 | 57.1 | 64.6 | 59.2 | 66.7 |
| 5 | 0.5692 | 60.3 | 67.0 | 57.1 | 64.6 | 59.2 | 66.7 |
| 11 | 0.5692 | 60.3 | 67.0 | 57.1 | 64.6 | 59.2 | 66.7 |
| 101 | 0.5385 | 63.1 | 73.1 | 57.9 | 70.9 | 64.5 | 75.0 |

P4: `{"P4a spearman(tie share, |A_1 drawn - q|)": -1.0, "P4a refuted": false, "P4b spearman(tie share, A_1 drawn - A_1 distinct)": -1.0, "P4b expected sign": 1, "P4b refuted": false, "P4c range of A_K - A_1 across L, drawn vs distinct": [0.0335, 0.0549], "P4c refuted": false, "note": "Checks need K > 1 for P4c and at least three levels; cells under 30 problems are reported, not judged."}`

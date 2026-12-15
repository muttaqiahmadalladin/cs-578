# Video script: Does Asking the Judge Again Always Help?

Five-minute pitch for CS 578, spoken over the deck `slides/talk/578ppt_v3.pptx` (8 slides).
604 spoken words, about 4:39 at 130 words a minute. The hard limit is 5:00.

- **Visuals:** the eight slides exactly as they are, full frame, one after another. Nothing is
  redrawn. The only thing added is a highlighter.
- **Voice:** ours, recorded by us. No synthetic voice. Each line below is one breath. Record
  line by line so the video can be timed to the recording.
- **Faces:** a small round camera inset of the current speaker, bottom right, above the page
  number. Nothing on any slide sits there.
- **Numbers:** every number below is on the slide and in a results file. The table at the end
  says which file. They were checked on 15 December.
- **Speaker notes:** each slide's notes in the deck hold the same words as its lines below.
- **Rebuilding the deck:** `python slides/talk/make_v3.py` builds v3 from v2 and prints every
  shape's box.

## The story in four sentences

1. Does asking the judge more often always help? No.
2. A tie between answers is a hidden majority vote, and more calls remove it.
3. What decides the result is how good the judge is. On the same 417 MATH problems, five calls
   cost a judge close to guessing 3.5 points and gained a decent judge 7.3.
4. So check that your judge beats a plain majority vote before you pay for more calls.

## For the agent that builds the video

- Use each slide as a still background (export the deck to one image per slide at 1920×1080).
  Cross-fade 0.3 s between slides.
- **Highlighter:** a translucent yellow marker (`#FFE14D`, 35% opacity, rounded ends) that is
  drawn on with a left-to-right stroke over 0.4 s when its line starts, and fades out over 0.3 s
  when the next cue starts. Only one highlight is on screen at a time unless a cue says "keep".
- Two highlighter shapes are used:
  - **box**: a filled rounded rectangle over a block of text, a card or a chart mark;
  - **underline**: a thick stroke under one number or phrase.
- Each cue names the thing to highlight and gives its box as fractions of the slide,
  `(left, top, right, bottom)` with the origin at the top left. Text and card boxes are the
  shapes' own boxes in v3, printed by `make_v3.py`. A text box is as wide as its frame, so trim
  the right edge to the end of the words. Boxes inside the two charts (slides 5 and 6) were
  measured on the 1920×1080 render from PowerPoint.
- Time each cue to the start of its spoken line in our recording, not to the times below. The
  times are targets for us when we rehearse.

## Who says what

Three speakers, one hand-over each. Swap names freely. The words do not depend on who speaks,
except the introduction on slide 1.

| Slides | Speaker | Words | Time |
|---|---|---|---|
| 1 to 3 | Nalin | 214 | 1:39 |
| 4 to 5 | Sai Dhanush | 197 | 1:31 |
| 6 to 8 | Muttaqi | 193 | 1:29 |

---

## Slide 1: Does Asking the Judge Again Always Help? (0:00 to 0:22)

| # | Say | Highlighter |
|---|---|---|
| 1.1 | Many AI systems check their own answers with a second model, a judge. | none |
| 1.2 | A common belief is that asking the judge more times can only help. | none |
| 1.3 | We asked if that is always true. It is not. | underline the title `(0.07, 0.22, 0.74, 0.42)` |
| 1.4 | I'm Nalin, and this is work with Muttaqi and Sai Dhanush. | underline the three names `(0.07, 0.63, 0.47, 0.66)` |

## Slide 2: What is Best-of-N? (0:22 to 0:56)

| # | Say | Highlighter |
|---|---|---|
| 2.1 | First, what is Best-of-N? We ask a model the same question N times. | underline "4,836 × 2,917" `(0.13, 0.29, 0.27, 0.33)` |
| 2.2 | A judge scores every answer from 0 to 100, and we keep the top score. | sweep an underline across the four "Judge score" lines `(0.08, 0.46, 0.92, 0.49)` |
| 2.3 | Here the right answer appears twice with 82, | box card 1 `(0.067, 0.356, 0.274, 0.569)` and card 4 `(0.726, 0.356, 0.933, 0.569)`, both kept |
| 2.4 | but a near miss gets 91, so the wrong answer wins. | box card 2 `(0.286, 0.356, 0.494, 0.569)` |
| 2.5 | So a judge can be wrong. The natural fix is to ask it again and average the scores. | underline the sentence under the cards `(0.067, 0.595, 0.77, 0.648)` |
| 2.6 | Our question is whether that fix always works. | box "Our question: does asking the judge more times always help?" `(0.086, 0.673, 0.80, 0.740)` |

## Slide 3: What if two answers get the same score? (0:56 to 1:39)

| # | Say | Highlighter |
|---|---|---|
| 3.1 | Here is why it may not. Take ten samples of one question. | underline the line above the circles `(0.067, 0.264, 0.68, 0.317)` |
| 3.2 | Nine give the right answer | box the nine black circles `(0.067, 0.333, 0.608, 0.421)` |
| 3.3 | and one gives a wrong answer. | box the gold circle and its label `(0.654, 0.333, 0.84, 0.481)` |
| 3.4 | The judge scores both answers 90. That is a tie. | sweep an underline across all ten circles `(0.067, 0.333, 0.703, 0.421)` |
| 3.5 | If we break it by drawing one of the ten tied samples, we are right nine times in ten. | box the left card `(0.067, 0.531, 0.490, 0.791)` |
| 3.6 | So the tie is a hidden majority vote. | underline the subtitle `(0.067, 0.179, 0.51, 0.231)` |
| 3.7 | Now ask the judge again until one answer wins. Each answer gets one chance, and the vote is gone. | box the right card `(0.510, 0.531, 0.933, 0.791)` |
| 3.8 | The judge must now pick right more than nine times in ten to do better. | underline "The judge must beat 9 in 10" `(0.529, 0.604, 0.89, 0.671)` |

## Slide 4: Does asking five times help? (1:39 to 2:25)

*Hand over to Sai Dhanush.*

| # | Say | Highlighter |
|---|---|---|
| 4.1 | We tested this on 417 problems from the MATH benchmark, with 64 answers to each. | underline the first sentence of the footnote `(0.067, 0.727, 0.52, 0.767)` |
| 4.2 | We kept the answers fixed and compared one judge call with five. | none |
| 4.3 | With GPT Luna as the judge, accuracy fell by three and a half points, from 34.2 percent to 30.7. | box "−3.5 points" `(0.067, 0.256, 0.29, 0.403)`, then underline the line under it `(0.067, 0.456, 0.39, 0.503)` |
| 4.4 | With GPT Terra, a better judge, the same five calls added 7.3 points. | box "+7.3 points" `(0.498, 0.256, 0.72, 0.403)` |
| 4.5 | To be honest about it: Luna is close to guessing here. | underline "The judge that lost is close to guessing." `(0.086, 0.567, 0.44, 0.615)` |
| 4.6 | It puts a right answer above a wrong one 52 percent of the time, and a coin flip gets 50. | underline the rest of that line `(0.44, 0.567, 0.926, 0.615)` |
| 4.7 | A plain majority vote, with no judge, gets 43.9 percent. | underline the last sentence of the note `(0.32, 0.615, 0.86, 0.665)` |

## Slide 5: Which judges gain from more calls? (2:25 to 3:10)

| # | Say | Highlighter |
|---|---|---|
| 5.1 | Here are all our full judge tests on one chart. | none |
| 5.2 | Left to right is how well the judge ranks answers. | underline the label under the chart `(0.13, 0.775, 0.535, 0.805)` |
| 5.3 | Up and down is what five calls did to accuracy. | box the label on the left edge of the chart `(0.068, 0.33, 0.088, 0.72)` |
| 5.4 | On the left, the judge that is close to guessing loses. | box the black "GPT Luna" point `(0.133, 0.595, 0.215, 0.64)`, then box "Close to guessing: loses" `(0.679, 0.264, 0.934, 0.345)` |
| 5.5 | In the middle, decent judges gain the most. | box "GPT Terra" `(0.35, 0.52, 0.44, 0.57)` and "Gemini" `(0.31, 0.35, 0.38, 0.455)`, both kept |
| 5.6 | They have many ties to break and the skill to break them. | box "Decent: gains most" and its text `(0.679, 0.393, 0.934, 0.505)` |
| 5.7 | On the right, judges that think a little are almost perfect. | box the two points on the right `(0.465, 0.515, 0.615, 0.595)` |
| 5.8 | They rarely tie, so they gain only a few points. | box "Very strong: gains a little" and its text `(0.679, 0.549, 0.934, 0.63)` |
| 5.9 | One judge, Jev, ranks decently and gains nothing. | box the "Jev" point `(0.315, 0.56, 0.362, 0.63)` |
| 5.10 | So ranking skill alone does not decide it. | underline the italic note `(0.679, 0.680, 0.934, 0.805)` |

## Slide 6: Why would asking more hurt? (3:10 to 3:42)

*Hand over to Muttaqi.*

| # | Say | Highlighter |
|---|---|---|
| 6.1 | So why does asking more hurt a weak judge? | none |
| 6.2 | More calls break ties. | underline the subtitle `(0.067, 0.179, 0.62, 0.231)` |
| 6.3 | With one call, Luna's top score was tied on 83 percent of problems. | box Luna's black bar `(0.14, 0.36, 0.19, 0.755)` |
| 6.4 | With five calls, 41 percent. | box Luna's sand bar `(0.19, 0.54, 0.235, 0.755)` |
| 6.5 | Every broken tie removes some of the hidden vote. | box "The vote goes with them" `(0.656, 0.440, 0.934, 0.480)` |
| 6.6 | For Luna the vote added 9.7 points with one call and 5.1 with five. | underline the text under it `(0.656, 0.485, 0.934, 0.555)` |
| 6.7 | A judge close to guessing cannot make up what the vote gave. | box "A weak judge cannot replace it" and its text `(0.656, 0.616, 0.934, 0.73)` |
| 6.8 | A good judge can. | box the four small bars on the right `(0.38, 0.655, 0.60, 0.755)` |

## Slide 7: What can we not claim? (3:42 to 4:06)

| # | Say | Highlighter |
|---|---|---|
| 7.1 | What can we not claim? | none |
| 7.2 | The loss we measured is for a judge close to guessing, and that judge rated its own answers. | box bullet 1 `(0.086, 0.264, 0.77, 0.316)` |
| 7.3 | We proved that a judge can rank better and still pick worse, but only in a model with two answers. | box bullet 2, first line `(0.086, 0.352, 0.90, 0.404)` |
| 7.4 | We have not seen that clearly in real data. | box bullet 2, second line `(0.086, 0.404, 0.27, 0.456)` |

## Slide 8: What should you do? (4:06 to 4:39)

| # | Say | Highlighter |
|---|---|---|
| 8.1 | So what should you do? | none |
| 8.2 | One. Record how often your top score is tied, and how you break ties. | box step 1 `(0.086, 0.264, 0.72, 0.316)` |
| 8.3 | Two. On a small labelled set, compare one judge call with a majority vote. | box step 2 `(0.086, 0.352, 0.76, 0.404)` |
| 8.4 | Three. If the judge does not beat the vote, use the vote. | box step 3 `(0.086, 0.440, 0.58, 0.492)` |
| 8.5 | Four. If it does, spend the extra calls on the tied answers. | box step 4 `(0.086, 0.528, 0.61, 0.579)` |
| 8.6 | More checking pays only if the judge beats the vote it destroys. | underline the subtitle `(0.067, 0.179, 0.77, 0.231)` |
| 8.7 | Thank you. | underline "Thank you. Questions?" `(0.067, 0.807, 0.25, 0.846)` |

---

## Memorising it

One sentence per slide carries the argument. If you lose your place, say that sentence and move on.

| Slide | The one sentence |
|---|---|
| 1 | Asking the judge more times does not always help. |
| 2 | Best-of-N keeps the answer the judge scores highest, and the judge can be wrong. |
| 3 | A tie between answers is a hidden majority vote. |
| 4 | Five calls cost the judge close to guessing 3.5 points and gained the decent judge 7.3. |
| 5 | The judge close to guessing loses, and better judges gain. |
| 6 | More calls break ties, and the vote goes with them. |
| 7 | The loss we measured is for a judge close to guessing. |
| 8 | Check that your judge beats a majority vote before paying for more calls. |

## If we run long or short

- **Long:** drop lines 5.9 and 5.10 together (Jev, 15 words, 7 seconds). Next drop line 4.2
  (11 words, 5 seconds). Do not drop 4.5, 4.6 or slide 7. They are the honest part.
- **Short:** after 5.5 add "Gemini gained 29 points on multiplication." After 6.8 add "Terra
  ends at 60.4 percent, well above the vote's 43.9."

## If someone asks during questions

`EXPLAINER_SCRIPT.md` in the repo root has a short answer, with its source file, for each
question we expect, including the hard ones.

## Where the spoken numbers come from

`judge_map.json` is `results/kaxis/judge_map.json`, written by `python -m experiments.kaxis.judge_map`.
The README table "Judges on the 417 mixed pools" gives the same Luna and
Terra numbers for MATH.

| Line | Numbers | Source |
|---|---|---|
| 2.3, 2.4 | 82, 91 | made-up example on the slide, not a result |
| 3.2 to 3.8 | ten samples, nine right, one wrong, score 90, 9 in 10 | the paper's running example, not a result |
| 4.1 | 417 problems, 64 answers each | `results/math_main_pools.json`, README section "MATH: answer pools" |
| 4.3 | −3.49 (said "three and a half"), 34.20 → 30.72 | `judge_map.json`, `math_main`, GPT Luna, `draw one`, `draw all`, `change draw` |
| 4.4 | +7.33 (on the slide also 53.09 → 60.42) | `judge_map.json`, `math_main`, GPT Terra |
| 4.6 | AUROC 0.520 for Luna with one call (said "52 percent of the time", ties count half) | `judge_map.json`, `AUROC one` |
| 4.7, slide 6 | plurality 43.88 | `judge_map.json`, `plurality` |
| slide 5, chart | AUROC and change for seven judge-and-task pairs, with 95% intervals | `judge_map.json`, `AUROC one`, `change draw` (MATH: 417 mixed pools; multiplication: the 66 mixed pools of Gemini's answers) |
| slide 5, panel | Terra +7.3, Gemini +29.3 (+29.29), Luna −3.5 | same |
| 6.3, 6.4 | 83.3% → 40.8% of problems with a tie at the top | `judge_map.json`, `top tie one`, `top tie all` |
| slide 6, chart | 58.1 → 20.1, 13.5 → 3.8, 8.7 → 3.8 | same, GPT Terra, Terra effort low, Sol effort low |
| 6.6 | vote 9.69 → 5.10 points | `judge_map.json`, `vote one`, `vote all` (draw rule minus distinct-answer rule) |
| slide 6, panel | Luna ends at 30.7% | `judge_map.json`, `draw all` |
| slide 7, bullet 3 | Luna on multiplication −4.52, interval [−11.30, 2.78] | `judge_map.json`, `mul_gemini`, GPT Luna |

"Thinking" on slides 5 and 6 means the judge ran with reasoning effort low. GPT Luna and GPT Terra
without the word ran with no reasoning. "Terra, thinking" and "Sol, thinking" were added after
the main analysis, under their own addendum in `data/math/ANALYSIS_PLAN.md`.

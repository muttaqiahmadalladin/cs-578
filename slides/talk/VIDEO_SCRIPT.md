# Video script: When Does More Sampling Hurt?

Five-minute pitch for CS 578, spoken over the submitted deck `slides/talk/578ppt_v2.pptx`
(7 slides, unchanged). 626 spoken words, about 4:48 at 130 words a minute; hard limit 5:00.

- **Visuals:** the seven slides exactly as they are, full frame, one after another. Nothing is
  redrawn. The only thing added is a highlighter.
- **Voice:** ours, recorded by us. No synthetic voice. Each line below is one breath; record
  line by line so the video can be timed to the recording.
- **Faces:** a small round camera inset of the current speaker, bottom right, above the page
  number. Nothing on any slide sits there.
- **Numbers:** every number below is on the slide or in `results/` and was checked against the
  saved results on 10 December.

## For the agent that builds the video

- Use each slide as a still background (export the deck to one image per slide at 1920×1080).
  Cross-fade 0.3 s between slides.
- **Highlighter:** a translucent yellow marker (`#FFE14D`, 35% opacity, rounded ends) that is
  drawn on with a left-to-right stroke over 0.4 s when its line starts, and fades out over 0.3 s
  when the next cue starts. Only one highlight is on screen at a time unless a cue says "keep".
- Three highlighter shapes are used:
  - **box**: a filled rounded rectangle over a block of text or a card;
  - **underline**: a thick stroke under one number or phrase;
  - **trace**: a stroke that follows a curve on a chart from left to right, taking the length of
    the line being spoken.
- Each cue names the thing to highlight and gives an approximate box as fractions of the slide,
  `(left, top, right, bottom)` with the origin at the top left. The boxes were read off a
  small render, so snap each one to the real shape or text frame in the deck.
- Time each cue to the start of its spoken line in our recording, not to the times below. The
  times are targets for us when we rehearse.

## Who says what

Three speakers, one hand-over each. Swap names freely; the words do not depend on who speaks,
except the introduction on slide 1.

| Slides | Speaker | Time |
|---|---|---|
| 1 to 3 | Nalin | 2:00 |
| 4 to 5 | Sai Dhanush | 1:15 |
| 6 to 7 | Muttaqi | 1:30 |

---

## Slide 1: When Does More Sampling Hurt? (0:00 to 0:20)

| # | Say | Highlighter |
|---|---|---|
| 1.1 | Almost everyone in AI believes this. | none |
| 1.2 | Let a model answer many times, have a judge pick the best, and you get a better answer. | none |
| 1.3 | That is Best-of-N. We asked when that belief is false. | underline the title "When Does More Sampling Hurt?" `(0.07, 0.30, 0.70, 0.50)` |
| 1.4 | I'm Nalin, and this is work with Muttaqi and Sai Dhanush. | underline the three names `(0.07, 0.62, 0.47, 0.66)` |

## Slide 2: Best-of-N (0:20 to 1:00)

| # | Say | Highlighter |
|---|---|---|
| 2.1 | Here is how it works. We ask a model the same question N times, here a multiplication problem. | underline "4,836 × 2,917" `(0.13, 0.28, 0.27, 0.33)` |
| 2.2 | A second model, the judge, scores every answer from 0 to 100, and we keep the top score. | sweep an underline across the four "Judge score" lines, left to right `(0.07, 0.45, 0.93, 0.50)` |
| 2.3 | Look at these four answers. The right product shows up twice, scored 82. | box card 1 `(0.07, 0.36, 0.27, 0.57)` and card 4 `(0.73, 0.36, 0.93, 0.57)`, both kept |
| 2.4 | But this near miss, one digit off, gets a 91, | box card 2 `(0.29, 0.36, 0.49, 0.57)` |
| 2.5 | so we return the wrong answer. | underline "Wrong, but picked" in card 2 `(0.30, 0.50, 0.44, 0.55)` |
| 2.6 | Every extra sample is one more chance for the right answer to appear, | underline the first sentence under the cards `(0.07, 0.60, 0.55, 0.64)` |
| 2.7 | and one more chance for a convincing wrong answer to beat it. | underline the second sentence `(0.55, 0.60, 0.80, 0.68)` |

## Slide 3: Result 1, Multiplication (1:00 to 2:00)

| # | Say | Highlighter |
|---|---|---|
| 3.1 | First test: 85 multiplication problems, with 64 Gemini answers each. | box the footnote "85 problems, the same 64 Gemini answers…" `(0.70, 0.64, 0.93, 0.73)` |
| 3.2 | We froze those answers and only swapped the judge. | none |
| 3.3 | With Gemini judging, the black line, accuracy climbs from 50 percent with one answer to 81 with 64. | trace the black Gemini curve; then box "Gemini keeps climbing" `(0.70, 0.27, 0.93, 0.34)` |
| 3.4 | Now two other judges on the same answers: Jev, a decision model, and GPT Luna. | none |
| 3.5 | Jev peaks at 58 percent with 8 answers, then drops to 48. | trace the dashed Jev curve; then box "Jev peaks, then drops" `(0.70, 0.37, 0.93, 0.44)` |
| 3.6 | Luna peaks at 4 answers and ends at 43, worse than a single answer. | trace the brown Luna curve; then box "Luna peaks early" `(0.70, 0.50, 0.93, 0.60)` |
| 3.7 | Same answers, different judge, opposite conclusion. | underline the subtitle "More sampling can make the answer worse" `(0.07, 0.19, 0.50, 0.23)` |
| 3.8 | And asking the judge five times instead of once is not a fix: it lifted Gemini from 58 to 81 and made Luna's drop deeper. | circle the three end points at N = 64 `(0.52, 0.30, 0.56, 0.72)` |
| 3.9 | On the MATH benchmark, same split: five calls helped GPT Terra by 7 points and hurt Luna by three and a half. | none (nothing on the slide shows MATH) |

## Slide 4: Result 2, Trivia (2:00 to 2:30)

*Hand over to Sai Dhanush.*

| # | Say | Highlighter |
|---|---|---|
| 4.1 | Is this just arithmetic? No. | none |
| 4.2 | We took 100 trivia questions with number and date answers. | box the footnote "100 SimpleQA questions…" `(0.07, 0.81, 0.55, 0.85)` |
| 4.3 | Both judges are at chance here. | none |
| 4.4 | One answer is right 29.7 percent of the time. The judge's favourite out of 64 is right about 23 percent. | underline "29.7% for one answer, 23.9% for Best-of-64" `(0.07, 0.43, 0.36, 0.52)` |
| 4.5 | That is 5.8 points lower with Jev, | box "−5.8" `(0.07, 0.29, 0.22, 0.42)` |
| 4.6 | and 6.5 points lower with Luna. | box "−6.5" `(0.44, 0.29, 0.59, 0.42)` |
| 4.7 | Here, extra sampling only costs you. | underline the subtitle "The best of 64 answers is worse than one answer" `(0.07, 0.19, 0.56, 0.23)` |

## Slide 5: Result 3, Math Stack Exchange (2:30 to 3:15)

| # | Say | Highlighter |
|---|---|---|
| 5.1 | Now the flip side. On Math Stack Exchange the candidates are real human answers, and Jev must pick the accepted one. | box "Jev picks the accepted human answer" `(0.07, 0.27, 0.38, 0.31)` |
| 5.2 | A random pick is right 11 percent of the time. | circle the shared starting point of both lines at N = 1 `(0.11, 0.66, 0.14, 0.72)` |
| 5.3 | With 8 answers Jev reaches 25 percent, | trace the brown "Timing hidden" line |
| 5.4 | and 34 percent when it also sees when each answer was posted. | trace the black "Timing shown" line |
| 5.5 | More candidates help, because Jev's top scores point the right way. | underline the subtitle "a judge that points the right way gains from more candidates" `(0.19, 0.19, 0.78, 0.23)` |
| 5.6 | Then we added rivals: rewordings of the other answers, same content, same mistakes. | box "Until rewordings join the field" `(0.53, 0.27, 0.78, 0.31)` |
| 5.7 | If wording did not matter, the accepted answer would win 25.8 percent of the time. | box the white bar and "25.8%" `(0.55, 0.41, 0.85, 0.47)` |
| 5.8 | It wins 15.5. | box the brown bar and "15.5%" `(0.55, 0.54, 0.76, 0.60)` |
| 5.9 | Ten points lost to answers that only sound better. | underline "−10.3 points" `(0.80, 0.32, 0.89, 0.35)` |

## Slide 6: Why It Happens (3:15 to 4:05)

*Hand over to Muttaqi.*

| # | Say | Highlighter |
|---|---|---|
| 6.1 | So why does this happen? | none |
| 6.2 | At large N you have seen every answer the model tends to give, so Best-of-N simply returns the judge's favourite. | underline the subtitle "Large N returns the judge's favorite answer" `(0.07, 0.19, 0.50, 0.23)` |
| 6.3 | So accuracy heads to one number: how often the judge's top-scored answer is right. That is the ceiling. | box "Large N hits a ceiling" `(0.70, 0.27, 0.93, 0.37)` |
| 6.4 | Below that ceiling, sampling lifts you up to it. | box "Weak generators gain" `(0.70, 0.40, 0.93, 0.49)` |
| 6.5 | Above it, sampling drags you down. | box "Strong generators lose" `(0.70, 0.53, 0.93, 0.62)` |
| 6.6 | This chart keeps each judge's real scores and dials the model's accuracy. | underline the x-axis label "Generator accuracy" `(0.25, 0.75, 0.52, 0.78)` |
| 6.7 | Follow Jev, the dashed line: a model that is right 10 percent of the time gains 16 points. | circle the Jev curve at 10% `(0.14, 0.41, 0.19, 0.49)` |
| 6.8 | A model that is right 90 percent of the time loses 38. | circle the Jev curve at 90% `(0.56, 0.62, 0.62, 0.70)` |
| 6.9 | The stronger your model, the more a weak judge costs you. | trace the dashed Jev curve from left to right |

## Slide 7: Takeaway (4:05 to 4:45)

| # | Say | Highlighter |
|---|---|---|
| 7.1 | Three things to remember. | none |
| 7.2 | One. If the judge ranks answers well, sample more, and ask it more than once. | box bullet 1 `(0.07, 0.28, 0.66, 0.33)` |
| 7.3 | Two. If the judge ranks near chance, more samples and more calls can leave you worse than one answer or a majority vote. | box bullet 2 `(0.07, 0.35, 0.84, 0.44)` |
| 7.4 | Three. Before you scale N, measure accuracy at the N you will actually use. | box bullet 3 `(0.07, 0.47, 0.60, 0.52)` |
| 7.5 | More samples only help if the judge can tell right from wrong. | underline the subtitle `(0.07, 0.19, 0.66, 0.23)` |
| 7.6 | Thank you. Questions? | underline "Thank you. Questions?" `(0.07, 0.84, 0.25, 0.88)` |

---

## Memorising it

One sentence per slide carries the argument. If you lose your place, say that sentence and move on.

| Slide | The one sentence |
|---|---|
| 1 | We asked when Best-of-N is worse, not better. |
| 2 | Every extra sample is a chance to be right and a chance to be fooled. |
| 3 | Same answers, different judge, opposite conclusion. |
| 4 | Here, extra sampling only costs you. |
| 5 | Ten points lost to answers that only sound better. |
| 6 | The stronger your model, the more a weak judge costs you. |
| 7 | More samples only help if the judge can tell right from wrong. |

## If we run long or short

- **Long:** drop line 3.9 (MATH, 8 seconds), then line 5.4 (the timing detail, 5 seconds).
- **Short:** after 3.9 add "On MATH, Luna ended 13 points below a plain majority vote, and Terra
  16 points above it."

## Where the spoken numbers come from

| Line | Numbers | Source |
|---|---|---|
| 3.3, 3.5, 3.6 | 50 → 81; 58 at N = 8 → 48; 53 at N = 4 → 43 | `results/story.json`, multiplication, five calls, 85 problems |
| 3.8 | Gemini 58.5 → 81.2 with five calls; Luna's 8-to-64 drop 4.3 → 8.8 | `paper/tab_votes_paired.tex`, paper Section 2 |
| 3.9 | Terra +7.3, Luna −3.5 | `results/story.json`, MATH main, 417 mixed pools |
| 4.4 to 4.6 | 29.7, 23.9, 23.3, −5.8, −6.5 | `results/trivia_checks.json`, paper Table 2 |
| 5.2 to 5.4 | 11, 25, 34 | `results/mse_checks.json` |
| 5.7 to 5.9 | 25.8, 15.5, −10.3 | `results/mse_field.json` |
| 6.7, 6.8 | +16, −38 | `results/simulate_base.json`, Jev on Gemini's multiplication answers |

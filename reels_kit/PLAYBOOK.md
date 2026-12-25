# Reels playbook (how this user works — follow exactly)

The user writes in Russian and makes vertical news / promo Reels 1080×1920 for Instagram (Uzbekistan news).
Answer in Russian, short and fast; the user is usually in a hurry. Give short progress updates.

## Setup (first thing in a new session)
`bash reels_kit/setup.sh` — installs sherpa-onnx + GigaAM Russian ASR into `reels_kit/tools/`.
Projects go in `projects/<id>/` (gitignored: src/, work/, renders/, assets/). Never commit user media.
Deliver every video with SendUserFile (status normal, display render), then a short Russian summary.
SendUserFile limit 500 MiB. Disk allowance is small: delete only your OWN intermediates (seg/, base*.mp4) after delivery.

## Hard rules
- NO subtitles (user adds their own at the bottom). NO background music, NO SFX. Source audio muted under b-roll.
- Animated cards at the TOP: safe x 120–950, cards start y≈340–355 (TOP=355, CX=535).
- Instagram red zones — nothing there: x<87, x>993, y<227, y≥1620, like-rail x 890–1036 × y 1022–1658.
- Text must always stay inside its panel (use fit() with margins; check previews).
- Premium animations; text appears exactly on the spoken word (T0(word_time) = word − 0.08), no lag.
- Remove/avoid watermarks and burned-in text (crop, zoom, or pick another moment). Don't blur faces.
- Avoid blurry/soft, shaky and heavily-cropped footage; avoid child close-ups. User hates shake.
- Reporter footage: NEVER degrade it — only `scale=1080:1920:flags=lanczos,setsar=1`, no filters, no RGB round-trip.
  Cards are a separate transparent RGBA layer converted with `scale=out_color_matrix=bt709:out_range=tv,format=yuva420p`
  and `overlay=format=yuv420`, so base pixels are never touched (prevents the "powder" look). Final crf 9, bt709 tv tags.
- News reels with a reporter: do NOT start with the reporter; reporter ≈ 35–40 % of the reel, rest b-roll.
  Cut flubs/pauses/intro filler. B-roll every 1–2 words-groups (≈1.2–2.5 s per shot).
- Never identify people by face; label people only as the user says.
- Uzbek version: usually a separate VO; texts in Uzbek Latin (O‘, G‘ with U+2018). GigaAM is Russian-only, but its
  output on Uzbek still gives usable word timestamps (phonetic) — map them to the Uzbek script; tell the user to verify.
- Loudness target −14 LUFS, TP −1.5. QA: ebur128, `ffmpeg -v error -i f -f null -` decode check, preview sheets.
- Never ask the user to paste secrets in chat. The user declined a Pexels key — don't re-ask.

## Pipeline (see templates/)
1. ASR the VO / reporter: `ffmpeg -i vo -ac 1 -ar 16000 x.wav`, then `python3 asr_seg.py x.wav 0-12 11-23 ...` (from tools/)
   → word times. Silence gaps via RMS for clean cut points.
2. Look at every source: contact sheets (`fps=16/dur,scale=100:178,tile=16x1`), scene cuts (`select='gt(scene,0.3)'`),
   check bottom-left corners of TV/promo footage for burned captions.
3. `edit.py`: SHOTS list (kind, src, in, out_start, out_end), END, FPS 60 (output FPS must divide source fps exactly
   — e.g. 50 fps for 100/50 fps sources — or motion judders).
4. `shots.py`: per-shot ffmpeg → seg/NN.mp4 (crf 8 / qp 0), smooth push-in with `perspective` eval=frame (not integer
   scale/crop — that jitters), then concat -c copy → base.mp4. Kinds: v (vertical), h (horizontal on blurred bg,
   media at y=800 under the cards), p/ph (photos), c (custom crop to remove burned text).
   Shaky sources: vidstab (templates/stabilize/shots.py; jitter metric tools/jit.py).
5. `cards.py`: PIL card functions + CARDS=[(t0,t1,fn)]; `prev.py out.jpg t1 t2 ...` renders preview frames — ALWAYS check.
6. `render.py out.mp4`: pipes RGBA card frames over base.mp4, adds normalized VO.
7. `_uz` copies for the Uzbek version.

Templates:
- voiceover_broll/ — ElevenLabs VO + stock b-roll + photos (latest: SGB/energy reel, dark-navy cards with emblem).
- reporter_broll/ — reporter on camera + b-roll (fuel VAT reel, dark cards, odometer numbers, check/x icons).
- phone_mockup/ — screen recordings inside an animated iPhone mockup (phone_assets.py makes frame+mask), festive red style.
- stabilize/ — vidstab + 50 fps long reportage (Pepsi), artists photo cards, location photo card.

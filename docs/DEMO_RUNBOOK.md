# Faculty demonstration — TexScan AI

**Use the prepared local Windows checkout.** The demo runs the real CPU
models on this laptop. No public API or frontend has been verified. A Git
clone does not contain the graph files. The surface detector is for visual
review; the crop classifier is an example of failed transfer. Neither is
a quality certificate.

## Before the session

1. Keep the laptop plugged in. Use a dedicated browser profile, enable
   local storage, turn off notifications and close any previous demo
   terminals. Set the projector to 1920 × 1080 or use the smaller layout.
   Keep the app at `127.0.0.1` throughout: `localhost` is a different
   browser origin and has different history.
2. Confirm the project environment, Node and `frontend\node_modules` are
   already installed. Keep a permitted backup of `deploy\models\fabric.onnx`
   and `deploy\models\stitch.onnx`. The launcher checks their digests before
   it starts. See [fresh setup](../README.md#reproduction) for another
   computer. Do not install, retrain, re-export or select thresholds in
   front of the panel.
3. On a practice day run the command below with `-Test` for a real
   browser rehearsal, or `-Check` for just the two requests. Both modes
   stop the servers when done. Neither warms the process used on stage.
   Do **not** use `-Record`. Rehearse with the internet disconnected;
   assets, sample images, fonts and models must all work over loopback.
4. Open [the paper](../paper/main.pdf), [viva notes](VIVA_QA.md) and
   [screenshot folder](screenshots) locally. If a public pair is supplied
   later, use the [deployment checks](DEPLOYMENT.md) on the actual origins
   before mentioning it. Require both models healthy, matching predictions,
   rejected invalid uploads, CORS and the public browser test. Otherwise
   present only the local result.

## Start and warm the actual demo

```powershell
Set-Location -LiteralPath 'D:\Projects\TexScan AI'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File '.\scripts\run_local.ps1'
```

Leave the terminal open. Wait for `Ready`, visit
`http://127.0.0.1:8000/api/health` and confirm `status` is `ok` and both
models are loaded. Open `http://127.0.0.1:5173` and wait for **Both models
online**. In a separate private browser window, inspect `0658` and the
stitch crop `G_03_001` once. Wait for actual results and close that window.
This warms the live process without filling the presentation profile.
Open **History** in the presentation window. Start with a fresh profile;
do not clear someone else's records. Return with the TexScan AI logo.

## Six-minute walkthrough

**0:00–0:35 · Landing.** Point to the labeled example and the test
metrics. “The first model finds boxes on a fabric surface. The second
labels a stitch crop I supply. They are separate questions. These scores
are from the held-out reports, not this browser session.” Click **Start
inspection**.

**0:35–1:15 · A real upload.** Click **Browse files** and choose
`frontend\public\samples\BDFD9_0658.jpg`. Wait for **Saved to browser
history**. Hover over the Knot finding or focus it with Tab. Point out
the box, class, confidence and oriented pixel coordinates. “The form
sends image bytes to the server. A file I upload has no reference label
in this interface.”

**1:15–2:05 · Localization and exports.** Under **Try a sample**, click
`0339`. The sample label comes from the annotations; the two displayed
findings come from inference. Turn **Hole** off and back on. Use
**Download annotated PNG** and **Download JSON**. “The PNG shows my
visible boxes. The JSON preserves the original response. The Hole box
looks plausible but overlaps the reference too little to count as a
match.” Show the [reference overlay](../paper/figures/fig8_qualitative.pdf)
if asked. This is a localization error, not a demonstrated label swap.

**2:05–2:45 · A miss.** Click `1047`. Read the Setup reference label
beside the empty result. Focus **Confidence threshold** and press Home,
or drag to its minimum. The low-score Setup proposal appears. “This
changes only the display. A low-scoring, poorly placed proposal is not
a recovered correct detection. An empty overlay is not a clean bill of
health.” The next inspection restores its own threshold.

**2:45–3:45 · A different task.** Select **Stitch crop**. Click
`G_03_001` (Pinched fabric) and then `K_00_001`. Compare **Sample label:
Normal** with **Broken stitch** under Findings. “The model is confidently
wrong here, without an uncertainty flag. It missed every Normal crop
on the held-out fabrics. I would not use it to accept or reject work.”
The any-defect score sums non-Normal probabilities; it is not the
confidence of the top class. If asked about warnings, `G_09_001` shows
a flagged error: Bobbin thread pulling up predicted as Overlapped stitch.

**3:45–4:35 · History and dashboard.** Open **History**, reload,
search for `0339`, open the entry and close the preview. Clear the search.
`1047` still has no detections at its original cutoff. Show **CSV** or
**JSON**, then open **Dashboard**. “These are local inspection records.
Repeated uploads count again. The class chart counts displayed boxes at
the original cutoff and one top label per crop. It is not a defect rate
for the factory.” Distinguish the fixed model report below the records.

**4:35–5:30 · Model.** Click **Model**. Point to validation settings,
test supports and bootstrap intervals. Expand **Precision vs recall**,
select Hole and compare with another class. Expand the stitch **Confusion
matrix** and point to the Normal row. “Rows are true labels. We kept
whole fabric codes together. The intervals resample images, not new
factories or sewing machines.” Use [the audit](EVALUATION_REPORT.md)
for exact scores and the historical stitch-selection caveat.

**5:30–6:00 · About.** Show the source credits and limitations.
“Many surface classes are associated with a particular factory. We
need new sites, normal scenes and independent stitch captures. The
stitch images have a non-commercial licence. This system does not check
buttons, take measurements or inspect whole garments.” Invite questions.

## Evidence and fallback

- [Gallery index](../frontend/src/samples.json): nine real surface images
  and eleven stitch crops cover every reference class. These illustrative
  cases are not a random sample or a benchmark. [Reference labels, graph
  digests and predictions](results/qualitative_predictions.json) are for
  review only. The app sends the chosen file for fresh inference. With
  the original datasets, `& '.\.venv\Scripts\python.exe' -B -m scripts.qualitative_predictions`
  verifies bytes, test membership and coverage without recording.
- **Internet unavailable:** keep the same running local servers. Do not
  follow external DOI links. If the projector is narrow, use **View
  findings** beneath the image. Keyboard controls include Tab, Enter,
  Space on class toggles and arrow keys on the slider.
- **Server unavailable:** check the terminal and health endpoint. Close
  the earlier launcher with Ctrl+C before starting a new one. Ports
  `8000` and `5173` must be free. Restore only the evaluated graphs on
  a missing/digest error. If storage is unavailable, download the JSON;
  do not promise persistence. See [blockers](BLOCKERS.md).
- **No live inference:** explicitly say “These are earlier local runs.”
  Use [landing](screenshots/landing.png), [fabric](screenshots/inspect-1920x1080.png),
  [stitch failure](screenshots/stitch-inspect.png), [history](screenshots/history.png),
  [dashboard](screenshots/dashboard.png) and [model information](screenshots/model-information.png).
  Captures come from separate browser tests, not one continuous session.
  [Phone](screenshots/inspect-390x844.png) and [tablet](screenshots/inspect-768x1024.png)
  views are also available. Never present them as current requests.
- **Afterwards:** remove demo-only history with **Clear all → Confirm
  deletion** only in the dedicated profile. Downloads remain separate.
  Stop the launcher with Ctrl+C. Do not keep private production images.

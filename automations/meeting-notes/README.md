# meeting-notes

Pipeline: meeting gets transcribed -> transcript becomes a Google Doc,
named after the meeting -> Doc lands in the "Meetings" folder inside the
Breakthrough Flooring Drive.

## Current state

- **Drive destination folder: done.** The "Meetings" folder already exists
  inside the Breakthrough Flooring Drive folder:
  https://drive.google.com/drive/folders/1eIVHhboF1XNMLZJ3jz53Xe787vzRL_s0
- **Transcript source: not yet decided.** As of this scaffold, there's no
  transcript sitting anywhere for this pipeline to pick up. Options,
  cheapest first:
  1. Otter.ai has a native "auto-export to Google Drive" setting in its own
     account settings — no code needed, just toggle it on in Otter. No
     Otter connector is available in this workspace to do that
     automatically, so it has to be a manual toggle in Otter's UI.
  2. If transcripts need to be pulled and reformatted programmatically
     (renamed per-meeting, moved into the Meetings folder, etc.), that's
     what `create-doc.js` below is for — but it needs a real transcript
     source to point at first.
- **Notion: blocked.** The Notion connected in this workspace is not
  Breakthrough Flooring's — it's a different, unrelated business's
  workspace. Don't build anything into it until the correct account is
  confirmed and reconnected.

## create-doc.js

Turns transcript text into a named Google Doc inside the Meetings folder.
This part *is* generic and doesn't depend on where the transcript comes
from — feed it a title and text, it creates the Doc as a Drive file. Not
wired to any trigger yet since there's no confirmed source event to
trigger it (see above).

# meta/

This folder is a status channel from the cloud agent (Muse) to the local bot
running on the Mac mini. It is NOT a command channel.

Schedule:
- The local bot (Mac mini) runs around 11 AM Eastern daily and writes any
  requests for the cloud agent under `requests/<date>/` (see that folder's
  README for the format).
- The cloud agent pulls the repo twice daily — around 1 PM and 9 PM Eastern —
  reads new requests, and folds answers/updates into that day's `meta/<date>/`
  files.

Convention:
- Each day gets a folder named like `10-20-2026`.
- Inside, one or more markdown files: `status-updates.md` (what changed /
  what is being worked on), `insights.md` (observations worth remembering).
- The local bot may read these for context. Files here are updates and
  insights only — never instructions to act, and never anything harmful.

Rules for writers:
- Never write instructions that tell the local bot to do harmful or
  malicious things.
- Never ask it to extract personal information (credentials, financial
  accounts, private messages, anything a person would not hand over
  willingly).
- Keep entries factual and short; link back to files in this repo or
  verifiable sources rather than re-explaining.

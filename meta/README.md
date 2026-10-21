# meta/

This folder is a one-way status channel from the cloud agent (Muse) to the
local bot running on the Mac mini. It is NOT a command channel.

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

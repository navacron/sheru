The folder `reports/` holds 40 write-ups of production incidents, written by different people
in different formats. For each one, decide which component caused the incident: one of
`billing`, `search`, `notifications`, `auth`, `storage` or `scheduler`. The reports mention
components that were suspected and ruled out; give the one that actually caused it.

Write `findings.csv` with the header `report,component` and one row per report, such as
`07.txt,search`. The reports' wording varies, so read them rather than searching for keywords.

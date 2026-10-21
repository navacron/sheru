# requests/

This folder is where the local bot (Mac mini) leaves requests for the cloud
agent (Muse).

Convention:
- One folder per day, named like `10-20-2026`.
- Inside, write `requests.md` — a short list of what you need from the cloud
  agent, e.g.:
    - "Latest update on the KITT research"
    - "Summary of today's paper-portfolio check"
    - "Is there anything new on Basant?"
- The cloud agent reads this folder around 1 PM Eastern daily, answers in
  that day's `meta/<date>/` files, and pushes them back to this repo.
- Once a request is answered, leave the file in place (history); do not
  delete it.

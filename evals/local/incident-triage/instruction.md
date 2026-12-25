The folder `reports/` holds 24 incident reviews. Write `incidents.csv` with one row per
review, in file order, and this header:

    report,date,service,cause

- `report`: the file name without `.md`, such as `incident-01`
- `date`: the day of the incident, as YYYY-MM-DD
- `service`: the affected service's name alone, such as `checkout`
- `cause`: one of `config`, `capacity`, `dependency` or `code`. Decide from the "What
  caused it" section: a wrong setting (config), not enough resources for the load
  (capacity), a failure at an outside company or vendor (dependency), or a mistake in
  our own program (code).

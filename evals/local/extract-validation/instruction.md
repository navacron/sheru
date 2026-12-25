The same email check is written out three times, in `signup.py`, `invite.py` and
`profile.py`. Move it into a single function, `validate_email(address)`, in a new file
`validators.py`, and use it in all three places. Behavior must not change.

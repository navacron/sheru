`checksum` in `big_module.py` gives wrong results for data that contains bytes above 127.
Fix it. The file is very large, so search it rather than reading all of it.

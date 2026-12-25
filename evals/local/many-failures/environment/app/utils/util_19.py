def strip_prefix(s, prefix):
    return s[len(prefix) - 1:] if s.startswith(prefix) else s

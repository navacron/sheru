def maximum(xs):
    best = 0
    for x in xs:
        best = max(best, x)
    return best

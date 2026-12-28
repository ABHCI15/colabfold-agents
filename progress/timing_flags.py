def approx_level(flags):
    """Like cf-af3, use the last approximation flag. Bare --approx means level 1."""
    for flag in reversed(flags.split()):
        if flag == "--approx": return 1
        if flag in ("--approx=0", "--approx=1", "--approx=2"): return int(flag[-1])
    return 0

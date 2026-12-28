def scored_level(flags):
    """Return the last --approx level, or None for reduced work or invalid flags."""
    args = flags.split()
    if any(f == "--toma" or f.startswith("--toma=") for f in args): return None
    for flag in reversed(args):
        if flag == "--approx": return 1
        if flag.startswith("--approx="):
            return {"0": 0, "1": 1, "2": 2}.get(flag.removeprefix("--approx="))
    return 0

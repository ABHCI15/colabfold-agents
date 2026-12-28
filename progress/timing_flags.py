def scored_level(flags):
    """Return the last --approx level, or None for reduced work or invalid flags."""
    for flag in reversed(flags.split()):
        if flag == "--approx": return 1
        if flag.startswith("--approx="):
            return {"0": 0, "1": 1, "2": 2}.get(flag.removeprefix("--approx="))
    return 0

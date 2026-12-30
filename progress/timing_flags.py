def precision_flag(flags):
    """The last explicit precision switch wins. Each report handles missing flags separately."""
    return next((f for f in reversed(flags.split()) if f in ("--fp8", "--no-fp8")), None)


def scored_level(flags):
    """Return the last --approx level, or None outside the regular 8-bit and 16-bit series."""
    args = flags.split()
    if any(f in ("--f32", "--exact", "--spatt", "--toma") or f.startswith("--toma=") for f in args): return None
    for flag in reversed(args):
        if flag == "--approx": return 1
        if flag.startswith("--approx="):
            return {"0": 0, "1": 1, "2": 2}.get(flag.removeprefix("--approx="))
    return 0

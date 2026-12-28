"""Run the OpenDDE repeated-call diagnostic; these runs are not speed scores."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--gpu", required=True, help="CUDA_VISIBLE_DEVICES value")
    parser.add_argument("--calls", type=int, default=3)
    parser.add_argument("--recycles", type=int, default=10)
    parser.add_argument("--memory", help="Optional cf-af3 memory limit, decimal GB")
    parser.add_argument("--save-embeddings", action="store_true")
    parser.add_argument("--trace", action="store_true", help="Requires diagnostic.patch")
    parser.add_argument("--hash-stages", action="store_true", help="Requires diagnostic.patch")
    parser.add_argument("--cap", type=int, help="Diagnostic-only cap on block 3 attention 2")
    args = parser.parse_args()
    assert args.calls >= 2 and args.recycles >= 0
    assert args.cap is None or args.cap > 0
    inherited = {k: v for k, v in os.environ.items()
                 if k.startswith(("AF3_", "LF_", "NVCC_", "DDE_DIAG"))}
    assert not inherited, "Remove inherited experimental overrides before running"
    binary, inp, bundle, out = (p.resolve() for p in
                                (args.binary, args.input, args.bundle, args.out))
    names = ("model.bin", "model.idx", "template.pdb", "components.txt")
    hashes = {name: sha256(inp / name) for name in names}
    binary_hash = sha256(binary)
    out.mkdir(parents=True, exist_ok=False)
    diagnostics = {}
    if args.trace:
        diagnostics["DDE_DIAG"] = "1"
    if args.hash_stages:
        diagnostics["DDE_DIAG_HASH"] = "1"
    if args.cap is not None:
        diagnostics["DDE_DIAG_CAP"] = str(args.cap)
    command = ["stdbuf", "-oL", "-eL", str(binary), ",".join([str(inp)] * args.calls),
               "--bundle=" + str(bundle), "--family=opendde", "--fp8",
               f"--recycles={args.recycles}", "--steps=200", "--samples=5", "--seed=1",
               "--out=" + ",".join(str(out / f"f{i}.cif") for i in range(args.calls)),
               "--mem"]
    if args.memory is not None:
        command.append("--memory=" + args.memory)
    if args.save_embeddings:
        command.append("--save-embeddings")
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=args.gpu, **diagnostics)
    provenance = {"binary_sha256": binary_hash, "inputs": hashes,
                  "cuda_visible_devices": args.gpu, "diagnostic_environment": diagnostics,
                  "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                  "note": "Repeatability diagnostic, not a performance benchmark."}
    (out / "command.json").write_text(json.dumps(command, indent=2) + "\n")
    (out / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    with (out / "run.log").open("w") as log:
        result = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
    (out / "exit-code.txt").write_text(str(result.returncode) + "\n")
    assert {name: sha256(inp / name) for name in names} == hashes
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()

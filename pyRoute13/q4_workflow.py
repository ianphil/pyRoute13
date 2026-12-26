"""Predict and measure two workers generating test fixtures for ai_workflow."""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from time import monotonic

from ai_workflow import simulate
from api.core.condition import Condition
from api.core.timeline import Timeline


def q4(parallel):
    prompt = (
        "Read only pyRoute13/ai_workflow.py. Do not edit or run code. "
        f"Derive a regression test fixture for simulate(parallel={parallel}). "
        "Return ONLY a JSON array of the four task finish times in returned "
        "order as integer seconds, no markdown. If context is missing say so."
    )
    result = subprocess.run(
        ["timeout", "300", "bash", "-ic", 'q4 "$1"', "_", prompt],
        stdout=subprocess.PIPE,
        universal_newlines=True,
        check=True,
    )
    return json.loads(result.stdout)


def run(worker=None, estimates=(8000, 12000)):
    clock = Timeline()
    pending = {}
    results = {}
    ready = Condition()
    started = monotonic()

    def dispatch(parallel):
        if worker is None:
            yield clock.until(estimates[parallel])
            fixture = [8, 12, 32, 37] if parallel else [8, 20, 40, 45]
        else:
            future = pool.submit(worker, parallel)
            yield lambda resume: pending.update({future: resume})
            fixture = future.result()
        results[parallel] = (clock.time, fixture)
        ready.wake_one()

    def verify():
        for _ in range(2):
            yield ready.sleep
        for parallel, (_, fixture) in results.items():
            expected = [end for _, end, _, _ in simulate(parallel)]
            if fixture != expected:
                raise ValueError(f"parallel={parallel}: expected {expected}, got {fixture}")

    with ThreadPoolExecutor(max_workers=2) as pool:
        for parallel in (False, True):
            clock.until(0)(dispatch(parallel))
        clock.until(0)(verify())
        clock.main_loop()
        # Only observed completions advance the live clock (milliseconds).
        for future in as_completed(pending):
            resume = pending[future]
            clock.until(round((monotonic() - started) * 1000))(resume)
            clock.main_loop()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="also invoke two Q4 workers")
    parser.add_argument(
        "--estimates-ms", type=int, nargs=2, default=(8000, 12000),
        metavar=("SEQUENTIAL_FIXTURE", "PARALLEL_FIXTURE"),
    )
    args = parser.parse_args()
    if min(args.estimates_ms) < 0:
        parser.error("Estimates must be nonnegative")
    for worker in ([None, q4] if args.live else [None]):
        print("Live" if worker else "Prediction", flush=True)
        results = run(worker, args.estimates_ms)
        for parallel, (elapsed, fixture) in results.items():
            print(f"  parallel={parallel} finished at {elapsed / 1000:.3f}s: {fixture}")
        print(f"  Both verified at {max(t for t, _ in results.values()) / 1000:.3f}s")

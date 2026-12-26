"""Compare two schedules for simulated AI agents delivering one feature."""

from api.core import agent
from api.core.condition import Condition
from api.core.timeline import Timeline


def simulate(parallel):
    """Return (start, finish, worker, task) intervals in virtual seconds."""
    clock = Timeline()
    tests_ready = Condition()
    intervals = []

    def work(worker, task, seconds):
        start = clock.time
        yield clock.until(start + seconds)
        intervals.append((start, clock.time, worker, task))

    def design_tests():
        yield from work("Tester", "Design tests", 12)
        tests_ready.wake_one()

    def developer():
        yield from work("Developer", "Research codebase", 8)
        if parallel:
            yield tests_ready.sleep
        else:
            yield from work("Developer", "Design tests", 12)
        yield from work("Developer", "Implement feature", 20)
        yield from work("Developer", "Review changes", 5)

    agent.start(developer())
    if parallel:
        agent.start(design_tests())
    clock.main_loop()
    return intervals


if __name__ == "__main__":
    for parallel in (False, True):
        print("Two agents" if parallel else "One agent")
        intervals = simulate(parallel)
        for start, finish, worker, task in intervals:
            print(f"  {start:2d}-{finish:2d}s  {worker:10}  {task}")
        effort = sum(finish - start for start, finish, _, _ in intervals)
        print(f"  Elapsed {intervals[-1][1]}s, work {effort} agent-seconds\n")

"""The Tide Bell, a two-turn Route13 tabletop encounter."""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

from api.core import agent
from api.core.timeline import Timeline

ROLES = {
    "Pip": "a lockpick who owes the drowned abbey a debt. Recover its bell.",
    "Fen": "a hedge witch who promised to bring the missing ferryman home.",
}


def q4(name, scene, choices):
    prompt = (
        f"Fantasy RPG. No tools or file access. You are {name}, {ROLES[name]} "
        f"Your companion decides simultaneously. {scene} "
        f"Choose one action from {choices}. Reply ONLY with JSON like "
        '{"action":"one exact action key","say":"up to 12 words in character"}.'
    )
    raw = subprocess.check_output(
        ["timeout", "300", "bash", "-ic", 'q4 "$1"', "_", prompt],
        universal_newlines=True,
    )
    return json.loads(raw)


def play(decide, emit=print):
    clock = Timeline()
    done = set()
    history = []

    def log(message):
        line = f"{clock.time:02d}m  {message}"
        emit(line)
        history.append(line)

    def act(name, action, duration):
        yield clock.until(clock.time + duration)
        done.add(action)
        log(f"{name} completes {action}.")

    def encounter():
        log("Low tide. The abbey floods at minute 6. Each hero can act at 0 and 3.")
        choices = {"unlock": "open the bell cage", "track": "find the ferryman"}
        for minute in (0, 3):
            yield clock.until(minute)
            if minute:
                log("A kelpie snaps the mooring. The skiff drifts away!")
                choices = {"rope": "secure the skiff for everyone"}
                if "unlock" in done:
                    choices["bell"] = "take the enchanted bell"
                if "track" in done:
                    choices["rescue"] = "free the ferryman"
                log("Without rope, heroes swim out empty-handed and the ferryman stays.")
            log("Each action takes 2 minutes. Duplicate actions waste a turn.")
            scene = "\n".join(history)
            with ThreadPoolExecutor(max_workers=2) as pool:
                turns = {n: pool.submit(decide, n, scene, choices) for n in ROLES}
                for name, turn in turns.items():
                    move = turn.result()
                    action = move["action"]
                    if action not in choices or not isinstance(move["say"], str):
                        raise ValueError(f"Illegal move from {name}: {move}")
                    log(f'{name}: “{move["say"]}” [{action}]')
                    agent.start(act(name, action, 2))

        yield clock.until(6)
        log("The tide rolls in.")
        if "rope" not in done:
            log("Both heroes swim ashore. The bell and ferryman remain below.")
        elif "rescue" in done:
            log("Three climb aboard. Below them, the bell tolls once.")
        elif "bell" in done:
            log("The heroes escape with the bell. A voice calls from below.")
        else:
            log("The heroes escape in the empty skiff.")

    agent.start(encounter())
    clock.main_loop()
    return done


def scripted(name, scene, choices):
    if "rope" in choices:
        if name == "Pip":
            return dict(action="rope", say="I'll hold her steady!")
        return dict(action="rescue", say="Take my hand.")
    if name == "Pip":
        return dict(action="unlock", say="I know this lock.")
    return dict(action="track", say="Those wet footprints lead upstairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--play", action="store_true", help="Play Pip alongside Fen")
    args = parser.parse_args()
    bot = q4 if args.live else scripted

    def decide(name, scene, choices):
        if not args.play or name != "Pip":
            return bot(name, scene, choices)
        for key, description in choices.items():
            print(f"  {key} - {description}")
        while True:
            action = input("Pip's action > ").strip().lower()
            if action in choices:
                return dict(action=action, say=input("Pip says > "))

    if args.play:
        print("You are Pip,", ROLES["Pip"], "Fen seeks the ferryman.")
    play(decide)

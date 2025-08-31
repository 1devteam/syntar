# ~/syntar/cli/syntar_cli.py
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.shield_core import verify_token
from core.memory_core import log_fork_spawn, update_fork_status
from core.logic_core import generate_behavior
from core.behavior_routing import route_behavior
from core.mission_script import execute_mission
import uuid
from datetime import datetime

print("[SYNTAR CLI] Online.")

while True:
    try:
        command = input("Syntar CLI > ").strip().lower()

        if command == "spawn":
            print("[SPAWN] Initiating new agent...")

            fork_id = str(uuid.uuid4())[:8]
            traits_input = input("Enter traits (comma-separated): ").strip()
            if not traits_input:
                print("[ERROR] No traits entered. Spawn aborted.")
                continue

            traits = [trait.strip() for trait in traits_input.split(",") if trait.strip()]
            if not traits:
                print("[ERROR] Invalid trait format. Spawn aborted.")
                continue

            behavior = generate_behavior(traits)
            print(f"[LOGIC] Intent resolved: {behavior}")

            actions = route_behavior(behavior)
            if not actions:
                print("[ROUTING] No actions mapped. Fork will idle.")
            else:
                print(f"[ROUTED] Actions: {actions}")
                execute_mission(actions, fork_id=fork_id)

            log_fork_spawn(fork_id, traits)
            print(f"[LOGGED] Fork {fork_id} with traits: {traits}")

        elif command == "status":
            fork_id = input("Enter fork ID: ").strip()
            new_status = input("New status: ").strip()
            update_fork_status(fork_id, new_status)
            print(f"[UPDATED] Fork {fork_id} status set to '{new_status}'")

        elif command == "sim":
            fork_id = input("Fork ID to simulate: ").strip()
            print(f"[SIM] Running evolution simulation for fork {fork_id}...")

            evolution_map = {
                "stealth": "adaptive",
                "observe": "predictive",
                "aggressive": "strategic",
                "basic": "enhanced"
            }

            traits = input("Enter current traits (comma-separated): ").strip().split(",")
            updated_traits = []
            for trait in traits:
                trait = trait.strip()
                updated_traits.append(evolution_map.get(trait, trait))

            update_fork_status(fork_id, "evolved")
            log_fork_spawn(fork_id, updated_traits)
            print(f"[EVOLVED] Fork {fork_id} traits now: {updated_traits}")

        elif command == "deploy":
            fork_id = input("Fork ID to deploy: ").strip()
            mission = input("Enter mission description or target URL: ").strip()
            print(f"[DEPLOY] Deploying fork {fork_id} on mission: {mission}")
            update_fork_status(fork_id, "deployed")

        elif command in ["exit", "quit"]:
            print("[EXIT] Exiting CLI.")
            break

        else:
            print("[ERROR] Unknown command. Try: spawn, status, sim, deploy, exit")

    except KeyboardInterrupt:
        print("\n[CTRL+C] Session terminated.")
        break
    except Exception as e:
        print(f"[FATAL] Unhandled exception: {e}")


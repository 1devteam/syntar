# ~/syntar/core/mission_script.py

from datetime import datetime
import time

def execute_mission(routed_actions, fork_id="UNKNOWN"):
    print(f"\n[MISSION] Launching mission for Fork {fork_id}")
    logs = []

    for action in routed_actions:
        timestamp = datetime.utcnow().isoformat()
        outcome = dispatch_action(action)
        log_line = f"[{timestamp}] {fork_id}  {action}  {outcome}"
        print(log_line)
        logs.append(log_line)
        time.sleep(1)  # Simulated delay per action

    return logs


def dispatch_action(action):
    """Match action name to mock or real execution logic."""
    match action:
        case "run_stealth_module":
            return "[] Stealth mode engaged"
        case "initiate_crawler":
            return "[] Crawler launched"
        case "enable_adaptive_mode":
            return "[] Strategy optimizer active"
        case "deploy_defense_protocol":
            return "[] Defense bots deployed"
        case "activate_predictive_scan":
            return "[] Scanning hostile patterns"
        case "standby_mode":
            return "[] Monitoring environment"
        case "unknown_directive":
            return "[!] Unknown action  skipping"
        case _:
            return "[] No matching handler"

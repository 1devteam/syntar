# ~/syntar/core/shield_core.py

import time
from hashlib import sha256

AUTHORIZED_TOKENS = {
    "inmoa_root": {
        "token": sha256("war-ready".encode()).hexdigest(),
        "role": "architect",
        "expires": None
    },
    "operator_alpha": {
        "token": sha256("alpha-key-01".encode()).hexdigest(),
        "role": "operator",
        "expires": time.time() + 86400  # 1 day
    }
}

MAX_ATTEMPTS = 3
LOCKED_OUT = {}

def verify_token(user, token_input):
    if user in LOCKED_OUT and LOCKED_OUT[user] > time.time():
        return False, "LOCKED OUT"

    token_hash = sha256(token_input.encode()).hexdigest()
    user_data = AUTHORIZED_TOKENS.get(user)

    if not user_data:
        return False, "UNKNOWN USER"

    if user_data['token'] != token_hash:
        LOCKED_OUT[user] = time.time() + 300  # 5 min lockout
        return False, "INVALID TOKEN"

    if user_data['expires'] and time.time() > user_data['expires']:
        return False, "TOKEN EXPIRED"

    return True, f"ACCESS GRANTED [{user_data['role']}]"

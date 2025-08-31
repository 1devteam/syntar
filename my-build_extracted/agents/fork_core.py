from __future__ import annotations
import os, uuid
from core.axioms.delta_phi import delta_phi_1, delta_phi_2
from utils.trace_log import trace_evolution

DEV_MODE = os.environ.get("SYNTAR_DEV", "0").lower() in ("1","true","yes","on")

class SyntarFork:
    def __init__(self, name: str, traits: list[str] | None = None):
        self.id = str(uuid.uuid4())[:8]
        self.name = name
        self.traits = traits or []
        self.signal = {"source": "internal", "resonance_level": 0.75}
        self.form_state = {"lock": "UNSET", "strength": 0.50, "scores": {"coherence": 0.50}}
        self.status = "NEW"

    def validate_signal(self) -> str:
        result = delta_phi_1(self.signal)
        if result == "REJECTED":
            self.status = "REJECTED_SIGNAL"
        elif result == "WEAK":
            self.status = "WEAK_SIGNAL"
        else:
            if self.status in ("NEW", "WEAK_SIGNAL", "REJECTED_SIGNAL"):
                self.status = "SIGNAL_OK"
        if DEV_MODE and result == "REJECTED":
            # dev soften: treat rejected signal as weak
            self.status = "WEAK_SIGNAL"
            return "WEAK"
        return result

    def validate_form(self) -> str:
        result = delta_phi_2(self.form_state)
        if result == "REJECTED":
            self.status = "REJECTED_FORM"
        elif result == "WEAK":
            if self.status not in ("REJECTED_SIGNAL", "REJECTED_FORM"):
                self.status = "WEAK_FORM"
        else:
            if self.status in ("NEW", "SIGNAL_OK", "WEAK_FORM"):
                self.status = "FORM_OK"
        if DEV_MODE and result == "REJECTED":
            # dev soften: treat rejected form as weak
            self.status = "WEAK_FORM"
            return "WEAK"
        return result

    def evolve(self, new_trait: str) -> None:
        if new_trait not in self.traits:
            self.traits.append(new_trait)
            self.signal["resonance_level"] = min(1.0, self.signal.get("resonance_level", 0.0) + 0.05)
            trace_evolution(self.name, new_trait)

    def get_state(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "traits": list(self.traits),
            "signal": dict(self.signal),
            "form_state": dict(self.form_state),
            "status": self.status,
        }

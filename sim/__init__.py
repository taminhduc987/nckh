"""Gói `sim/` — User Simulator tiếng Việt (b), Khung RQ6 (e), Cost Estimator & Interface cho `analysis/`."""

from .cost_estimator import CostEstimate, estimate_batch_cost, require_cost_approval
from .guidelines_loader import (
    TypingStyle,
    get_guideline_path,
    guideline_sha256,
    load_vi_guidelines,
)
from .improved_simulator import (
    HumanDataNotReadyError,
    ImprovedViUserConfig,
    LeakageSafeFewShotPool,
    LengthCalibrationConfig,
    StyleExemplar,
    ViPersonaProfile,
    scrub_task_entities,
)
from .interface import (
    SCHEMA_VERSION,
    SEATAU_PINNED_COMMIT,
    SimRunRecord,
    SimTurnRecord,
    compute_diacritic_ratio,
    compute_verb_cv,
    load_sim_runs,
    load_sim_turns,
    write_sim_outputs,
)
from .vi_user_simulator import (
    HAS_TAU2,
    ImprovedVietnameseUserSimulator,
    VietnameseDiacriticsUserSimulator,
    VietnameseNoDiacriticsUserSimulator,
    VietnameseUserSimulator,
    compose_vi_system_prompt,
    register_vi_users,
)

__all__ = [
    "CostEstimate",
    "HAS_TAU2",
    "HumanDataNotReadyError",
    "ImprovedViUserConfig",
    "ImprovedVietnameseUserSimulator",
    "LeakageSafeFewShotPool",
    "LengthCalibrationConfig",
    "SCHEMA_VERSION",
    "SEATAU_PINNED_COMMIT",
    "SimRunRecord",
    "SimTurnRecord",
    "StyleExemplar",
    "TypingStyle",
    "ViPersonaProfile",
    "VietnameseDiacriticsUserSimulator",
    "VietnameseNoDiacriticsUserSimulator",
    "VietnameseUserSimulator",
    "compose_vi_system_prompt",
    "compute_diacritic_ratio",
    "compute_verb_cv",
    "estimate_batch_cost",
    "get_guideline_path",
    "guideline_sha256",
    "load_sim_runs",
    "load_sim_turns",
    "load_vi_guidelines",
    "register_vi_users",
    "require_cost_approval",
    "scrub_task_entities",
    "write_sim_outputs",
]

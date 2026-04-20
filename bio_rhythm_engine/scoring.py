from __future__ import annotations


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def compute_bio_score(
    accuracy: float,
    completion_seconds: float,
    tab_switches: int,
    baseline_completion_seconds: float,
    baseline_pass_rate: float,
) -> float:
    """
    Weighted formula:
    - Accuracy quality (50%)
    - Speed quality vs module baseline (35%)
    - Focus penalty from tab switches (15%)
    Returns a bounded score in range [0, 100].
    """
    accuracy_component = clamp(
        accuracy / max(baseline_pass_rate, 0.01),
        0.0,
        1.4,
    )
    speed_component = clamp(
        baseline_completion_seconds / max(completion_seconds, 1.0),
        0.0,
        1.6,
    )
    focus_component = clamp(1 - (tab_switches * 0.12), 0.0, 1.0)

    raw = (accuracy_component * 0.5) + (speed_component * 0.35) + (focus_component * 0.15)
    return round(clamp(raw / 1.4, 0.0, 1.0) * 100.0, 2)


def compute_sprint_bio_score(
    completion_seconds: float,
    interactions_count: int,
    baseline_completion_seconds: float,
    baseline_pass_rate: float,
) -> float:
    """
    Micro-learning sprint: no quiz accuracy. Use baseline pass rate as neutral engagement,
    speed vs module baseline, and map interactions_count to the same focus channel as tab switches.
    """
    pseudo_accuracy = min(1.0, baseline_pass_rate + 0.05)
    return compute_bio_score(
        accuracy=pseudo_accuracy,
        completion_seconds=max(completion_seconds, 1.0),
        tab_switches=min(int(interactions_count), 20),
        baseline_completion_seconds=baseline_completion_seconds,
        baseline_pass_rate=baseline_pass_rate,
    )


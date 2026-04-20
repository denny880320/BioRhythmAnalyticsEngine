from bio_rhythm_engine.aggregation import run_hourly_aggregation
from bio_rhythm_engine.database import init_db
from bio_rhythm_engine.seed_demo import seed_demo_data
from bio_rhythm_engine.service import get_actionable_insight, get_heatmap


def run_demo() -> None:
    init_db()
    seed_demo_data()
    run_hourly_aggregation()

    heatmap = get_heatmap(branch_id="BR-TPE")
    print(f"Heatmap rows: {len(heatmap)}")
    if heatmap:
        print("First row:", heatmap[0])

    print(get_actionable_insight("A001"))
    print(get_actionable_insight("A003"))


if __name__ == "__main__":
    run_demo()


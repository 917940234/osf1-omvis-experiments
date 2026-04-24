from __future__ import annotations

from osf1_experiments.features import describe_feature_plan


def main() -> None:
    print("Planned vessel morphology features (v2):")
    for feature_name in describe_feature_plan():
        print(f"- {feature_name}")


if __name__ == "__main__":
    main()

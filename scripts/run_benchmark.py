"""CLI runner for evaluating built-in and live adapters across the PipeForge matrix."""

from __future__ import annotations

import argparse
from pathlib import Path

from dotenv import load_dotenv

from pipeforge.evaluation import available_adapters, evaluate_benchmark_matrix
from pipeforge.reporting import build_benchmark_report, save_benchmark_report


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run PipeForge benchmark matrix evaluation.")
    parser.add_argument("--seed", type=int, default=4201, help="Deterministic scenario seed.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "reports",
        help="Destination directory for JSON and Markdown benchmark reports.",
    )
    parser.add_argument(
        "--adapter",
        type=str,
        default=None,
        help="Optional adapter_id filter (e.g. gemini_vision_vlm).",
    )
    args = parser.parse_args()

    adapters = available_adapters()
    if args.adapter:
        adapters = [ad for ad in adapters if ad.adapter_id == args.adapter]
    for idx, adapter in enumerate(adapters):
        result = evaluate_benchmark_matrix(
            adapter,
            seed=args.seed,
            reuse_existing_boards=(idx > 0),
        )
        report = build_benchmark_report(result)
        paths = save_benchmark_report(report, args.output_dir)
        s = report["summary"]
        print(
            f"[{adapter.display_name}] base={s['base_accuracy']:.1%} "
            f"twins={s['twin_robustness_rate']:.1%} -> {paths['markdown']}"
        )


if __name__ == "__main__":
    main()

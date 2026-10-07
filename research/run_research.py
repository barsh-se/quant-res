from __future__ import annotations

import argparse

from quantresearch.research import save_research_results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all demo quant research projects.")
    parser.add_argument("--output", default="results", help="Folder where result tables are saved.")
    args = parser.parse_args()
    summary = save_research_results(args.output)
    print(summary.to_string())


if __name__ == "__main__":
    main()

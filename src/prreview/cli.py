import argparse
import json
import os
import sys
from pathlib import Path

from . import bench, github
from .providers import PROVIDERS, ProviderError, recorded
from .review import STRATEGIES, ReviewError, review

DEFAULT_MODEL = {"gemini": "gemini-3.5-flash-lite", "claude": "claude-haiku-5-5"}


def load_dotenv(path=Path(".env")) -> None:
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.lstrip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="prreview")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--provider", choices=PROVIDERS, default="gemini")
    common.add_argument("--model")
    common.add_argument("--recordings", type=Path, default=Path("recordings"))
    common.add_argument("--replay", action="store_true", help="never call the API")
    common.add_argument("--min-interval", type=float, default=0)
    sub = parser.add_subparsers(dest="command", required=True)

    local = sub.add_parser("diff", parents=[common], help="review a diff file ('-' for stdin)")
    local.add_argument("file")
    local.add_argument("--strategy", choices=STRATEGIES, default="strict")

    pr = sub.add_parser("pr", parents=[common], help="review a GitHub pull request")
    pr.add_argument("repo")
    pr.add_argument("number", type=int)
    pr.add_argument("--strategy", choices=STRATEGIES, default="strict")
    pr.add_argument("--post", action="store_true", help="post the review (default: print only)")

    evaluate = sub.add_parser("eval", parents=[common], help="run the benchmark")
    evaluate.add_argument("--cases", type=Path, default=Path("bench/cases.json"))
    evaluate.add_argument("--strategy", choices=STRATEGIES, action="append")
    evaluate.add_argument("--out", type=Path)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    # In CI the working directory may hold a pull request's files: never read a .env from it.
    if not os.environ.get("GITHUB_ACTIONS"):
        load_dotenv()
    name = args.model or DEFAULT_MODEL[args.provider]
    model = recorded(args.provider, name, args.recordings, args.replay, args.min_interval)
    try:
        if args.command == "eval":
            cases = bench.load(args.cases)
            rows, report = [], {}
            for strategy in args.strategy or STRATEGIES:
                summary, details = bench.run(cases, model, strategy)
                rows.append((f"{name} / {strategy}", summary))
                report[strategy] = {"summary": summary, "cases": details}
            print(bench.table(rows))
            if args.out:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(json.dumps(report, indent=1) + "\n")
            return 1 if any(s["errors"] for _, s in rows) else 0
        if args.command == "diff":
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text()
        else:
            token = os.environ.get("GITHUB_TOKEN")
            if not token:
                raise ProviderError("GITHUB_TOKEN is not set")
            text = github.fetch_diff(args.repo, args.number, token)
        comments = review(text, model, args.strategy)
        print(json.dumps([c.to_dict() for c in comments], indent=2))
        if args.command == "pr" and args.post:
            posted = github.post_review(args.repo, args.number, comments, token)
            print(f"posted {posted} comment(s)", file=sys.stderr)
        return 0
    except (ProviderError, ReviewError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

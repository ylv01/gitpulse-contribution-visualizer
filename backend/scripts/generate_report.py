"""Render a report without starting the web app or reading local automation files."""

import argparse
import asyncio
import os
from datetime import date, timedelta
from pathlib import Path

from pydantic import ValidationError

from app.config import Settings
from app.github_client import GitHubAPIError
from app.models import ChartRange, ContributionRequest
from app.services.contributions import get_contributions
from app.services.svg_report import render_contribution_svg


def build_request(args: argparse.Namespace, today: date) -> ContributionRequest:
    heatmap = ChartRange(unit="day", count=args.heatmap_days)
    return ContributionRequest(
        username=args.username,
        start_date=today - timedelta(days=heatmap.count - 1),
        end_date=today,
        aggregation=args.aggregation,
        trend_range=ChartRange(unit=args.aggregation, count=args.trend_periods),
        activity_scope=args.activity_scope,
    )


async def generate(request: ContributionRequest, token: str, output: Path) -> None:
    data = await get_contributions(
        settings=Settings(_env_file=None, github_graphql_url="https://api.github.com/graphql"),
        username=request.username,
        start_date=request.start_date,
        end_date=request.end_date,
        aggregation=request.aggregation,
        token=token,
        trend_range=request.trend_range,
        activity_scope=request.activity_scope,
    )
    svg = render_contribution_svg(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True)
    parser.add_argument("--aggregation", choices=["day", "week", "month"], default="week")
    parser.add_argument("--trend-periods", type=int, default=5)
    parser.add_argument("--heatmap-days", type=int, default=180)
    parser.add_argument("--activity-scope", choices=["all", "selected"], default="all")
    parser.add_argument("--output", type=Path, default=Path("gitpulse.svg"))
    args = parser.parse_args()
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        parser.error("GITHUB_TOKEN is required.")
    try:
        request = build_request(args, date.today())
        asyncio.run(generate(request, token, args.output))
    except (ValidationError, GitHubAPIError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

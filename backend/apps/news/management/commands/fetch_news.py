import json
from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand

from apps.news.services.rss_fetcher import FetchResult, fetch_all_sources


def _count_metric(result: FetchResult, key: str) -> int:
    value = result.get(key, 0)
    return value if isinstance(value, int) else 0


class Command(BaseCommand):
    help = "Fetch and filter news from active RSS sources"

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--json", action="store_true", help="Print machine-readable results")

    def handle(self, *args: Any, **options: Any) -> None:
        if not options["json"]:
            self.stdout.write("Starting RSS fetching...")

        results = fetch_all_sources()

        metrics = (
            "fetched",
            "accepted",
            "rejected",
            "skipped",
            "duplicates",
            "created",
            "saved",
            "errors",
        )
        totals: dict[str, int | None] = {
            key: sum(_count_metric(result, key) for result in results) for key in metrics
        }
        totals["new_articles"] = totals["saved"] or 0
        totals["sources"] = sum("source" in r for r in results)
        totals["failed_sources"] = sum(r["status"] == "failed" for r in results)
        totals["partial_sources"] = sum(r["status"] == "partial" for r in results)
        totals["run_id"] = results[0].get("run_id") if results else None
        if options["json"]:
            self.stdout.write(
                json.dumps({"sources": results, "totals": totals}, ensure_ascii=False)
            )
            return

        for result in results:
            if result["status"] in ("success", "partial"):
                style = self.style.WARNING if result["status"] == "partial" else self.style.SUCCESS
                self.stdout.write(
                    style(
                        f"{result['source']}: "
                        f"{result['created']} saved, "
                        f"{result['rejected']} rejected, "
                        f"{result['duplicates']} duplicates, "
                        f"{result['errors']} errors"
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f"{result.get('source', 'RSS')}: "
                        f"{result.get('error', result.get('reason', result['status']))}"
                    )
                )

        self.stdout.write(f"RSS fetching completed. Totals: {totals}")

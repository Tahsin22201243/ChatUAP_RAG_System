from django.core.management.base import BaseCommand

from chat.kb import KB_PATH, build_kb


class Command(BaseCommand):
    help = "Rebuild data/knowledge.json from data/RAG_Defence.xlsx"

    def handle(self, *args, **options):
        rows, kept = build_kb()
        self.stdout.write(self.style.SUCCESS(
            f"{rows} rows read -> {kept} unique entries saved to {KB_PATH}"
        ))

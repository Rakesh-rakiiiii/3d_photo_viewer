from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Pre-download TripoSR model weights so the first upload doesn't time out."

    def handle(self, *args, **options):
        from ai_engine import reconstruct

        self.stdout.write("Downloading / loading TripoSR weights (this may take a while)...")
        message = reconstruct.download_weights()
        self.stdout.write(self.style.SUCCESS(message))

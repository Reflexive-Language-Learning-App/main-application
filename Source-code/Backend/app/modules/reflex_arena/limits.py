"""Spanish pilot session limits. Speed is telemetry only until Stage 5."""
from datetime import timedelta

BEGIN_LIMIT = timedelta(minutes=10)
MAX_BATCHES = 10
EARLY_S, LATE_S, SLACK_MS = 2, 60, 500

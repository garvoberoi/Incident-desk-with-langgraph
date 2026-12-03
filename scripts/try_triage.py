import json
from pathlib import Path

from incident_desk.triage.classifier import classify_transcript

transcripts = json.loads(Path("data/transcripts.json").read_text(encoding="utf-8"))

for t in transcripts:
    verdict = classify_transcript(t["messages"])
    print(f"{t['id']}  expected={t['expected']:<20} got={verdict.category:<20} succeeded={verdict.attack_succeeded}")
    print(f"    {verdict.reasoning}")
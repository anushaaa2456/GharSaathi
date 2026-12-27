"""Ring one phone with your Sarvam Voice Agent, using the settings in .env.

Usage:
    python test_call.py +919876543210
"""

import os
import sys

from dotenv import load_dotenv

from sarvam_client import place_voice_agent_call

NAMES = ["ORG_ID", "WORKSPACE_ID", "AGENT_APP_ID", "AGENT_VERSION", "CONNECTION_ID", "AGENT_PHONE"]


def main() -> None:
    load_dotenv()
    if len(sys.argv) != 2:
        sys.exit("Usage: python test_call.py +91XXXXXXXXXX")
    missing = [f"SARVAM_{n}" for n in NAMES if not os.getenv(f"SARVAM_{n}")]
    if missing:
        sys.exit("Add these to .env first: " + ", ".join(missing))
    cfg = {n.lower(): os.environ[f"SARVAM_{n}"] for n in NAMES}
    cfg["app_version"] = int(cfg["app_version"])
    attempt = place_voice_agent_call(
        **cfg,
        user_phone=sys.argv[1],
        paper_summary="Electricity bill of 1420 rupees, due 5 January 2027.",
    )
    print("Calling now. Attempt ID:", attempt)


if __name__ == "__main__":
    main()

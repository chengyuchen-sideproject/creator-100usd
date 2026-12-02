import json
import os
import sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "automation" / "published_state.json"
QUEUE_FILE = ROOT / "content" / "social" / "social_queue.json"
SITE_URL = "https://chengyuchen-sideproject.github.io/creator-100usd/"
GUMROAD_URL = os.getenv("GUMROAD_URL", SITE_URL + "#pricing").strip() or (SITE_URL + "#pricing")


def load_state():
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    user_id = os.getenv("THREADS_USER_ID", "").strip()
    token = os.getenv("THREADS_ACCESS_TOKEN", "").strip()

    if not user_id or not token:
        print("[Threads] THREADS_USER_ID or THREADS_ACCESS_TOKEN not set. Skipping.")
        return

    state = load_state()
    published = set(state.get("threads", []))
    queue = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))

    # Prioritize Traditional Chinese posts on Threads first, then English
    ordered = [q for q in queue if q.get("lang") == "zh-TW"] + [q for q in queue if q.get("lang") != "zh-TW"]
    target = next((item for item in ordered if item["id"] not in published), None)
    if not target:
        print("[Threads] Completed full 30-day cycle! Resetting queue for Evergreen loop.")
        state["threads"] = []
        target = ordered[0]

    for item in [target]:
        text = item["text"].replace("{{SITE_URL}}", SITE_URL).replace("{{GUMROAD_URL}}", GUMROAD_URL)

        # Step 1: Create media container
        create_resp = requests.post(
            f"https://graph.threads.net/v1.0/{user_id}/threads",
            data={"media_type": "TEXT", "text": text, "access_token": token},
            timeout=30,
        )
        if create_resp.status_code != 200:
            print(f"[Threads] Create container failed: {create_resp.text}")
            if "5258005" in create_resp.text:
                print(
                    "[Threads] Action required: Meta error_subcode 5258005 (API access blocked). "
                    "Check Meta Developer App status / Threads permissions and update THREADS_ACCESS_TOKEN secret."
                )
            sys.exit(1)
        creation_id = create_resp.json().get("id")

        # Step 2: Publish container
        pub_resp = requests.post(
            f"https://graph.threads.net/v1.0/{user_id}/threads_publish",
            data={"creation_id": creation_id, "access_token": token},
            timeout=30,
        )
        if pub_resp.status_code == 200:
            print(f"[Threads] Published {item['id']} -> {pub_resp.json().get('id')}")
            state.setdefault("threads", []).append(item["id"])
            save_state(state)
        else:
            print(f"[Threads] Publish failed: {pub_resp.text}")
            sys.exit(1)
        return

    print("[Threads] All queued posts already published.")


if __name__ == "__main__":
    main()

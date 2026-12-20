import json
import os
import sys
import time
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

    batch_count = max(1, min(10, int(os.getenv("THREADS_BATCH_COUNT", "1").strip() or "1")))
    published_now = 0

    for idx in range(batch_count):
        published = set(state.get("threads", []))
        # Prioritize Traditional Chinese posts on Threads first, then English
        ordered = [q for q in queue if q.get("lang") == "zh-TW"] + [q for q in queue if q.get("lang") != "zh-TW"]
        target = next((item for item in ordered if item["id"] not in published), None)
        if not target:
            print("[Threads] Completed full 30-day cycle! Resetting queue for Evergreen loop.")
            state["threads"] = []
            target = ordered[0]

        item = target
        text = item["text"].replace("{{SITE_URL}}", SITE_URL).replace("{{GUMROAD_URL}}", GUMROAD_URL)
        image_url = item.get("image_url", "").strip()
        if image_url:
            image_url = image_url.replace("{{SITE_URL}}", SITE_URL)

        # Step 1: Create media container (TEXT or IMAGE meme) with transient retry
        payload = {"text": text, "access_token": token}
        if image_url:
            payload["media_type"] = "IMAGE"
            payload["image_url"] = image_url
        else:
            payload["media_type"] = "TEXT"

        create_resp = None
        for attempt in range(1, 4):
            create_resp = requests.post(
                f"https://graph.threads.net/v1.0/{user_id}/threads",
                data=payload,
                timeout=30,
            )
            if create_resp.status_code == 200:
                break
            is_transient = '"is_transient":true' in create_resp.text.replace(" ", "") or create_resp.status_code >= 500
            if is_transient and attempt < 3:
                wait_sec = attempt * 6
                print(f"[Threads] Transient error on attempt {attempt}/3 ({create_resp.status_code}), retrying in {wait_sec}s...")
                time.sleep(wait_sec)
                continue
            break

        if create_resp.status_code != 200:
            print(f"[Threads] Create container failed: {create_resp.text}")
            if "5258005" in create_resp.text:
                print(
                    "[Threads] Action required: Meta error_subcode 5258005 (API access blocked). "
                    "Check Meta Developer App status / Threads permissions and update THREADS_ACCESS_TOKEN secret."
                )
            sys.exit(1)
        creation_id = create_resp.json().get("id")

        # Give Meta time to fetch & process the image container before publishing
        if image_url:
            for poll in range(1, 7):
                time.sleep(5)
                try:
                    status_resp = requests.get(
                        f"https://graph.threads.net/v1.0/{creation_id}",
                        params={"fields": "status,error_message", "access_token": token},
                        timeout=15,
                    )
                    if status_resp.status_code == 200:
                        st = status_resp.json().get("status", "")
                        if st == "FINISHED":
                            break
                        if st == "ERROR":
                            print(f"[Threads] Container processing error: {status_resp.text}")
                            break
                        print(f"[Threads] Container status={st} (poll {poll}/6), waiting...")
                except Exception as exc:
                    print(f"[Threads] Status poll warning: {exc}")

        # Step 2: Publish container with retry for transient/4279009 propagation delays
        pub_resp = None
        for attempt in range(1, 4):
            pub_resp = requests.post(
                f"https://graph.threads.net/v1.0/{user_id}/threads_publish",
                data={"creation_id": creation_id, "access_token": token},
                timeout=30,
            )
            if pub_resp.status_code == 200:
                break
            retryable = (
                "4279009" in pub_resp.text
                or '"is_transient":true' in pub_resp.text.replace(" ", "")
                or pub_resp.status_code >= 500
            )
            if retryable and attempt < 3:
                wait_sec = attempt * 8
                print(f"[Threads] Publish attempt {attempt}/3 failed ({pub_resp.status_code}), retrying in {wait_sec}s...")
                time.sleep(wait_sec)
                continue
            break

        if pub_resp.status_code == 200:
            print(f"[Threads] Published ({idx + 1}/{batch_count}) {item['id']} -> {pub_resp.json().get('id')}")
            state.setdefault("threads", []).append(item["id"])
            save_state(state)
            published_now += 1
        else:
            print(f"[Threads] Publish failed: {pub_resp.text}")
            sys.exit(1)

        if idx < batch_count - 1:
            time.sleep(8)

    if published_now == 0:
        print("[Threads] All queued posts already published.")


if __name__ == "__main__":
    main()

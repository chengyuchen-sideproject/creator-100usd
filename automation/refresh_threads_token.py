import os
import requests

TOKEN = os.getenv("THREADS_ACCESS_TOKEN", "").strip()


def main():
    if not TOKEN:
        print("[Threads Refresh] THREADS_ACCESS_TOKEN not set. Skipping.")
        return

    resp = requests.get(
        "https://graph.threads.net/refresh_access_token",
        params={"grant_type": "th_refresh_token", "access_token": TOKEN},
        timeout=20,
    )
    if resp.status_code == 200:
        data = resp.json()
        days = int(data.get("expires_in", 0)) // 86400
        print(f"[Threads Refresh] Token is healthy and refreshed (~{days} days remaining).")
    else:
        print(f"[Threads Refresh] Notice ({resp.status_code}): {resp.text}")


if __name__ == "__main__":
    main()

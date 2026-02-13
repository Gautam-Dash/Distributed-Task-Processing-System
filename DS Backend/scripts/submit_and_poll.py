import time
import json
import httpx

API = "http://127.0.0.1:8000"

def main():
    with httpx.Client() as client:
        try:
            resp = client.post(f"{API}/jobs", json={"type": "sleep", "payload": {"seconds": 1}})
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            print("Request failed:", exc.response.status_code)
            try:
                print(exc.response.text)
            except Exception:
                pass
            return

        job_id = resp.json().get("job_id")
        print("Submitted job_id:", job_id)

        for i in range(30):
            time.sleep(1)
            r = client.get(f"{API}/jobs/{job_id}")
            if r.status_code != 200:
                print("Error fetching job:", r.status_code, r.text)
                continue
            data = r.json()
            status = data.get("status")
            print(f"[{i+1}] status={status}")
            if status in ("SUCCESS", "FAILED"):
                print("Final job data:")
                print(json.dumps(data, indent=2))
                return

        print("Timed out waiting for job to complete")

if __name__ == '__main__':
    main()

import os, time, requests

# TikTok Content Posting API (Direct Post - inbox/video)
# Requer: app aprovado + access_token com scope video.publish / video.upload
# Fluxo: init -> upload (PUT) -> (poll)

BASE = "https://open.tiktokapis.com/v2"


def publicar(video_path, title, privacy_level=None):
    token = os.environ["TIKTOK_ACCESS_TOKEN"]
    privacy = privacy_level or os.getenv("TIKTOK_PRIVACY", "SELF_ONLY")
    video_size = os.path.getsize(video_path)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}

    init_payload = {
        "post_info": {
            "title": title[:2200],
            "privacy_level": privacy,
            "disable_duet": False,
            "disable_comment": False,
            "disable_stitch": False,
        },
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": video_size,
            "chunk_size": video_size,
            "total_chunk_count": 1,
        },
    }
    r = requests.post(f"{BASE}/post/publish/video/init/", headers=headers, json=init_payload, timeout=60)
    r.raise_for_status()
    data = r.json().get("data", {})
    upload_url = data.get("upload_url")
    publish_id = data.get("publish_id")
    if not upload_url:
        raise RuntimeError(f"TikTok init falhou: {r.text}")

    # upload
    with open(video_path, "rb") as f:
        up = requests.put(upload_url, data=f, headers={
            "Content-Type": "video/mp4",
            "Content-Range": f"bytes 0-{video_size-1}/{video_size}",
        }, timeout=300)
    up.raise_for_status()
    print("TikTok upload ok, publish_id:", publish_id)

    # status
    for _ in range(20):
        s = requests.post(f"{BASE}/post/publish/status/fetch/", headers=headers,
                          json={"publish_id": publish_id}, timeout=30)
        if s.ok:
            st = s.json().get("data", {}).get("status")
            print("TikTok status:", st)
            if st in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX"):
                break
            if st == "FAILED":
                raise RuntimeError(f"TikTok falhou: {s.text}")
        time.sleep(10)

    return {"platform": "tiktok", "publish_id": publish_id}

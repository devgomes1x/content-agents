import os, time, requests

# Instagram Reels via Graph API (Content Publishing API)
# Requer: IG_USER_ID + IG_ACCESS_TOKEN (conta Business/Creator conectada a Página)
# Requer: video_url PUBLICAMENTE acessível (Meta faz o fetch do arquivo)

GRAPH = "https://graph.facebook.com/v21.0"


def publicar(video_url, caption, thumb_offset_ms=0, share_to_feed=True):
    ig_user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]

    # 1) cria container
    r = requests.post(f"{GRAPH}/{ig_user_id}/media", data={
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": str(share_to_feed).lower(),
        "thumb_offset": thumb_offset_ms,
        "access_token": token,
    }, timeout=60)
    r.raise_for_status()
    creation_id = r.json()["id"]
    print("IG container:", creation_id)

    # 2) poll status
    for _ in range(30):
        s = requests.get(f"{GRAPH}/{creation_id}", params={
            "fields": "status_code,status", "access_token": token
        }, timeout=30).json()
        code = s.get("status_code")
        print("IG status:", code)
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Instagram falhou: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("Timeout aguardando processamento do Instagram")

    # 3) publish
    p = requests.post(f"{GRAPH}/{ig_user_id}/media_publish", data={
        "creation_id": creation_id, "access_token": token
    }, timeout=60)
    p.raise_for_status()
    media_id = p.json().get("id")
    print("Instagram publicado, media_id:", media_id)
    return {"platform": "instagram", "id": media_id}

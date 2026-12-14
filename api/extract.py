from http.server import BaseHTTPRequestHandler
import json
import os
import re
import requests
import yt_dlp

DEFAULT_FB_COOKIE = (
    "ps_n=1; vpd=v1%3B721x431x2.5062501430511475;"
    " m_pixel_ratio=2.5062501430511475; locale=en_US;"
    " fbl_st=100632990%3BT%3A29903996;"
    " xs=48%3A5w3iIuujktHh7A%3A2%3A1794239770%3A-1%3A-1; ps_l=1;"
    " wl_cbv=v2%3Bclient_version%3A3352%3Btimestamp%3A1794239776;"
    " fr=0sX3CysKpNrMF6OGR.AWddjrUc6uPNp3nA3BKhU5OLcVzi_7kDrs3N4sc1x_ACGwL_YGI.Bq8ezv..AAA.0.0.Bq8e0i.AWe42gW3x-uAkjiVwnnDh4XRwzI;"
    " pas=100066820252343%3AMoyuxiGxKS; c_user=100066820252343;"
    " sb=7-zxal3EGkHYdLXW-vnnIs73; wd=431x958;"
    " datr=7-zxajVi9BoC6QTR5HTBeBg7"
)


def prepare_fb_cookie_file(cookie_str):
    cookie_path = "/tmp/temp_fb_cookie.txt"
    with open(cookie_path, "w", encoding="utf-8") as f:
        f.write("# Netscape HTTP Cookie File\n")
        for item in cookie_str.split(";"):
            if "=" in item:
                try:
                    name, value = item.strip().split("=", 1)
                    f.write(
                        f".facebook.com\tTRUE\t/\tFALSE\t0\t{name.strip()}\t{value.strip()}\n"
                    )
                except ValueError:
                    continue
    return cookie_path


def extract_yt_video_id(url):
    patterns = [r"(?:v=|\/shorts\/|youtu\.be\/|\/embed\/|\/live\/)([0-9A-Za-z_-]{11})"]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def pick_streams(info):
    formats = [f for f in (info.get("formats") or []) if f.get("url")]
    full_url = None
    video_only_url = None
    audio_url = None

    prog_avc = [
        f for f in formats
        if f.get("ext") == "mp4"
        and f.get("vcodec") not in (None, "none")
        and f.get("acodec") not in (None, "none")
        and ("avc1" in str(f.get("vcodec", "")) or "avc" in str(f.get("vcodec", "")))
    ]
    prog_any = [
        f for f in formats
        if f.get("vcodec") not in (None, "none")
        and f.get("acodec") not in (None, "none")
    ]

    if prog_avc:
        full_url = prog_avc[-1].get("url")
    elif prog_any:
        full_url = prog_any[-1].get("url")
    elif info.get("url"):
        full_url = info.get("url")
    elif formats:
        full_url = formats[-1].get("url")

    video_only = [
        f for f in formats
        if f.get("vcodec") not in (None, "none")
        and f.get("acodec") in (None, "none")
    ]
    if video_only:
        mp4_vo = [f for f in video_only if f.get("ext") == "mp4"]
        video_only_url = (mp4_vo[-1] if mp4_vo else video_only[-1]).get("url")
    else:
        video_only_url = full_url

    audio_only = [
        f for f in formats
        if (f.get("vcodec") in (None, "none"))
        and f.get("acodec") not in (None, "none")
    ]
    if audio_only:
        m4a_ao = [f for f in audio_only if f.get("ext") in ("m4a", "mp3")]
        audio_url = (m4a_ao[-1] if m4a_ao else audio_only[-1]).get("url")
    else:
        audio_url = full_url

    return full_url, video_only_url, audio_url


def fetch_youtube_apis(yt_url):
    video_id = extract_yt_video_id(yt_url)
    clean_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else yt_url
    title = "YouTube Video"
    thumbnail = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg" if video_id else ""

    try:
        oembed = requests.get(
            f"https://www.youtube.com/oembed?url={clean_url}&format=json", timeout=6
        ).json()
        if oembed.get("title"):
            title = oembed["title"]
    except Exception:
        pass

    # Cobalt instances
    cobalt_urls = [
        "https://api.cobalt.tools/",
        "https://cobalt-api.kwiatekmiki.com/",
        "https://cobalt.api.timelessnesses.me/",
    ]
    c_headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0",
    }
    for base in cobalt_urls:
        try:
            r = requests.post(
                base,
                headers=c_headers,
                json={"url": clean_url, "videoQuality": "720", "downloadMode": "auto"},
                timeout=8,
            )
            if r.status_code == 200 and r.json().get("url"):
                u = r.json()["url"]
                return {
                    "title": title,
                    "thumbnail": thumbnail,
                    "full_video_url": u,
                    "video_only_url": u,
                    "audio_url": u,
                }
        except Exception:
            continue

    # Piped instances
    if video_id:
        for p_api in ["https://pipedapi.kavin.rocks", "https://pipedapi.tokhmi.xyz"]:
            try:
                pr = requests.get(f"{p_api}/streams/{video_id}", timeout=7)
                if pr.status_code == 200:
                    pd = pr.json()
                    vs = [s for s in (pd.get("videoStreams") or []) if s.get("url")]
                    aus = [s for s in (pd.get("audioStreams") or []) if s.get("url")]
                    if vs:
                        full_u = vs[0]["url"]
                        mute_u = next((s["url"] for s in vs if s.get("videoOnly")), full_u)
                        aud_u = aus[0]["url"] if aus else full_u
                        return {
                            "title": pd.get("title", title),
                            "thumbnail": pd.get("thumbnailUrl", thumbnail),
                            "full_video_url": full_u,
                            "video_only_url": mute_u,
                            "audio_url": aud_u,
                        }
            except Exception:
                continue

    return None


class handler(BaseHTTPRequestHandler):
    def send_json(self, status_code, payload):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode("utf-8"))

    def do_POST(self):
        cookie_file = None
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            data = json.loads(body)
            raw_url = data.get("url", "").strip()

            if not raw_url:
                return self.send_json(400, {"error": "Please enter a valid video URL."})

            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                )
            }

            final_url = raw_url
            if any(k in raw_url for k in ("facebook.com/share/", "fb.watch", "facebook.com/reel/")):
                try:
                    final_url = requests.get(
                        raw_url, headers=headers, allow_redirects=True, timeout=10
                    ).url
                except Exception:
                    final_url = raw_url

            if "checkpoint" in final_url:
                return self.send_json(403, {"error": "Facebook checkpoint triggered."})

            is_fb = "facebook.com" in final_url or "fb.watch" in final_url
            is_yt = "youtube.com" in final_url or "youtu.be" in final_url

            if is_fb:
                cookie_file = prepare_fb_cookie_file(os.environ.get("FB_COOKIE", DEFAULT_FB_COOKIE))
                with yt_dlp.YoutubeDL({
                    "cookiefile": cookie_file,
                    "http_headers": headers,
                    "nocheckcertificate": True,
                    "quiet": True,
                    "skip_download": True,
                }) as ydl:
                    info = ydl.extract_info(final_url, download=False)
                    full_u, vo_u, au_u = pick_streams(info)
                    if full_u or vo_u or au_u:
                        return self.send_json(200, {
                            "title": info.get("title", "Facebook Video"),
                            "thumbnail": info.get("thumbnail", ""),
                            "full_video_url": full_u,
                            "video_only_url": vo_u,
                            "audio_url": au_u,
                        })

            if is_yt:
                # Try yt-dlp with mobile clients first
                for client_list in [["android_vr", "ios"], ["mweb", "tv_embedded"]]:
                    try:
                        with yt_dlp.YoutubeDL({
                            "http_headers": headers,
                            "nocheckcertificate": True,
                            "quiet": True,
                            "skip_download": True,
                            "extractor_args": {"youtube": {"player_client": client_list}},
                        }) as ydl:
                            info = ydl.extract_info(final_url, download=False)
                            full_u, vo_u, au_u = pick_streams(info)
                            if full_u or vo_u or au_u:
                                return self.send_json(200, {
                                    "title": info.get("title", "YouTube Video"),
                                    "thumbnail": info.get("thumbnail", ""),
                                    "full_video_url": full_u,
                                    "video_only_url": vo_u,
                                    "audio_url": au_u,
                                })
                    except Exception:
                        continue

                # Try external APIs
                api_res = fetch_youtube_apis(final_url)
                if api_res:
                    return self.send_json(200, api_res)

                return self.send_json(
                    503,
                    {
                        "error": (
                            "YouTube blocked direct stream extraction on Vercel cloud IPs "
                            "(PO token required) and fallback APIs did not respond for this link."
                        )
                    },
                )

            return self.send_json(400, {"error": "Unsupported URL. Use YouTube or Facebook."})

        except Exception as e:
            return self.send_json(500, {"error": str(e)})

        finally:
            if cookie_file and os.path.exists(cookie_file):
                os.remove(cookie_file)

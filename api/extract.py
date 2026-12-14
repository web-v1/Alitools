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


def prepare_cookie_file(cookie_str, domain, filename):
    cookie_path = f"/tmp/{filename}"
    with open(cookie_path, "w", encoding="utf-8") as f:
        f.write("# Netscape HTTP Cookie File\n")
        for item in cookie_str.split(";"):
            if "=" in item:
                try:
                    name, value = item.strip().split("=", 1)
                    f.write(
                        f"{domain}\tTRUE\t/\tFALSE\t0\t{name.strip()}\t{value.strip()}\n"
                    )
                except ValueError:
                    continue
    return cookie_path


def extract_yt_video_id(url):
    patterns = [
        r"(?:v=|\/shorts\/|youtu\.be\/|\/embed\/|\/live\/)([0-9A-Za-z_-]{11})",
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def pick_streams(info):
    formats = info.get("formats") or []
    full_url = None
    video_only_url = None
    audio_url = None

    progressive_avc_mp4 = [
        f for f in formats
        if f.get("url")
        and f.get("ext") == "mp4"
        and f.get("vcodec") not in (None, "none")
        and f.get("acodec") not in (None, "none")
        and ("avc1" in str(f.get("vcodec", "")) or "avc" in str(f.get("vcodec", "")))
    ]
    if progressive_avc_mp4:
        full_url = progressive_avc_mp4[-1].get("url")
    else:
        progressive_any = [
            f for f in formats
            if f.get("url")
            and f.get("vcodec") not in (None, "none")
            and f.get("acodec") not in (None, "none")
        ]
        if progressive_any:
            full_url = progressive_any[-1].get("url")
        elif info.get("url"):
            full_url = info.get("url")

    video_only = [
        f for f in formats
        if f.get("url")
        and f.get("vcodec") not in (None, "none")
        and f.get("acodec") in (None, "none")
    ]
    if video_only:
        mp4_vo = [f for f in video_only if f.get("ext") == "mp4"]
        video_only_url = (mp4_vo[-1] if mp4_vo else video_only[-1]).get("url")

    audio_only = [
        f for f in formats
        if f.get("url")
        and (f.get("vcodec") in (None, "none"))
        and f.get("acodec") not in (None, "none")
    ]
    if audio_only:
        m4a_ao = [f for f in audio_only if f.get("ext") in ("m4a", "mp3")]
        audio_url = (m4a_ao[-1] if m4a_ao else audio_only[-1]).get("url")

    return full_url, video_only_url, audio_url


def fetch_youtube_via_fallback(yt_url):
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

    # 1. Cobalt APIs
    cobalt_instances = [
        "https://api.cobalt.tools/",
        "https://cobalt-api.kwiatekmiki.com/",
        "https://cobalt.api.timelessnesses.me/",
        "https://shizuku.api.cobalt.tools/",
    ]
    headers_cobalt = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0",
    }

    for api_base in cobalt_instances:
        try:
            res_full = requests.post(
                api_base,
                headers=headers_cobalt,
                json={
                    "url": clean_url,
                    "videoQuality": "720",
                    "youtubeVideoCodec": "h264",
                    "downloadMode": "auto",
                },
                timeout=9,
            )
            if res_full.status_code == 200:
                data_full = res_full.json()
                full_url = data_full.get("url")
                if full_url:
                    mute_url = full_url
                    audio_url = full_url
                    try:
                        r_mute = requests.post(
                            api_base,
                            headers=headers_cobalt,
                            json={
                                "url": clean_url,
                                "videoQuality": "720",
                                "youtubeVideoCodec": "h264",
                                "downloadMode": "mute",
                            },
                            timeout=7,
                        ).json()
                        if r_mute.get("url"):
                            mute_url = r_mute["url"]
                    except Exception:
                        pass

                    try:
                        r_aud = requests.post(
                            api_base,
                            headers=headers_cobalt,
                            json={
                                "url": clean_url,
                                "audioFormat": "mp3",
                                "downloadMode": "audio",
                            },
                            timeout=7,
                        ).json()
                        if r_aud.get("url"):
                            audio_url = r_aud["url"]
                    except Exception:
                        pass

                    return {
                        "title": title,
                        "thumbnail": thumbnail,
                        "full_video_url": full_url,
                        "video_only_url": mute_url,
                        "audio_url": audio_url,
                    }
        except Exception:
            continue

    # 2. Piped APIs
    if video_id:
        piped_instances = [
            "https://pipedapi.kavin.rocks",
            "https://pipedapi.tokhmi.xyz",
            "https://pipedapi.moomoo.me",
            "https://api-piped.mha.fi",
        ]
        for p_api in piped_instances:
            try:
                p_res = requests.get(f"{p_api}/streams/{video_id}", timeout=8)
                if p_res.status_code == 200:
                    p_data = p_res.json()
                    title = p_data.get("title", title)
                    thumbnail = p_data.get("thumbnailUrl", thumbnail)

                    v_streams = p_data.get("videoStreams") or []
                    a_streams = p_data.get("audioStreams") or []

                    prog_mp4 = [
                        s for s in v_streams
                        if not s.get("videoOnly") and "mp4" in str(s.get("mimeType", ""))
                    ]
                    mute_mp4 = [
                        s for s in v_streams
                        if s.get("videoOnly") and "mp4" in str(s.get("mimeType", ""))
                    ]

                    full_url = prog_mp4[0]["url"] if prog_mp4 else (v_streams[0]["url"] if v_streams else None)
                    mute_url = mute_mp4[0]["url"] if mute_mp4 else full_url
                    audio_url = a_streams[0]["url"] if a_streams else full_url

                    if full_url:
                        return {
                            "title": title,
                            "thumbnail": thumbnail,
                            "full_video_url": full_url,
                            "video_only_url": mute_url,
                            "audio_url": audio_url,
                        }
            except Exception:
                continue

        # 3. Invidious APIs
        invidious_instances = [
            "https://inv.nadeko.net",
            "https://invidious.nerdvpn.de",
            "https://yt.artemislena.eu",
        ]
        for inv_api in invidious_instances:
            try:
                inv_res = requests.get(f"{inv_api}/api/v1/videos/{video_id}", timeout=8)
                if inv_res.status_code == 200:
                    inv_data = inv_res.json()
                    title = inv_data.get("title", title)
                    fmt_streams = inv_data.get("formatStreams") or []
                    adaptive_fmts = inv_data.get("adaptiveFormats") or []

                    full_url = fmt_streams[-1]["url"] if fmt_streams else None
                    mute_list = [f for f in adaptive_fmts if str(f.get("type", "")).startswith("video/mp4") and not f.get("audioQuality")]
                    aud_list = [f for f in adaptive_fmts if str(f.get("type", "")).startswith("audio/")]

                    mute_url = mute_list[-1]["url"] if mute_list else full_url
                    audio_url = aud_list[-1]["url"] if aud_list else full_url

                    if full_url:
                        return {
                            "title": title,
                            "thumbnail": thumbnail,
                            "full_video_url": full_url,
                            "video_only_url": mute_url,
                            "audio_url": audio_url,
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
            if (
                "facebook.com/share/" in raw_url
                or "fb.watch" in raw_url
                or "facebook.com/reel/" in raw_url
            ):
                try:
                    resp = requests.get(
                        raw_url, headers=headers, allow_redirects=True, timeout=10
                    )
                    final_url = resp.url
                except Exception:
                    final_url = raw_url

            if "checkpoint" in final_url:
                return self.send_json(
                    403,
                    {"error": "Facebook triggered a security checkpoint. Update cookies."},
                )

            is_fb = "facebook.com" in final_url or "fb.watch" in final_url
            is_yt = "youtube.com" in final_url or "youtu.be" in final_url

            ydl_opts = {
                "http_headers": headers,
                "nocheckcertificate": True,
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
            }

            if is_fb:
                cookie_str = os.environ.get("FB_COOKIE", DEFAULT_FB_COOKIE)
                cookie_file = prepare_cookie_file(cookie_str, ".facebook.com", "temp_fb_cookie.txt")
                ydl_opts["cookiefile"] = cookie_file

            if is_yt:
                ydl_opts["extractor_args"] = {
                    "youtube": {
                        "player_client": ["android_vr", "ios", "mweb", "tv_embedded"]
                    }
                }
                yt_cookie = os.environ.get("YT_COOKIE", "").strip()
                if yt_cookie:
                    cookie_file = prepare_cookie_file(yt_cookie, ".youtube.com", "temp_yt_cookie.txt")
                    ydl_opts["cookiefile"] = cookie_file

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(final_url, download=False)
                    full_video_url, video_only_url, audio_url = pick_streams(info)

                    if full_video_url or video_only_url or audio_url:
                        return self.send_json(
                            200,
                            {
                                "title": info.get("title", "Downloaded Media"),
                                "thumbnail": info.get("thumbnail", ""),
                                "full_video_url": full_video_url,
                                "video_only_url": video_only_url,
                                "audio_url": audio_url,
                            },
                        )
            except Exception as yt_err:
                if is_yt:
                    fallback_data = fetch_youtube_via_fallback(final_url)
                    if fallback_data:
                        return self.send_json(200, fallback_data)
                raise yt_err

            return self.send_json(
                400, {"error": "Could not extract downloadable streams for this link."}
            )

        except Exception as e:
            return self.send_json(500, {"error": str(e)})

        finally:
            if cookie_file and os.path.exists(cookie_file):
                os.remove(cookie_file)

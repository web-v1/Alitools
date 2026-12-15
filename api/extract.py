from http.server import BaseHTTPRequestHandler
import io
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
    elif info.get("url") and info.get("vcodec") != "none" and info.get("acodec") != "none":
        full_url = info.get("url")

    video_only = [
        f for f in formats
        if f.get("vcodec") not in (None, "none")
        and f.get("acodec") in (None, "none")
    ]
    if video_only:
        mp4_vo = [
            f for f in video_only
            if f.get("ext") == "mp4" and "avc1" in str(f.get("vcodec", ""))
        ] or [f for f in video_only if f.get("ext") == "mp4"]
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


def _unquote_fb_url(raw):
    if not raw:
        return ""
    try:
        s = raw.encode("utf-8").decode("unicode_escape")
    except Exception:
        s = raw
    return s.replace("\\/", "/").replace("&amp;", "&").strip()


def direct_fb_scrape(fb_url, headers, cookie_str):
    urls_to_try = [fb_url]
    if "www.facebook.com" in fb_url:
        urls_to_try.append(fb_url.replace("www.facebook.com", "m.facebook.com"))
        urls_to_try.append(fb_url.replace("www.facebook.com", "mbasic.facebook.com"))
    elif "facebook.com" in fb_url:
        if "m.facebook.com" not in fb_url:
            urls_to_try.append(fb_url.replace("facebook.com", "m.facebook.com"))
        if "mbasic.facebook.com" not in fb_url:
            urls_to_try.append(fb_url.replace("facebook.com", "mbasic.facebook.com"))

    req_headers = dict(headers)
    if cookie_str:
        req_headers["Cookie"] = cookie_str

    hd_url = None
    sd_url = None
    found_urls = []
    title = "Facebook Video"
    thumb = ""

    for target_url in urls_to_try:
        try:
            resp = requests.get(target_url, headers=req_headers, allow_redirects=True, timeout=12)
            html = resp.text or ""
            if not html:
                continue

            if title == "Facebook Video":
                title_m = re.search(r'<meta\s+(?:property|name)="og:title"\s+content="([^"]+)"', html)
                if title_m and title_m.group(1).strip():
                    title = title_m.group(1).strip()

            if not thumb:
                thumb_m = re.search(r'<meta\s+(?:property|name)="og:image"\s+content="([^"]+)"', html)
                if thumb_m and thumb_m.group(1).strip():
                    thumb = _unquote_fb_url(thumb_m.group(1))

            for pat in (r'"playable_url_quality_hd"\s*:\s*"([^"]+)"', r'"browser_native_hd_url"\s*:\s*"([^"]+)"', r'"hd_src"\s*:\s*"([^"]+)"'):
                m = re.search(pat, html)
                if m and m.group(1):
                    u = _unquote_fb_url(m.group(1))
                    if u.startswith("http") and not hd_url:
                        hd_url = u

            for pat in (r'"playable_url"\s*:\s*"([^"]+)"', r'"browser_native_sd_url"\s*:\s*"([^"]+)"', r'"sd_src"\s*:\s*"([^"]+)"'):
                m = re.search(pat, html)
                if m and m.group(1):
                    u = _unquote_fb_url(m.group(1))
                    if u.startswith("http") and not sd_url:
                        sd_url = u

            raw_matches = re.findall(r'https?:\\?/\\?/[^"\'\s<>]+?fbcdn\.net[^"\'\s<>]*', html)
            for rm in raw_matches:
                u = _unquote_fb_url(rm)
                if u.startswith("http") and (".mp4" in u or "video" in u) and u not in found_urls:
                    found_urls.append(u)

            if hd_url or sd_url or found_urls:
                break
        except Exception:
            continue

    best = hd_url or sd_url or (found_urls[-1] if found_urls else None)
    fallback_alt = sd_url or hd_url or (found_urls[0] if found_urls else best)

    if best:
        return {
            "title": title,
            "thumbnail": thumb,
            "full_video_url": best,
            "video_only_url": fallback_alt,
            "audio_url": best,
        }
    return None


def extract_facebook_media(final_url, headers):
    cookie_str = os.environ.get("FB_COOKIE", DEFAULT_FB_COOKIE)

    # 1. Try direct HTTP/JSON/HTML extraction first (avoids yt-dlp impersonation / parser breakage)
    scraped = direct_fb_scrape(final_url, headers, cookie_str)
    if scraped:
        return scraped

    # 2. Fallback to yt-dlp with cookie
    cookie_file = prepare_fb_cookie_file(cookie_str)
    last_err = None
    try:
        ydl_opts = {
            "cookiefile": cookie_file,
            "http_headers": headers,
            "nocheckcertificate": True,
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(final_url, download=False)
            full_u, vo_u, au_u = pick_streams(info)
            if full_u or vo_u or au_u:
                return {
                    "title": info.get("title", "Facebook Video"),
                    "thumbnail": info.get("thumbnail", ""),
                    "full_video_url": full_u,
                    "video_only_url": vo_u,
                    "audio_url": au_u,
                }
    except Exception as err:
        last_err = str(err)
    finally:
        if cookie_file and os.path.exists(cookie_file):
            try:
                os.remove(cookie_file)
            except Exception:
                pass

    if last_err:
        raise RuntimeError(f"Facebook extract failed: {last_err}")
    return None


def fetch_youtube_external_api(yt_url):
    api_url = os.environ.get("YT_API_URL", "").strip()
    api_key = os.environ.get("YT_API_KEY", "").strip()
    if not api_url or not api_key:
        return None

    api_url = api_url.split("?")[0].strip()

    video_id = extract_yt_video_id(yt_url)
    if not video_id:
        return None

    api_host = os.environ.get("YT_API_HOST", "").strip()
    if not api_host:
        api_host = re.sub(r"^https?://", "", api_url).split("/")[0]

    req_headers = {
        "x-rapidapi-key": api_key,
        "x-rapidapi-host": api_host,
    }

    try:
        resp = requests.get(
            api_url,
            headers=req_headers,
            params={
                "videoId": video_id,
                "urlAccess": "normal",
                "videos": "auto",
                "audios": "auto",
            },
            timeout=10,
        )
        if resp.status_code != 200:
            return None

        payload = resp.json()
        if str(payload.get("errorId", "")).lower() not in ("", "success"):
            return None

        title = payload.get("title") or "YouTube Video"

        thumbs = payload.get("thumbnails") or []
        thumb_urls = [t.get("url") for t in thumbs if isinstance(t, dict) and t.get("url")]
        thumbnail = (
            thumb_urls[-1]
            if thumb_urls
            else f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
        )

        videos_obj = payload.get("videos") or {}
        video_items = [
            v for v in (videos_obj.get("items") or [])
            if isinstance(v, dict) and v.get("url")
        ]

        def is_combined(v):
            if v.get("hasAudio") is True:
                return True
            mime = str(v.get("mimeType", "")).lower()
            return ("mp4a" in mime or "audio" in mime) and (
                "avc1" in mime or "vp9" in mime or "av01" in mime or "video" in mime
            )

        with_audio = [v for v in video_items if is_combined(v)]
        avc_with_audio = [
            v for v in with_audio
            if (str(v.get("extension", "")).lower() == "mp4" or "mp4" in str(v.get("mimeType", "")).lower())
            and "avc1" in str(v.get("mimeType", "")).lower()
        ]
        mp4_with_audio = [
            v for v in with_audio
            if str(v.get("extension", "")).lower() == "mp4"
            or "mp4" in str(v.get("mimeType", "")).lower()
        ]
        if avc_with_audio:
            full_url = avc_with_audio[0]["url"]
        elif mp4_with_audio:
            full_url = mp4_with_audio[0]["url"]
        elif with_audio:
            full_url = with_audio[0]["url"]
        else:
            full_url = None

        no_audio = [v for v in video_items if not is_combined(v)]
        vo_pool = no_audio if no_audio else video_items
        avc_vo = [
            v for v in vo_pool
            if (str(v.get("extension", "")).lower() == "mp4" or "mp4" in str(v.get("mimeType", "")).lower())
            and "avc1" in str(v.get("mimeType", "")).lower()
        ]
        mp4_vo = [
            v for v in vo_pool
            if str(v.get("extension", "")).lower() == "mp4"
            or "mp4" in str(v.get("mimeType", "")).lower()
        ]
        if avc_vo:
            video_only_url = avc_vo[0]["url"]
        elif mp4_vo:
            video_only_url = mp4_vo[0]["url"]
        elif vo_pool:
            video_only_url = vo_pool[0]["url"]
        else:
            video_only_url = None

        audios_obj = payload.get("audios") or {}
        audio_items = [
            a for a in (audios_obj.get("items") or [])
            if isinstance(a, dict) and a.get("url")
        ]
        clean_audios = [
            a for a in audio_items
            if "dubbed" not in str(a.get("xtags", "")).lower()
        ]
        audio_pool = clean_audios if clean_audios else audio_items
        m4a_items = [
            a for a in audio_pool
            if str(a.get("extension", "")).lower() in ("m4a", "mp3")
        ]
        if m4a_items:
            audio_url = m4a_items[-1]["url"]
        elif audio_pool:
            audio_url = audio_pool[-1]["url"]
        else:
            audio_url = None

        if full_url or video_only_url or audio_url:
            return {
                "title": title,
                "thumbnail": thumbnail,
                "full_video_url": full_url,
                "video_only_url": video_only_url,
                "audio_url": audio_url,
            }
    except Exception:
        return None

    return None


class handler(BaseHTTPRequestHandler):
    def send_json(self, status_code, payload):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode("utf-8"))

    def do_POST(self):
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
                        raw_url, headers=headers, allow_redirects=True, timeout=8
                    ).url
                except Exception:
                    final_url = raw_url

            if "checkpoint" in final_url:
                return self.send_json(403, {"error": "Facebook checkpoint triggered."})

            is_fb = "facebook.com" in final_url or "fb.watch" in final_url
            is_yt = "youtube.com" in final_url or "youtu.be" in final_url

            if is_fb:
                fb_result = extract_facebook_media(final_url, headers)
                if fb_result:
                    return self.send_json(200, fb_result)
                return self.send_json(502, {"error": "Could not extract Facebook video stream."})

            if is_yt:
                api_result = fetch_youtube_external_api(final_url)
                if api_result:
                    return self.send_json(200, api_result)

                return self.send_json(
                    503,
                    {
                        "error": (
                            "YouTube API extraction failed. Check YT_API_URL, YT_API_KEY, "
                            "and free plan quota on RapidAPI."
                        )
                    },
                )

            return self.send_json(400, {"error": "Unsupported URL. Use YouTube or Facebook."})

        except Exception as e:
            return self.send_json(500, {"error": str(e)})


def _run_wsgi(handler_cls, environ, start_response):
    method = environ.get("REQUEST_METHOD", "POST")
    path = environ.get("PATH_INFO", "/")
    qs = environ.get("QUERY_STRING", "")
    full_path = f"{path}?{qs}" if qs else path

    length = 0
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    body = environ["wsgi.input"].read(length) if length > 0 and environ.get("wsgi.input") else b""

    status_line = "200 OK"
    resp_headers = []
    out_buf = io.BytesIO()

    class _Adapter(handler_cls):
        def __init__(self, req_body, out):
            self.rfile = io.BytesIO(req_body)
            self.wfile = out
            self.headers = {}
            self.command = method
            self.path = full_path
            self.request_version = "HTTP/1.1"
            for k, v in environ.items():
                if k.startswith("HTTP_"):
                    h_name = k[5:].replace("_", "-").title()
                    self.headers[h_name] = v
            if environ.get("CONTENT_TYPE"):
                self.headers["Content-Type"] = environ["CONTENT_TYPE"]
            if environ.get("CONTENT_LENGTH"):
                self.headers["Content-Length"] = str(environ["CONTENT_LENGTH"])

        def send_response(self, code, message=None):
            nonlocal status_line
            reason = message or ("OK" if code == 200 else "Error")
            status_line = f"{code} {reason}"

        def send_header(self, keyword, value):
            resp_headers.append((keyword, str(value)))

        def end_headers(self):
            pass

    inst = _Adapter(body, out_buf)
    fn = getattr(inst, f"do_{method.upper()}", None)
    if callable(fn):
        fn()
    else:
        inst.send_response(405, "Method Not Allowed")
        inst.send_header("Content-Type", "text/plain")
        inst.end_headers()
        inst.wfile.write(b"Method Not Allowed")

    start_response(status_line, resp_headers)
    return [out_buf.getvalue()]


def app(environ, start_response):
    return _run_wsgi(handler, environ, start_response)

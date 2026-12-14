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

DEFAULT_YT_COOKIE_JSON = """[
    {
        "name": "SAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808281.782
    },
    {
        "name": "VISITOR_PRIVACY_METADATA",
        "value": "CgJOUBIEGgAgZQ%3D%3D",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1812800283.44
    },
    {
        "name": "SAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".google.com.np",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.739
    },
    {
        "name": "__Secure-3PAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808281.782
    },
    {
        "name": "HSID",
        "value": "AKvQC9breypDmGXjg",
        "domain": ".google.com.np",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808282.739
    },
    {
        "name": "__Secure-3PSID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJIcriqKAE6_qbJp9kk8-pk6gACgYKAcYSARASFQHGX2Mii3U5A7Cm3Yd650ukQFceUxoVAUF8yKqbjLi8IJOq0B5y8gw4zoyu0076",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.397
    },
    {
        "name": "GPS",
        "value": "1",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1797250051.881
    },
    {
        "name": "SIDCC",
        "value": "APD_SKHzTw7-XnU99gogwotS5ZY-Al22wo3pE_uCoa_A5kStza7WJ7aLER1e9uaWJfUK3dDV",
        "domain": ".youtube.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1828784285.918
    },
    {
        "name": "YSC",
        "value": "oASQW1eBqEE",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 0
    },
    {
        "name": "SID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJIIWT0RjKwrxgFmSjVFmzN6QACgYKAckSARASFQHGX2MikD1a6eiJGhtfHUIV0lNFZhoVAUF8yKoRkKVwDs-L5yB_TxWds7vg0076",
        "domain": ".youtube.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808282.397
    },
    {
        "name": "APISID",
        "value": "UqNeWPhD0IGegiRm/A91xgptIYyJHNHZPX",
        "domain": ".google.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808281.782
    },
    {
        "name": "__Secure-1PSIDTS",
        "value": "sidts-CjQBHe78gQk6HmquAmJgk2b-cQ40BngqIfB2vuLv_nHPpkaUFJ4CZ3lDqaRzPdb4hwvSqJvwEAA",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1828784282.397
    },
    {
        "name": "__Secure-1PAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".google.com.np",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.739
    },
    {
        "name": "SAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.397
    },
    {
        "name": "__Secure-1PSIDCC",
        "value": "APD_SKHVPur9pqWT6sn_z6TcOtl3VypUrC1iBfH5SGECBm9fgrWhTziuC8vFsmL7Df6DMTNipw",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1828784285.918
    },
    {
        "name": "SSID",
        "value": "AUtUGkOnBSxcZ8npz",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.397
    },
    {
        "name": "__Secure-1PAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808281.782
    },
    {
        "name": "__Secure-3PAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".google.com.np",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.739
    },
    {
        "name": "__Secure-3PSID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJIcriqKAE6_qbJp9kk8-pk6gACgYKAcYSARASFQHGX2Mii3U5A7Cm3Yd650ukQFceUxoVAUF8yKqbjLi8IJOq0B5y8gw4zoyu0076",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808281.782
    },
    {
        "name": "__Secure-YNID",
        "value": "CtsBCAUSjQEBDB6PDDaMV7VtLD-JepCStyat5xOtw2wumjSIZuZGAyzyVQgFGcwBqM8-qFZKJxW8D_DB4e1tnJZQNoptHOFozEmpLZfgWxc6TQwv3UxVCHZ7U13hFQdruv_NQyyAAQtuLYSDUbVfMBfXbw2w8gWjPzKaH4PQQrXchqbl2yVV8PLDT2eBd-tamXp6HzwoBTJFARxY9Wrz8QzFXl_fqXmYKcP4sP_6fEKzMlA4GDu7MZtivyZ_YEcwRqUJxYu7msyglqmniMQL7Y8BXrVLJJ9ekCVSvcQG",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1812800251.742
    },
    {
        "name": "VISITOR_INFO1_LIVE",
        "value": "6jZVcL7NEOM",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1812800283.44
    },
    {
        "name": "PREF",
        "value": "tz=Asia.Kathmandu",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808283.957
    },
    {
        "name": "SID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJIIWT0RjKwrxgFmSjVFmzN6QACgYKAckSARASFQHGX2MikD1a6eiJGhtfHUIV0lNFZhoVAUF8yKoRkKVwDs-L5yB_TxWds7vg0076",
        "domain": ".google.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808281.782
    },
    {
        "name": "__Secure-1PSID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJI8MxLARFa9_SfF1gDBCLe0QACgYKAcoSARASFQHGX2Mi-VrIqC4v3EIWWReKB9TAehoVAUF8yKohYFPHSgCvaZfYqgiO-EAx0076",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808281.782
    },
    {
        "name": "HSID",
        "value": "A0ooLfWYaNJnWT3Q5",
        "domain": ".google.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808281.782
    },
    {
        "name": "SSID",
        "value": "AQFCdSEP68HkGIT5U",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808281.782
    },
    {
        "name": "SIDCC",
        "value": "APD_SKH7NIfOTfpNS1OxoPCtCKacjXGegrSsK8NQCHdEVLdLGmc8A2v1SWwcRN_3KmA89VY1",
        "domain": ".google.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1828784282.253
    },
    {
        "name": "__Secure-1PSIDCC",
        "value": "APD_SKF1hKuHCGdY_ubwt8Tsz7Fw4uMreiWQWeB7H48Qyw6zw7DaMb-kK1esEDvo0t7hvHkI7Q",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1828784282.253
    },
    {
        "name": "__Secure-3PSIDCC",
        "value": "APD_SKFVyuRZmbZlfMsX5nknZAcaDivNv4ajcnJt-yZgj-WzkZTjGvn2LcVeEOeHBM7coyh1yg",
        "domain": ".google.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1828784282.253
    },
    {
        "name": "__Secure-3PSIDTS",
        "value": "sidts-CjQBHe78gQk6HmquAmJgk2b-cQ40BngqIfB2vuLv_nHPpkaUFJ4CZ3lDqaRzPdb4hwvSqJvwEAA",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1828784282.397
    },
    {
        "name": "HSID",
        "value": "AKvQC9breypDmGXjg",
        "domain": ".youtube.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808282.397
    },
    {
        "name": "APISID",
        "value": "UqNeWPhD0IGegiRm/A91xgptIYyJHNHZPX",
        "domain": ".youtube.com",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808282.397
    },
    {
        "name": "__Secure-1PAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.397
    },
    {
        "name": "__Secure-3PAPISID",
        "value": "BB5daBlccEuK_eGJ/A_1paXMcjY8K8Peii",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.397
    },
    {
        "name": "__Secure-1PSID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJI8MxLARFa9_SfF1gDBCLe0QACgYKAcoSARASFQHGX2Mi-VrIqC4v3EIWWReKB9TAehoVAUF8yKohYFPHSgCvaZfYqgiO-EAx0076",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.397
    },
    {
        "name": "SSID",
        "value": "AUtUGkOnBSxcZ8npz",
        "domain": ".google.com.np",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.739
    },
    {
        "name": "APISID",
        "value": "UqNeWPhD0IGegiRm/A91xgptIYyJHNHZPX",
        "domain": ".google.com.np",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808282.739
    },
    {
        "name": "SID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJIIWT0RjKwrxgFmSjVFmzN6QACgYKAckSARASFQHGX2MikD1a6eiJGhtfHUIV0lNFZhoVAUF8yKoRkKVwDs-L5yB_TxWds7vg0076",
        "domain": ".google.com.np",
        "path": "/",
        "secure": false,
        "expirationDate": 1831808282.739
    },
    {
        "name": "__Secure-1PSID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJI8MxLARFa9_SfF1gDBCLe0QACgYKAcoSARASFQHGX2Mi-VrIqC4v3EIWWReKB9TAehoVAUF8yKohYFPHSgCvaZfYqgiO-EAx0076",
        "domain": ".google.com.np",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.739
    },
    {
        "name": "__Secure-3PSID",
        "value": "g.a000FwmTq_TAnotBibzued_HkdWRML89hbUH_iKbFyJ4YQe-XhJIcriqKAE6_qbJp9kk8-pk6gACgYKAcYSARASFQHGX2Mii3U5A7Cm3Yd650ukQFceUxoVAUF8yKqbjLi8IJOq0B5y8gw4zoyu0076",
        "domain": ".google.com.np",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808282.739
    },
    {
        "name": "__Secure-3PSIDCC",
        "value": "APD_SKEb58eBUQtWUAWUd2Bs-dN7ccL4fvbdwYqW0Ew3d_DV2FfWGGiEaz0gOl3x8U7m6hZQpA",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1828784285.918
    },
    {
        "name": "LOGIN_INFO",
        "value": "AFmmF2swRgIhALfr2TGyWGBCQbjaqb_qLdXV91mZtclLRA1EgBA0WUmVAiEA5mDZPtl5kHBfAv6fh6TflwzPVOemVsBMovK9o2PXoSE:QUQ3MjNmeDFBd1laY1FON1NuUXQwdjRBTjVWbHZLQmo1TmhzQngxT2hqaTVrbVVxZWNDNklGV01wVnNHNU10d05VM25BMXMxdlAtZ3hMME5sLXFySTFZaXFrSEM0bzl2Smx4OUVIVVJmNVpDaEpSTjVZS2htdThrSXk3bWVEbDhZVW9BOXJibDdUemptUE9VTWtlLVlScnZwM2czZXJrQlBB",
        "domain": ".youtube.com",
        "path": "/",
        "secure": true,
        "expirationDate": 1831808283.211
    }
]"""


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


def prepare_yt_cookie_file(raw_cookie_data):
    cookie_path = "/tmp/temp_yt_cookie.txt"
    lines = ["# Netscape HTTP Cookie File\n"]
    raw_stripped = raw_cookie_data.strip()

    if "# Netscape HTTP Cookie File" in raw_stripped:
        with open(cookie_path, "w", encoding="utf-8") as f:
            f.write(raw_stripped + "\n")
        return cookie_path

    if raw_stripped.startswith("["):
        try:
            cookies_list = json.loads(raw_stripped)
            for c in cookies_list:
                name = str(c.get("name", "")).strip()
                value = str(c.get("value", "")).strip()
                domain = str(c.get("domain", ".youtube.com")).strip()
                if not domain.startswith(".") and domain.startswith("www."):
                    domain = domain[3:]
                path = str(c.get("path", "/")).strip() or "/"
                secure = "TRUE" if c.get("secure") else "FALSE"
                exp_raw = c.get("expirationDate", 1831808283)
                try:
                    exp = str(int(float(exp_raw))) if exp_raw else "0"
                except Exception:
                    exp = "1831808283"
                include_sub = "TRUE" if domain.startswith(".") else "FALSE"
                if name and value:
                    lines.append(
                        f"{domain}\t{include_sub}\t{path}\t{secure}\t{exp}\t{name}\t{value}\n"
                    )
        except Exception:
            pass
    else:
        for item in raw_stripped.split(";"):
            if "=" in item:
                try:
                    name, value = item.strip().split("=", 1)
                    lines.append(
                        f".youtube.com\tTRUE\t/\tFALSE\t1831808283\t{name.strip()}\t{value.strip()}\n"
                    )
                except ValueError:
                    continue

    with open(cookie_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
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

                    v_streams = [s for s in (p_data.get("videoStreams") or []) if s.get("url")]
                    a_streams = [s for s in (p_data.get("audioStreams") or []) if s.get("url")]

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

    return None


def run_yt_dlp(url, headers, cookie_file=None):
    opts = {
        "http_headers": headers,
        "nocheckcertificate": True,
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }
    if cookie_file:
        opts["cookiefile"] = cookie_file

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return pick_streams(info), info.get("title", "Downloaded Media"), info.get("thumbnail", "")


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

            if is_fb:
                fb_cookie_str = os.environ.get("FB_COOKIE", DEFAULT_FB_COOKIE)
                cookie_file = prepare_fb_cookie_file(fb_cookie_str)
                (full_url, vo_url, au_url), title, thumb = run_yt_dlp(final_url, headers, cookie_file)
                if full_url or vo_url or au_url:
                    return self.send_json(200, {
                        "title": title,
                        "thumbnail": thumb,
                        "full_video_url": full_url,
                        "video_only_url": vo_url,
                        "audio_url": au_url,
                    })

            if is_yt:
                yt_cookie_data = os.environ.get("YT_COOKIE", DEFAULT_YT_COOKIE_JSON).strip()
                # Attempt 1: With YT cookie, no format filter
                if yt_cookie_data:
                    cookie_file = prepare_yt_cookie_file(yt_cookie_data)
                    try:
                        (full_url, vo_url, au_url), title, thumb = run_yt_dlp(final_url, headers, cookie_file)
                        if full_url or vo_url or au_url:
                            return self.send_json(200, {
                                "title": title,
                                "thumbnail": thumb,
                                "full_video_url": full_url,
                                "video_only_url": vo_url,
                                "audio_url": au_url,
                            })
                    except Exception:
                        pass

                # Attempt 2: Without cookie, no format filter
                try:
                    (full_url, vo_url, au_url), title, thumb = run_yt_dlp(final_url, headers, None)
                    if full_url or vo_url or au_url:
                        return self.send_json(200, {
                            "title": title,
                            "thumbnail": thumb,
                            "full_video_url": full_url,
                            "video_only_url": vo_url,
                            "audio_url": au_url,
                        })
                except Exception:
                    pass

                # Attempt 3: Fallback APIs
                fallback_data = fetch_youtube_via_fallback(final_url)
                if fallback_data:
                    return self.send_json(200, fallback_data)

            return self.send_json(
                400, {"error": "Could not extract downloadable streams for this link."}
            )

        except Exception as e:
            return self.send_json(500, {"error": str(e)})

        finally:
            if cookie_file and os.path.exists(cookie_file):
                os.remove(cookie_file)

from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
import re
import requests


def sanitize_filename(name):
    cleaned = re.sub(r'[\\/*?:"<>|]+', "", name or "AliCodes_Media").strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return (cleaned[:60] or "AliCodes_Media")


class handler(BaseHTTPRequestHandler):
    def send_error_text(self, code, message):
        body = message.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        raw_media_url = (params.get("url") or [""])[0].strip()
        raw_name = (params.get("name") or ["AliCodes_Media.mp4"])[0].strip()

        media_url = unquote(raw_media_url)
        if not media_url.startswith(("https://", "http://")):
            return self.send_error_text(400, "Invalid download URL.")

        filename = sanitize_filename(unquote(raw_name))

        req_headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "*/*",
            "Referer": "https://www.youtube.com/",
        }
        if "facebook.com" in media_url or "fbcdn.net" in media_url:
            req_headers["Referer"] = "https://www.facebook.com/"

        try:
            upstream = requests.get(
                media_url,
                headers=req_headers,
                stream=True,
                allow_redirects=True,
                timeout=25,
            )
            if upstream.status_code >= 400:
                return self.send_error_text(502, f"Upstream stream error ({upstream.status_code}).")

            content_type = upstream.headers.get("Content-Type", "application/octet-stream")
            if "text/html" in content_type.lower():
                return self.send_error_text(502, "Upstream returned HTML instead of media.")

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            content_length = upstream.headers.get("Content-Length")
            if content_length and content_length.isdigit():
                self.send_header("Content-Length", content_length)
            self.end_headers()

            for chunk in upstream.iter_content(chunk_size=65536):
                if chunk:
                    try:
                        self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        break

            upstream.close()
        except Exception as e:
            self.send_error_text(500, f"Download proxy failed: {str(e)}")

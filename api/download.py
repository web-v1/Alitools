from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import requests


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            query = parse_qs(urlparse(self.path).query)
            media_url = query.get("url", [""])[0]
            filename = query.get("name", ["AliCodes_Media.mp4"])[0]

            if not media_url or not media_url.startswith(("http://", "https://")):
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Invalid media URL")
                return

            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                )
            }

            upstream = requests.get(media_url, headers=headers, stream=True, timeout=25)
            content_type = upstream.headers.get("Content-Type", "application/octet-stream")
            content_length = upstream.headers.get("Content-Length")

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            if content_length:
                self.send_header("Content-Length", content_length)
            self.end_headers()

            for chunk in upstream.iter_content(chunk_size=65536):
                if chunk:
                    self.wfile.write(chunk)

        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Download error: {str(e)}".encode("utf-8"))

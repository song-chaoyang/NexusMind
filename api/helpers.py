"""
NexusMind - HTTP Helpers
Security headers, response formatting, and utility functions.
"""

import json
import hashlib
import hmac
import os
import time
from typing import Optional, Dict, Any, Tuple
from http.cookies import SimpleCookie


# Security headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; font-src 'self'",
}


def add_security_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Add security headers to a response."""
    result = dict(headers)
    result.update(SECURITY_HEADERS)
    return result


def json_response(data: Any, status: int = 200, extra_headers: Optional[Dict[str, str]] = None) -> Tuple[bytes, int, Dict[str, str]]:
    """Create a JSON HTTP response."""
    body = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Content-Length": str(len(body)),
    }
    if extra_headers:
        headers.update(extra_headers)
    headers = add_security_headers(headers)
    return body, status, headers


def html_response(content: str, status: int = 200) -> Tuple[bytes, int, Dict[str, str]]:
    """Create an HTML HTTP response."""
    body = content.encode('utf-8')
    headers = {
        "Content-Type": "text/html; charset=utf-8",
        "Content-Length": str(len(body)),
    }
    headers = add_security_headers(headers)
    return body, status, headers


def file_response(file_path: str, content_type: str) -> Tuple[bytes, int, Dict[str, str]]:
    """Create a file download response."""
    try:
        with open(file_path, 'rb') as f:
            body = f.read()
        headers = {
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
            "Cache-Control": "public, max-age=3600",
        }
        headers = add_security_headers(headers)
        return body, 200, headers
    except FileNotFoundError:
        return json_response({"error": "File not found"}, 404)


def sse_response() -> Tuple[bytes, int, Dict[str, str]]:
    """Create SSE response headers."""
    headers = {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    headers = add_security_headers(headers)
    return b"", 200, headers


def parse_cookies(cookie_header: str) -> Dict[str, str]:
    """Parse Cookie header into dict."""
    cookies = {}
    if not cookie_header:
        return cookies
    for item in cookie_header.split(';'):
        item = item.strip()
        if '=' in item:
            key, value = item.split('=', 1)
            cookies[key.strip()] = value.strip()
    return cookies


def create_auth_token(password: str, secret: Optional[str] = None) -> str:
    """Create an authentication token."""
    secret = secret or os.environ.get("NEXUSMIND_SECRET", "nexusmind-default-secret")
    timestamp = str(int(time.time()))
    msg = f"{timestamp}:{password}"
    signature = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
    return f"{timestamp}:{signature}"


def verify_auth_token(token: str, password: str, secret: Optional[str] = None) -> bool:
    """Verify an authentication token."""
    secret = secret or os.environ.get("NEXUSMIND_SECRET", "nexusmind-default-secret")
    try:
        timestamp, signature = token.split(':', 1)
        # Check token age (24 hours max)
        if int(time.time()) - int(timestamp) > 86400:
            return False
        msg = f"{timestamp}:{password}"
        expected = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, expected)
    except (ValueError, AttributeError):
        return False


def mask_credentials(text: str) -> str:
    """Mask sensitive credentials in text."""
    import re
    patterns = [
        (r'(api[_-]?key["\s:=]+)([^\s"\',}]+)', r'\1***MASKED***'),
        (r'(password["\s:=]+)([^\s"\',}]+)', r'\1***MASKED***'),
        (r'(token["\s:=]+)([^\s"\',}]+)', r'\1***MASKED***'),
        (r'(secret["\s:=]+)([^\s"\',}]+)', r'\1***MASKED***'),
        (r'(sk-[a-zA-Z0-9]{20,})', r'***MASKED***'),
        (r'(ghp_[a-zA-Z0-9]{36,})', r'***MASKED***'),
    ]
    result = text
    for pattern, replacement in patterns:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def parse_query_string(qs: str) -> Dict[str, str]:
    """Parse a query string into a dict."""
    params = {}
    if not qs:
        return params
    for pair in qs.split('&'):
        if '=' in pair:
            key, value = pair.split('=', 1)
            from urllib.parse import unquote_plus
            params[unquote_plus(key)] = unquote_plus(value)
    return params


def read_request_body(request) -> bytes:
    """Read the full request body."""
    content_length = int(request.headers.get('Content-Length', 0))
    if content_length > 0:
        return request.rfile.read(content_length)
    return b""

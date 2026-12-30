import hashlib
import hmac
import json
import httpx

def generate_hmac_signature(secret: str, payload: dict) -> str:
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()

async def send_signed_webhook(url: str, secret: str, payload: dict) -> bool:
    signature = generate_hmac_signature(secret, payload)
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Signature": f"sha256={signature}",
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        for _ in range(3):  # Retry up to 3 times on network failure
            try:
                response = await client.post(url, json=payload, headers=headers)
                if 200 <= response.status_code < 300:
                    return True
            except httpx.RequestError:
                continue
    return False

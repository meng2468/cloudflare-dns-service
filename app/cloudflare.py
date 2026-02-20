import httpx

from app.config import settings

_BASE = settings.cloudflare_base_url
_HEADERS = {
    "Authorization": f"Bearer {settings.cloudflare_api_token}",
    "Content-Type": "application/json",
}


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(headers=_HEADERS, timeout=30.0)


async def _request(method: str, path: str, **kwargs) -> dict:
    """Make a request to the Cloudflare API and return the JSON response."""
    async with _client() as client:
        resp = await client.request(method, f"{_BASE}{path}", **kwargs)
        data = resp.json()
        if not data.get("success"):
            errors = data.get("errors", [])
            msg = "; ".join(e.get("message", str(e)) for e in errors) or resp.text
            raise httpx.HTTPStatusError(
                msg, request=resp.request, response=resp
            )
        return data


# ── Zones ────────────────────────────────────────────────────────────

async def list_zones(name: str | None = None, page: int = 1, per_page: int = 20) -> dict:
    params: dict = {"page": page, "per_page": per_page}
    if name:
        params["name"] = name
    return await _request("GET", "/zones", params=params)


async def get_zone(zone_id: str) -> dict:
    return await _request("GET", f"/zones/{zone_id}")


# ── DNS Records ──────────────────────────────────────────────────────

async def list_dns_records(
    zone_id: str,
    record_type: str | None = None,
    name: str | None = None,
    page: int = 1,
    per_page: int = 100,
) -> dict:
    params: dict = {"page": page, "per_page": per_page}
    if record_type:
        params["type"] = record_type
    if name:
        params["name"] = name
    return await _request("GET", f"/zones/{zone_id}/dns_records", params=params)


async def get_dns_record(zone_id: str, record_id: str) -> dict:
    return await _request("GET", f"/zones/{zone_id}/dns_records/{record_id}")


async def create_dns_record(zone_id: str, record: dict) -> dict:
    return await _request("POST", f"/zones/{zone_id}/dns_records", json=record)


async def update_dns_record(zone_id: str, record_id: str, record: dict) -> dict:
    return await _request("PUT", f"/zones/{zone_id}/dns_records/{record_id}", json=record)


async def delete_dns_record(zone_id: str, record_id: str) -> dict:
    return await _request("DELETE", f"/zones/{zone_id}/dns_records/{record_id}")


# ── Domain Availability ──────────────────────────────────────────────

async def check_domain(domain_name: str) -> dict:
    """Check domain availability using RDAP + Cloudflare Registrar API."""
    account_id = settings.cloudflare_account_id

    # Use RDAP for reliable availability check (follows redirects to registry)
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        rdap_resp = await client.get(f"https://rdap.org/domain/{domain_name}")

    available = rdap_resp.status_code == 404
    current_registrar = None
    if rdap_resp.status_code == 200:
        rdap_data = rdap_resp.json()
        # Extract registrar from RDAP entities
        for entity in rdap_data.get("entities", []):
            roles = entity.get("roles", [])
            if "registrar" in roles:
                vcards = entity.get("vcardArray", [None, []])[1]
                for field in vcards:
                    if field[0] == "fn":
                        current_registrar = field[3]
                        break
                break

    # Get supported_tld from Cloudflare
    cf_data = await _request(
        "GET", f"/accounts/{account_id}/registrar/domains/{domain_name}"
    )
    cf_result = cf_data.get("result", {})

    return {
        "result": {
            "name": domain_name,
            "available": available,
            "supported_tld": cf_result.get("supported_tld", False),
            "current_registrar": current_registrar or cf_result.get("current_registrar"),
            "expires_at": cf_result.get("expires_at"),
        }
    }


_pricing_cache: dict = {"data": None}


async def get_tld_pricing() -> dict[str, dict]:
    """Fetch TLD pricing from cfdomainpricing.com. Cached after first call."""
    if _pricing_cache["data"] is not None:
        return _pricing_cache["data"]
    async with _client() as client:
        resp = await client.get("https://cfdomainpricing.com/prices.json")
        resp.raise_for_status()
        raw = resp.json()
    # raw is a dict: {"com": {"registration": 10.44, "renewal": 10.44}, ...}
    pricing = {}
    for tld, prices in raw.items():
        pricing[tld] = {
            "register": prices.get("registration"),
            "renew": prices.get("renewal"),
        }
    _pricing_cache["data"] = pricing
    return pricing

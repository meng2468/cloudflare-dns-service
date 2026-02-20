from fastapi import APIRouter, HTTPException

from app import cloudflare
from app.schemas import DNSRecordCreate, DNSRecordUpdate

router = APIRouter()


# ── Domain Search ────────────────────────────────────────────────────

@router.get("/domains/search")
async def search_domain(domain: str):
    """Check if a domain is available and return pricing info."""
    domain = domain.strip().lower()
    if "." not in domain:
        raise HTTPException(status_code=400, detail="Domain must include a TLD (e.g. example.com)")

    tld = domain.split(".", 1)[1]

    # Fetch availability and pricing concurrently
    import asyncio
    availability_task = asyncio.create_task(_check_availability(domain))
    pricing_task = asyncio.create_task(cloudflare.get_tld_pricing())

    availability = await availability_task
    pricing = await pricing_task

    tld_price = pricing.get(tld)

    return {
        "domain": domain,
        "tld": tld,
        "available": availability.get("available", False),
        "supported_tld": availability.get("supported_tld", False),
        "current_registrar": availability.get("current_registrar"),
        "expires_at": availability.get("expires_at"),
        "pricing": tld_price,
    }


async def _check_availability(domain: str) -> dict:
    """Wrapper that returns a dict even on error."""
    try:
        data = await cloudflare.check_domain(domain)
        return data.get("result", {})
    except Exception:
        return {"supported_tld": False, "error": True}


# ── Zones ────────────────────────────────────────────────────────────

@router.get("/zones")
async def list_zones(name: str | None = None, page: int = 1, per_page: int = 20):
    """List all zones (domains) in the Cloudflare account."""
    try:
        data = await cloudflare.list_zones(name=name, page=page, per_page=per_page)
        return {"zones": data["result"], "result_info": data.get("result_info")}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/zones/{zone_id}")
async def get_zone(zone_id: str):
    """Get details for a specific zone."""
    try:
        data = await cloudflare.get_zone(zone_id)
        return data["result"]
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


# ── DNS Records ──────────────────────────────────────────────────────

@router.get("/zones/{zone_id}/records")
async def list_dns_records(
    zone_id: str,
    type: str | None = None,
    name: str | None = None,
    page: int = 1,
    per_page: int = 100,
):
    """List DNS records for a zone, optionally filtered by type or name."""
    try:
        data = await cloudflare.list_dns_records(
            zone_id, record_type=type, name=name, page=page, per_page=per_page
        )
        return {"records": data["result"], "result_info": data.get("result_info")}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/zones/{zone_id}/records/{record_id}")
async def get_dns_record(zone_id: str, record_id: str):
    """Get a specific DNS record."""
    try:
        data = await cloudflare.get_dns_record(zone_id, record_id)
        return data["result"]
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/zones/{zone_id}/records", status_code=201)
async def create_dns_record(zone_id: str, record: DNSRecordCreate):
    """Create a new DNS record in a zone."""
    payload = record.model_dump(exclude_none=True)
    try:
        data = await cloudflare.create_dns_record(zone_id, payload)
        return data["result"]
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.put("/zones/{zone_id}/records/{record_id}")
async def update_dns_record(zone_id: str, record_id: str, record: DNSRecordUpdate):
    """Overwrite an existing DNS record."""
    payload = record.model_dump(exclude_none=True)
    try:
        data = await cloudflare.update_dns_record(zone_id, record_id, payload)
        return data["result"]
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.delete("/zones/{zone_id}/records/{record_id}")
async def delete_dns_record(zone_id: str, record_id: str):
    """Delete a DNS record."""
    try:
        data = await cloudflare.delete_dns_record(zone_id, record_id)
        return {"deleted": True, "id": record_id}
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))

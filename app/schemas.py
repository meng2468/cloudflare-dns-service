from pydantic import BaseModel


class DNSRecordCreate(BaseModel):
    type: str  # A, AAAA, CNAME, MX, TXT, etc.
    name: str  # e.g. "example.com" or "sub.example.com"
    content: str  # e.g. "192.0.2.1" or "mail.example.com"
    ttl: int = 1  # 1 = automatic
    priority: int | None = None  # required for MX records
    proxied: bool | None = None


class DNSRecordUpdate(BaseModel):
    type: str
    name: str
    content: str
    ttl: int = 1
    priority: int | None = None
    proxied: bool | None = None

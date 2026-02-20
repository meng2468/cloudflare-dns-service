# Cloudflare DNS Service

A REST API and web frontend for managing Cloudflare DNS records and searching domain availability with pricing.

## Features

- **Domain Search** — Check if a domain is available and see Cloudflare at-cost pricing
- **DNS Record Management** — List, create, update, and delete DNS records via API
- **Zone Listing** — View all zones in your Cloudflare account
- **Alternative TLD Suggestions** — Automatically checks availability across popular TLDs

## Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- A Cloudflare API token with the following permissions:
  - Zone — Zone — Read
  - Zone — DNS — Edit
  - Account — Registrar Domains — Read

### Installation

```bash
git clone https://github.com/meng2468/cloudflare-dns-service.git
cd cloudflare-dns-service

uv venv && uv pip install -r requirements.txt
```

### Configuration

```bash
cp .env.example .env
```

Edit `.env` with your Cloudflare credentials:

```
CLOUDFLARE_API_TOKEN=your_api_token_here
CLOUDFLARE_ACCOUNT_ID=your_account_id_here
```

Your account ID can be found in the Cloudflare dashboard URL: `https://dash.cloudflare.com/<account_id>/...`

### Running

```bash
.venv/bin/uvicorn app.main:app --reload
```

Visit `http://localhost:8000` for the domain search UI, or `http://localhost:8000/docs` for the interactive API docs.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/domains/search?domain=example.com` | Check domain availability and pricing |
| `GET` | `/api/zones` | List all zones |
| `GET` | `/api/zones/{zone_id}` | Get zone details |
| `GET` | `/api/zones/{zone_id}/records` | List DNS records |
| `GET` | `/api/zones/{zone_id}/records/{record_id}` | Get a specific record |
| `POST` | `/api/zones/{zone_id}/records` | Create a DNS record |
| `PUT` | `/api/zones/{zone_id}/records/{record_id}` | Update a DNS record |
| `DELETE` | `/api/zones/{zone_id}/records/{record_id}` | Delete a DNS record |
| `GET` | `/health` | Health check |

### Example: Create an A record

```bash
curl -X POST http://localhost:8000/api/zones/{zone_id}/records \
  -H "Content-Type: application/json" \
  -d '{"type": "A", "name": "sub.example.com", "content": "192.0.2.1", "ttl": 1, "proxied": false}'
```

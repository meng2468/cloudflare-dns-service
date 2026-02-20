from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    cloudflare_api_token: str
    cloudflare_account_id: str
    cloudflare_base_url: str = "https://api.cloudflare.com/client/v4"

    model_config = {"env_file": ".env"}


settings = Settings()

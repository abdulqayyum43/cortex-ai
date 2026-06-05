from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Core
    app_name: str = "Cortex AI"
    app_version: str = "2.0.0"
    environment: Literal["development", "production"] = "development"
    secret_key: str = "cortex-dev-secret-change-in-prod"
    admin_secret: str = "cortex-admin-secret"
    initial_api_keys: str = "cortex-test-key-1,cortex-test-key-2"

    # Claude AI
    anthropic_api_key: str = ""
    default_model: str = "claude-sonnet-4-6"
    fast_model: str = "claude-haiku-4-5-20251001"

    # Gemini AI — up to 6 keys with automatic rotation
    gemini_api_key: str = ""
    gemini_api_key_2: str = ""
    gemini_api_key_3: str = ""
    gemini_api_key_4: str = ""
    gemini_api_key_5: str = ""
    gemini_api_key_6: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_fast_model: str = "gemini-2.5-flash"
    max_tokens: int = 8096
    agent_max_iterations: int = 20

    # Server
    host: str = "0.0.0.0"
    port: int = 8004
    public_url: str = "http://localhost:8004"

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # Timeouts
    task_timeout: float = 300.0
    tool_timeout: float = 30.0

    # Storage
    data_dir: str = "data"

    # Billing — Stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_pro_price_id: str = ""
    stripe_team_price_id: str = ""
    stripe_enterprise_price_id: str = ""

    # Billing — ToyyibPay
    toyyibpay_secret_key: str = ""
    toyyibpay_category_code: str = ""

    # SMTP alerts
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "cortex@yourdomain.com"
    smtp_use_tls: bool = True

    # GitHub (for repo ops)
    github_token: str = ""

    # Built-in MCPs
    exa_api_key: str = ""
    context7_base_url: str = "https://api.context7.com/v1"

    # Monitoring
    monitor_check_interval: int = 300

    # Integrated Security Suite service URLs
    password_analyzer_url: str = "http://localhost:8005"
    phishing_detector_url: str = "http://localhost:8001"
    ssl_analyzer_url: str = "http://localhost:8002"
    email_analyzer_url: str = "http://localhost:8003"


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "EVM Stablecoin Watcher"
    # Base Sepolia Testnet public RPC by default
    RPC_URL: str = "https://base-sepolia-rpc.publicnode.com"
    # Official USDC contract address on Base Sepolia
    USDC_CONTRACT: str = "0x036CbD53842c5426634e7929541eC2318f3dCF7e"
    CONFIRMATIONS: int = 2
    POLL_INTERVAL_SECONDS: int = 10
    WEBHOOK_SECRET: str = "super-secret-hmac-key-change-me"
    # Default local PostgreSQL connection string (overridden by .env)
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/evm-stablecoin-watcher"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

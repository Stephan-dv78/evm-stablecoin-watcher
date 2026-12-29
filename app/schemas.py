from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class WatchCreate(BaseModel):
    address: str = Field(..., examples=["0x742d35Cc6634C0532925a3b844Bc454e4438f44e"])
    webhook_url: HttpUrl
    label: str | None = Field(default=None, max_length=100)

    @field_validator("address")
    @classmethod
    def validate_evm_address(cls, v: str) -> str:
        v = v.strip().lower()
        if not v.startswith("0x") or len(v) != 42:
            raise ValueError("Invalid EVM address format")
        return v


class WatchResponse(BaseModel):
    id: int
    address: str
    webhook_url: str
    label: str | None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)

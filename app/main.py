import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal, Base, engine, get_db
from app.models import TransferEvent, WatchedAddress
from app.schemas import WatchCreate, WatchResponse
from app.services.rpc_watcher import EVMStablecoinWatcher
from app.services.webhook import send_signed_webhook

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

watcher = EVMStablecoinWatcher(
    rpc_url=settings.RPC_URL,
    token_contracts={settings.USDC_CONTRACT: {"symbol": "USDC", "decimals": 6}},
    confirmations=settings.CONFIRMATIONS,
)

async def handle_detected_transfer(event_data: dict):
    async with AsyncSessionLocal() as db:
        # Prevent duplicate event processing
        existing = await db.execute(
            select(TransferEvent).where(TransferEvent.tx_hash == event_data["tx_hash"])
        )
        if existing.scalar_one_or_none():
            return

        # Find the matching active watched address
        result = await db.execute(
            select(WatchedAddress).where(
                WatchedAddress.is_active == True,
                WatchedAddress.address.in_([event_data["from_address"], event_data["to_address"]]),
            )
        )
        watched = result.scalars().first()
        if not watched:
            return

        delivered = await send_signed_webhook(
            url=watched.webhook_url,
            secret=settings.WEBHOOK_SECRET,
            payload={"event": "stablecoin.transfer", "data": event_data},
        )

        db_event = TransferEvent(**event_data, webhook_delivered=delivered)
        db.add(db_event)
        await db.commit()
        logger.info(f"Transfer {event_data['amount']} {event_data['token']} logged (Webhook: {delivered})")

async def background_polling_loop():
    while True:
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(WatchedAddress.address).where(WatchedAddress.is_active == True)
                )
                addresses = set(result.scalars().all())

            if addresses:
                await watcher.poll_new_blocks(addresses, handle_detected_transfer)
        except Exception as e:
            logger.error(f"Polling error: {e}")
        await asyncio.sleep(settings.POLL_INTERVAL_SECONDS)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    task = asyncio.create_task(background_polling_loop())
    yield
    task.cancel()

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

@app.post("/api/v1/watch", response_model=WatchResponse, status_code=201)
async def register_watch_address(payload: WatchCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(
        select(WatchedAddress).where(WatchedAddress.address == payload.address)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Address is already being watched")

    new_watch = WatchedAddress(
        address=payload.address,
        webhook_url=str(payload.webhook_url),
        label=payload.label,
    )
    db.add(new_watch)
    await db.commit()
    await db.refresh(new_watch)
    return new_watch

@app.get("/api/v1/watch", response_model=list[WatchResponse])
async def list_watched_addresses(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(WatchedAddress))
    return result.scalars().all()

@app.get("/api/v1/events")
async def list_events(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TransferEvent).order_by(TransferEvent.id.desc()).limit(50))
    return result.scalars().all()

@app.delete("/api/v1/watch/{address}", status_code=204)
async def delete_watched_address(address: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WatchedAddress).where(WatchedAddress.address == address.lower())
    )
    watched = result.scalar_one_or_none()
    if not watched:
        raise HTTPException(status_code=404, detail="Address not found")
    await db.delete(watched)
    await db.commit()

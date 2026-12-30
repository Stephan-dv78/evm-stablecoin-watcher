import logging
from decimal import Decimal
from web3 import AsyncWeb3
from web3.providers import AsyncHTTPProvider

logger = logging.getLogger(__name__)

# Standard Topic 0 for ERC-20 Transfer(address,address,uint256) event
TRANSFER_EVENT_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

class EVMStablecoinWatcher:
    def __init__(self, rpc_url: str, token_contracts: dict[str, dict], confirmations: int = 3):
        self.w3 = AsyncWeb3(AsyncHTTPProvider(rpc_url))
        # e.g., {"0x036cbd53842c5426634e7929541ec2318f3dcf7e": {"symbol": "USDC", "decimals": 6}}
        self.token_contracts = {k.lower(): v for k, v in token_contracts.items()}
        self.confirmations = confirmations
        self.last_processed_block: int | None = None

    def parse_transfer_log(self, log: dict) -> dict | None:
        contract = log["address"].lower()
        if contract not in self.token_contracts:
            return None

        topics = log["topics"]
        if len(topics) < 3:
            return None

        # Indexed addresses are padded to 32 bytes (keep the last 20 bytes)
        from_address = "0x" + topics[1].hex()[-40:]
        to_address = "0x" + topics[2].hex()[-40:]

        raw_amount = int(log["data"].hex(), 16)
        token_info = self.token_contracts[contract]
        amount = Decimal(raw_amount) / Decimal(10 ** token_info["decimals"])

        return {
            "tx_hash": log["transactionHash"].hex(),
            "block_number": log["blockNumber"],
            "token": token_info["symbol"],
            "from_address": from_address.lower(),
            "to_address": to_address.lower(),
            "amount": str(amount),
        }

    async def poll_new_blocks(self, watched_addresses: set[str], on_match_callback):
        latest_block = await self.w3.eth.block_number
        safe_block = latest_block - self.confirmations

        if self.last_processed_block is None:
            self.last_processed_block = safe_block - 1

        if safe_block <= self.last_processed_block:
            return

        logs = await self.w3.eth.get_logs({
            "fromBlock": self.last_processed_block + 1,
            "toBlock": safe_block,
            "address": [self.w3.to_checksum_address(addr) for addr in self.token_contracts],
            "topics": [TRANSFER_EVENT_TOPIC],
        })

        for log in logs:
            parsed = self.parse_transfer_log(log)
            if parsed and (
                parsed["to_address"] in watched_addresses
                or parsed["from_address"] in watched_addresses
            ):
                await on_match_callback(parsed)

        self.last_processed_block = safe_block

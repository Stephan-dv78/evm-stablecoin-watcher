from hexbytes import HexBytes
from app.services.rpc_watcher import EVMStablecoinWatcher
from app.services.webhook import generate_hmac_signature

def test_parse_usdc_transfer_log():
    usdc_addr = "0x036cbd53842c5426634e7929541ec2318f3dcf7e"
    watcher = EVMStablecoinWatcher(
        rpc_url="https://base-sepolia-rpc.publicnode.com",
        token_contracts={usdc_addr: {"symbol": "USDC", "decimals": 6}},
    )

    # Simulate a raw EVM log for a 25.5 USDC transfer (25_500_000 base units)
    fake_log = {
        "address": usdc_addr,
        "topics": [
            HexBytes("0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"),
            HexBytes("0x0000000000000000000000001111111111111111111111111111111111111111"),
            HexBytes("0x0000000000000000000000002222222222222222222222222222222222222222"),
        ],
        "data": HexBytes(hex(25_500_000)),
        "transactionHash": HexBytes("0x" + "ab" * 32),
        "blockNumber": 123456,
    }

    parsed = watcher.parse_transfer_log(fake_log)
    assert parsed is not None
    assert parsed["token"] == "USDC"
    assert parsed["amount"] == "25.5"
    assert parsed["from_address"] == "0x1111111111111111111111111111111111111111"
    assert parsed["to_address"] == "0x2222222222222222222222222222222222222222"

def test_hmac_signature_consistency():
    payload = {"event": "stablecoin.transfer", "amount": "100.0"}
    sig1 = generate_hmac_signature("secret123", payload)
    sig2 = generate_hmac_signature("secret123", payload)
    assert sig1 == sig2
    assert len(sig1) == 64

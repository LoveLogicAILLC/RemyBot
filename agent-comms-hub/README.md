# Agent Comms Hub Production

A working multi-interface, multi-protocol Python hub for agent communications.

## Included protocols

- ACP: agent communication
- A2A: agent task collaboration
- MCP: agent-to-tool calls
- AP2: simulated mandate/authorization layer for agentic commerce
- x402: simulated HTTP 402 payment-required flow for pay-per-use services

Financial protocols default to `simulation_only: true`. This package does **not** move funds.

## Quick start

```bash
cd agent_comms_hub_production
cp config.example.json config.json
python -m agent_comms_hub --config config.json peers
python -m agent_comms_hub --config config.json send --protocol ap2 --merchant demo-merchant --amount 5 --currency USD --message "test purchase" --approve
python -m agent_comms_hub --config config.json history
```

## Launch interfaces

```bash
python -m agent_comms_hub --config config.json tui
python -m agent_comms_hub --config config.json gui
python -m agent_comms_hub --config config.json api --host 127.0.0.1 --port 8000
```

## API examples

```bash
curl -s http://127.0.0.1:8000/api/peers
curl -s -X POST http://127.0.0.1:8000/api/send \
  -H 'Content-Type: application/json' \
  -d '{"protocol":"x402","service":"demo-api","amount":1,"currency":"USDC","description":"API access","approved":true}'
```

## Audit history

History is JSONL with a hash chain using `prev_hash` and `record_hash`.

```bash
python -m agent_comms_hub --config config.json history
```

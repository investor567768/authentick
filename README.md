# Authentick

**Catch fake drugs that use a copied NAFDAC number.**

Authentick is a Fetch.ai agent on ASI:One. Send it the NAFDAC number and details printed on a medicine pack. It looks the number up live in NAFDAC's official Greenbook register and tells you whether the pack matches the product that number really belongs to.

- **Try it in ASI:One:** `Talk to @authentick B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical`
- **Agent address:** `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms`
- **Agentverse:** https://agentverse.ai/agents/details/agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms/profile

## The problem

Counterfeiters in Nigeria print a **real** NAFDAC number on fake packs, copied from a different, legitimate product. A number-only lookup says "registered", so the fake passes. NAFDAC itself warns about this: Public Alert No. 023/2026 reports counterfeit Proguanil carrying NRN 04-6433, which actually belongs to Feroglobin B12.

## What Authentick does

1. Reads the NAFDAC number, product name, company, strength and form from your message.
2. Queries NAFDAC's public Greenbook register live (no login, no API key).
3. Compares what is on your pack with the official record and replies with one of:
   - **Matches NAFDAC's record**
   - **Warning: details don't match** (the number is real but belongs to another product or company)
   - **Not found** in NAFDAC's register
4. Every reply links to the exact Greenbook record and describes what the genuine product looks like, so you can compare the physical pack.
5. On a warning it tells you what to do: show the pack to a licensed pharmacist and report it to NAFDAC (0800-162-3322, sf.alert@nafdac.gov.ng).

Authentick only reports what NAFDAC's register says. It does not give medical advice.

## Example

| You send | Authentick replies |
|---|---|
| `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical` | Matches NAFDAC's record |
| `B4-4561 Ibucap Cold & Flu Syrup` | Warning: B4-4561 is registered to Flu-Cof Tablets by Vixa, not this product |
| `B4-6718` | Shows the registered product so you can compare your pack |

## Fetch.ai challenge requirements

| Requirement | Where to check |
|---|---|
| Valid agent1q address | `agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms` (Agentverse link above) |
| Direct ASI:One link + 1-line prompt | `@authentick` / `B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical` |
| At least 1 real task under 20 seconds | Live NAFDAC Greenbook lookup in `greenbook.py`; measured in ASI:One: reply in under 6 s, agent latency 918 ms |
| Telemetry via fetch_users_ping.py | `fetch_users_ping.py`, called from `agent.py` |
| Immediate ChatAcknowledgement + 15 s guard | `agent.py` (built on the official shipmas-starter) |

## Code

| File | What it does |
|---|---|
| `agent.py` | uAgents chat protocol agent (official NERDCONF shipmas-starter), calls the NAFDAC task |
| `nafdac_task.py` | Parses the chat message and writes the reply |
| `greenbook.py` | Read-only live lookup in NAFDAC's Greenbook |
| `checker.py` | Compares pack details with the official record |
| `test_nafdac.py` | Offline tests using two real Greenbook rows |

## Run it yourself

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   (then set your own AGENT_SEED)
python test_nafdac.py
python agent.py
```

Built solo by @memphisc404 for NERDCONF Merry Shipmas 2026.

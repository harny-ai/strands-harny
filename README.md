# strands-harny

Harny gives every customer of your app their own AI agent, one that knows that customer and acts for them. This package brings the part that knows each customer to Strands agents: long-term memory that keeps up when facts change.

## Install

```bash
pip install strands-harny
```

Python 3.10+. Needs `strands-agents>=1.66.0`.

## Usage

```python
from strands import Agent
from strands.memory import MemoryManager
from strands_harny import HarnyMemoryStore

store = HarnyMemoryStore(user="nadia")  # reads HARNY_API_KEY; "nadia" is your own id for the person
agent = Agent(memory_manager=MemoryManager(stores=[store]))
agent("What is the Acme pilot budget?")
# → (with Claude Haiku) "The Acme pilot budget is **$40k**…"
```

What the store gives your agent for that question:

```python
await store.add("Nadia raised the Acme pilot budget from 32k to 40k.")
for entry in await store.search("What is the Acme pilot budget?"):
    print(entry.content)
# → (2026-12-08) Nadia raised the Acme pilot budget from 32k to 40k.
```

`user` is your own id for the person. The API reads only that person's memory, so one app key can serve every user safely.

## Start without a key

From the project folder:

```bash
pip install harny
harny init --name "<business>"
```

That creates the app and saves `HARNY_API_KEY` to `.env` without printing it. Without the CLI: `POST https://api.harny.ai/v1/auth/provision` with `{"app_name": "<business>"}` returns the key.

## Options

| Argument | Default | Meaning |
|---|---|---|
| `user` | required | Your id for the person |
| `api_key` | `HARNY_API_KEY` | App key (`fsa_`) |
| `base_url` | `https://api.harny.ai` | Harny API address |
| `level` | `medium` | How much evidence to recall (`low`, `medium`, `high`, `extra-high`) |
| `name`, `description`, `max_search_results`, `writable`, `extraction` | see Strands | The standard `MemoryStoreConfig` fields |

## How it behaves

- **Save what the person says.** Set `extraction=True` and later runs recall it; only the person's own messages are saved.
- **A saved fact has a stable id**, so saying the same words twice is one fact and costs nothing the second time.

Apache-2.0. https://harny.ai

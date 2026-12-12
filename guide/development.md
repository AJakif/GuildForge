[← Back to README](../README.md)

# 🛠️ Development

```sh
git clone https://github.com/AJakif/GuildForge
cd GuildForge
python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"   # or .venv/bin/pip
pytest
```

| Folder | What's in it |
|---|---|
| [`src/guildforge/`](../src/guildforge/) | The engine |
| [`src/guildforge/templates/studio/`](../src/guildforge/templates/studio/) | The starter studio team |
| [`tests/`](../tests/) | Tests |
| [`examples/studio/`](../examples/studio/) | A host project created with `guildforge init`, used for trying the agents |

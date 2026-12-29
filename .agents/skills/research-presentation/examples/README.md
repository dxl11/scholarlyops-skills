# Examples · research-presentation

All three projects use **synthetic** numbers created for software tests. They are not real medical, computer-science, or laboratory results.

| Directory | Domain | Files |
|-----------|--------|-------|
| `medical-research/` | Synthetic clinical-style comparison | `source.md`, `results.csv` |
| `computer-science/` | Synthetic latency comparison | `source.md`, `results.csv` |
| `natural-science/` | Synthetic yield comparison | `source.md`, `results.csv` |

From the skill directory:

```bash
python scripts/run_pipeline.py --input examples/medical-research --outdir /tmp/rp-med --scenario journal-club --language en --theme medical-research
python scripts/run_pipeline.py --input examples/computer-science --outdir /tmp/rp-cs --scenario conference --language en --theme engineering-technical
python scripts/run_pipeline.py --input examples/natural-science --outdir /tmp/rp-ns --scenario group-meeting --language zh-en --theme scientific-modern
```

On Windows, replace `/tmp/...` with a new local output directory.

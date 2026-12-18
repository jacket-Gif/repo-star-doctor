# Contributing

Thanks for helping make repos more star-worthy.

## Run the tests

```bash
pip install pytest
python -m pytest tests/ -q
```

## Try your change

```bash
PYTHONPATH=src python -m star_doctor .            # audit this repo
PYTHONPATH=src python -m star_doctor owner/repo   # audit any public repo
```

## Guidelines

- Zero runtime dependencies is a feature. Please keep it that way.
- Every new check needs a test and a concrete `fix` message — a score
  without an action is just a grade, and grades don't earn stars.
- Weights should reflect what actually converts a visitor: README and
  license first, badges last.

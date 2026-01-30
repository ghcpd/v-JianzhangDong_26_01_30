# Fake User Agent - Case Before

This is the "before" case demonstrating the issue with ruff configuration.

## Issue

The `pyproject.toml` file contains a non-existent ruff rule `"U"` in the lint.select configuration (line 30).

## Testing the Issue

Run ruff to see the error:

```bash
pip install ruff
ruff check src/
```

You should see an error about the unknown rule prefix "U".

## Project Structure

```
case_before/
├── pyproject.toml        # Contains the problematic "U" rule
├── README.md
├── src/
│   └── fake_useragent/
│       ├── __init__.py
│       └── fake.py
└── tests/
    └── test_fake.py
```

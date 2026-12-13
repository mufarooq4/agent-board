# demo-app · textkit

The small codebase the agents work on. Pure Python standard library, no installs.

```bash
cd demo-app
python3 -m textkit.cli slug "Hello, World!"     # hello-world
python3 -m textkit.cli words "don't stop now"   # 3
python3 -m unittest discover -s tests -v         # run the tests
```

Layout:
- `textkit/core.py` – the functions (`normalize_whitespace`, `slugify`, `word_count`)
- `textkit/cli.py` – command line wrapper (one subcommand per function)
- `tests/` – `unittest` tests

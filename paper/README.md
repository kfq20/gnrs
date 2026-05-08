# GNRS Paper Harness

This directory contains the reproducible experiment harness for the GNRS paper plan.

LLM calls are routed through the local OpenAI-compatible relay declared in:

`/Users/fancy/tong/test_openai.py`

Do not copy credentials from that file into this repository. The harness reads the relay
configuration at runtime and defaults to `gpt-4o-mini` for smoke tests and dev checks.
Higher-cost models should only be selected explicitly in `paper/configs/main.yaml` or on
the command line before main baseline runs.


"""Model adapters: mock (scripted), manual (export/import), ollama (local loopback) and anthropic (hosted).

All of them return a ModelReply; one parser (protocol.parse_action) and one grading path serve all.
Model-visible: no adapter may import the grader or read the label directory (tests/test_isolation.py).
"""

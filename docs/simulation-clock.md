# nRF52840 CLOCK evidence

Select a saved `embedded-sim-runner.clock-report.v1` from Sim Runner
0.17.0 or use the `trace-input.json` exported by HIL. Keep the report
and its adjacent artifacts together for import.

The timeline retains the firmware ISR samples, five paused register
snapshots, fault declaration and available raw byte spans. The recorded
failure and its fault effect remain visible in filters and Markdown.
The same fields are available when a filter matches zero lines.

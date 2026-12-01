# nRF52840 PDM evidence

Import a saved Sim Runner 0.18.0 PDM report with the existing
sim-runner-report input format. The two adjacent PCM files must match the
fixed synthetic fixture. Trace preserves the native result, three paused
monitor snapshots, guest END interrupt evidence and the fault marker with
byte offsets and hashes.

Filtered queries and Markdown reports retain the source verdict and the fault
effect, including an unknown effect when the run lacks guest IRQ evidence.
Direct import binds the adjacent artifacts. Derived views work on the saved
timeline after moving the original source directory.

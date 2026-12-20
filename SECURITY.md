# Security

* The extension runs with Chrome's Manifest V3 security policy: no remote code, no inline scripts, no eval. The only
  addition is `wasm-unsafe-eval`, which lets an extension page compile its own WebAssembly engine file.
* No network access is used or needed. The pages are pure ASCII and self-contained.
* The engine runs in a Web Worker, apart from the page. Its C code was run under AddressSanitizer,
  UndefinedBehaviorSanitizer and LeakSanitizer (`engine/tests/sim50.c`, a session from first start through typing,
  exact arithmetic, an application, a save and a minute of running); the one fault found, a signed shift in x49gp's
  interrupt controller, is fixed (`docs/ENGINE-CHANGES.md`).
* Files loaded into the calculator are data for the 50g: they go onto its SD card and run only on the emulated
  calculator.
* Report a problem through the GitHub repository's Issues.

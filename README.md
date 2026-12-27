# omarchy-wizard-blood

A [Blood](https://github.com/anomalyco/blood) port of [omarchy-wizard-rs](https://github.com/hegjon/wizard-rs), the
prompt flow of the Omarchy ISO installer: greeter, language, keyboard, user form, summary, disk
screens and the two JSON files. Same flags, environment, catalogs, screens, keys, stdout and exit
codes; wizard-rs's README and PORT-NOTES.md describe them.

No packages: ratatui, crossterm, serde_json, unicode-width and libc are replaced by `term.blood`
(cells, diffing, key parsing, the tty) and Blood's standard library.

**Status:** prototype, not wired into the configurator. The x86_64 build has been run next to wizard-rs
under kmscon on a ThinkPad T440s and T490, with matching screens and exit codes.

## Build

```sh
blood build -o omarchy-wizard-blood     # dynamic, for this machine
tools/build-static.sh                   # static musl: dist/omarchy-wizard-blood-{x86_64,aarch64}
```

`build-static.sh` downloads Debian's musl-dev (and arm64 libgcc) into `.sysroot/` once.
`templates.blood` is generated from `ref/keyboard-layouts.sh`: run `tools/gen-templates.py` after
changing it.

## Tests

```sh
blood test                 # unit tests
tests/emit-vs-bash.sh      # emit against the configurator's own JSON writers (BIN=)
tests/vs-rust.sh           # matrix.sh's key scripts, this and wizard-rs side by side, cell by cell
tests/sizes.sh             # the disk screens at 50 terminal sizes against wizard-rs
tests/fuzz.py [N] [SEED]   # random keys and resizes against wizard-rs
bench.py                   # startup and step latency: gum, Go, Rust, Blood
```

The last three need wizard-rs's static build (`RUST=`) and the omarchy and omarchy-iso-quattro
checkouts.

## Differences from wizard-rs

- The JSON files are built with `std.json` instead of the configurator's heredocs: same keys, order and
  values, but short objects take several lines. A change to the configurator's JSON has to be made in
  `emit.blood`; `tests/emit-vs-bash.sh` finds it.
- A password like `-n` or `-neE` is written as typed. The configurator and wizard-rs write an empty one,
  because `echo -n "$password"` takes it as an option.
- A `"` or `\` in any answer is escaped, not only in the username and passwords.
- An OS error is worded without Rust's `(os error 2)`.
- With one row left under the logo, the overwrite confirm shows its buttons; wizard-rs shows nothing.
- `timedatectl` and `curl` run side by side in the background instead of one after the other.
- Killed by SIGTERM or SIGHUP, it dies of the signal instead of exiting 143 or 129. A shell sees the
  same status.

## Layout

| File | Contents | wizard-rs |
|---|---|---|
| `main.blood` | flags and the three entry points | `main.rs` |
| `flow.blood` | `setup`: the stages, then the disk step | `flow.rs` |
| `disk.blood` | lsblk, the candidates, the disk screens | `disk.rs` |
| `ui.blood` | the screen frame and the prompts | `ui.rs` |
| `term.blood` | cells, keys, the terminal taken and given back | `term.rs`, ratatui, crossterm |
| `form.blood` | keyboards, names, hostname, running programs | `form.rs` |
| `i18n.blood` | the catalogs | `i18n.rs` |
| `emit.blood` | the JSON files | `emit.rs` |

## License

MIT, see [LICENSE](LICENSE).

`i18n/` and the configurator parts of `ref/` are copied from
[omarchy-iso](https://github.com/omacom-io/omarchy-iso) (MIT, Copyright (c) 2026 Anton Hvornum).
`ref/setup-form.part.sh`, `ref/sf-prompts.sh` and `ref/keyboard-layouts.sh` come from
[omarchy](https://github.com/basecamp/omarchy) (MIT, Copyright (c) David Heinemeier Hansson).
These copies stay under their original copyright.

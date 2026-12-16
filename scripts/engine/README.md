# Office engine source

`lib.rs` is the Phế Thổ engine (K:\Projects\0-500kv\khoa\game\phetho-tactics\poc\engine) with the Office additions:
`set_sprites` (mode 2 sprite scene) and, for the city town, `update_texture` and `free_texture` (the owner, 2026-12-16:
"B. Our engine, add texture update to it").

Build: copy the engine crate (Cargo.toml, Cargo.lock, src/juice.rs, src/poc.wgsl) to a temp folder on K:, put this
`lib.rs` in its `src`, then

    cargo build --release --target wasm32-unknown-unknown
    wasm-bindgen --target web --out-dir pkg --out-name pocengine target/wasm32-unknown-unknown/release/pocengine.wasm

and copy `pkg/pocengine.js`, `pkg/pocengine.d.ts`, `pkg/pocengine_bg.wasm` to `web/src/office3d/engine/`.

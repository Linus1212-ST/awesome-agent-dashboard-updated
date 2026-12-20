# Office engine source

`lib.rs` is the main file of the dashboard engine (Rust + wgpu). It draws three modes: the sprite scene (mode 2), space
(mode 3) and 3D meshes (mode 4). It holds no game part: the battle and map code and the game data files left on
2026-12-21 (the owner: "A. Rebuild the engine without the game part").

The repo holds the built engine in `web/src/office3d/engine/` (`pocengine.js`, `pocengine.d.ts`, `pocengine_bg.wasm`).
The rest of the crate (`Cargo.toml`, the `.wgsl` shaders) is not in this repo. Build from the full crate:

    cargo build --release --target wasm32-unknown-unknown
    wasm-bindgen --target web --out-dir pkg --out-name pocengine target/wasm32-unknown-unknown/release/pocengine.wasm

and copy the three `pkg` files to `web/src/office3d/engine/`.

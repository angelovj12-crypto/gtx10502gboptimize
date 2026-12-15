# Source provenance and third-party notices

This project is a derivative of [LARP](https://github.com/larpcity/larp), not an official upstream release. Its pinned source base is [f2d29fea48a920b608c2e750d25ebfe06e0288c2](https://github.com/larpcity/larp/tree/f2d29fea48a920b608c2e750d25ebfe06e0288c2). The NoMesh team maintains additional compatibility, emulation, rendering and performance changes.

Selected work is adapted from [skuza-oss/Vodka v0.5.5](https://github.com/skuza-oss/vodka/tree/8c65543e1b02bdb7c3c84e28a6f285f5685c7121), GPL-3.0-or-later, including the BCPack AVX2 decoder and differential test ideas, descriptor range filtering, resource publication, upload planning and related optimizer techniques. The integration was adapted to NoMesh resource lifetimes and legacy barrier requirements. See [the migration audit](docs/vodka-performance-migration.md) for scope and intentionally excluded changes.

LARP/Vodka contributors retain their respective authorship and notices. See [source license](larp/LICENSE), the individual source files and dependency notices. Credit also to [itszzshotz](https://github.com/itszzshotz) for Pascal contributions and comparisons, and the community members who provided reproducible reports and logs.

The community fork [65tiankehan/larp-gtx10xx](https://github.com/65tiankehan/larp-gtx10xx/tree/47d541b639d08ba740ecf2a35d1fb1156bb87a67) (GPL-3.0-or-later) contributed the warm-manifest checkpoint and diagnostics (477d4fe), compact descriptor reservation measurements (d7c6288), and title descriptor table demand measurement (f40fe1c). We retain attribution for these ideas and adapted implementations; the bounded diagnostic avoids descriptor paging or changing heap bindings.

The Windows distribution contains the GPLv3 license as `LICENSE`, and a corresponding source archive for the exact build revision is provided separately with the release assets. The source archive includes the vendored LARP source, patch series, build scripts, shader sources and launchers. Pinned dependency acquisition is documented in the repository.

Bundled third-party runtimes have their own licensing terms, not a blanket GPL grant: FidelityFX notices are in `fidelityfx/`, and DittoSR notices, component licenses and source provenance are in `dittosr/`. The DirectX Agility SDK and other upstream dependency notices remain with their respective distributions. Game executables, data, saves and compiled game-specific pipeline caches are not distributed.

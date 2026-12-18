# Third-party notices — Windows source ZIP

The Engineer-approved proprietary application license covers original AI Business Analyst components. Each dependency retains its own license and notices. This inventory is an engineering record, not a legal opinion or certification.

## What the ZIP redistributes

The v1.0.0 release candidate contains original application source and its SVG application icon, scripts, manifests, lockfiles and documentation. It excludes installed packages and binaries, Python, Node.js, npm, Ollama and models, the virtual environment, `node_modules`, and generated `.next` assets. No bundled external font or vendored library was found in the packaged source and asset directories. Setup installs dependencies on the user's machine from their upstream packages. The local build may incorporate dependency code in generated frontend assets. Those assets are outside the ZIP.

The inventory points to upstream license files delivered by local package installation. Those files remain under their upstream terms. No dependency library or binary was identified for a full-text notice bundle in the release candidate contents. If the archive changes to ship prebuilt assets or installed packages, perform a fresh artifact review before distribution and include the complete applicable license texts, copyright notices and NOTICE files from those versions. Use the full upstream notices for that review.

## Terms needing particular attention

- Permissive dependencies can still require preservation of their notices on redistribution, including MIT, ISC, BSD, Blue Oak and other terms in the inventory. Apache-2.0 has license-copy and applicable NOTICE requirements. [SPDX license texts](https://spdx.org/licenses/) · [Apache distribution guidance](https://apache.org/foundation/license-faq.html)
- Windows installs `@img/sharp-win32-x64` 0.35.6, whose manifest declares Apache-2.0 AND LGPL-3.0-or-later. Its installed README and LICENSE detail the native components. Keep it out of the source ZIP. Any later binary bundle requires component-by-component review, including LGPL conditions and applicable notices or source provision. [LGPL-3.0 text](https://www.gnu.org/licenses/lgpl-3.0.html)
- MPL-2.0 declarations include certifi, Lightning CSS and its Windows binary, and axe-core. Preserve notices and review source-availability obligations if distributing covered files or binaries. `caniuse-lite` declares CC-BY-4.0. Preserve attribution and review the license requirements if shipping its data. [MPL-2.0 FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) · [CC-BY-4.0 terms](https://creativecommons.org/licenses/by/4.0/)
- The inspected Flask-CORS installation reports MIT in metadata but did not expose a standalone license or notice file through its installed file inventory. Confirm the version-specific upstream text before copying any Flask-CORS component into a release. Some Python metadata uses generic BSD labels. Verify exact upstream terms and bundled notices for any package selected for direct redistribution.
- The source-only release candidate avoids bundling the reviewed native binaries. Independent verification of the complete competition licensing terms remains unavailable. Optional AI services and any user-installed models remain under their own terms.

## Inventory method and scope

Compared the repository lockfile with the one used in the isolated Windows x64 setup and inspected manifests and top-level notice files for the 406 installed frontend entries. The lockfile has 491 entries, including 85 not installed in that environment. Those rows use lock metadata. Reconciled all 41 Python pins with installed distribution metadata and included pip as the bootstrap tool, for 42 installed records. Public package links point to the recorded versions. Notice filenames and copyright excerpts are artifacts observed locally. A dash means the scan did not locate a matching file or line, or the package was lock-only. The tables are an inventory of installed and lock-resolved components, not a shipping manifest.

## Backend environment

| Package | Version | Role | Declared license metadata | Observed notice files | Observed copyright excerpts |
| --- | --- | --- | --- | --- | --- |
| [annotated-types](https://pypi.org/project/annotated-types/0.8.0/) | 0.8.0 | supporting pin | MIT | LICENSE | Copyright (c) 2022 the contributors |
| [anyio](https://pypi.org/project/anyio/4.16.0/) | 4.16.0 | supporting pin | MIT | LICENSE | Copyright (c) 2018 Alex Grönholm |
| [blinker](https://pypi.org/project/blinker/1.9.0/) | 1.9.0 | supporting pin | MIT License | LICENSE.txt | Copyright 2010 Jason Kirtland |
| [certifi](https://pypi.org/project/certifi/2026.11.20/) | 2026.11.20 | supporting pin | MPL-2.0 | LICENSE | — |
| [charset-normalizer](https://pypi.org/project/charset-normalizer/3.5.3/) | 3.5.3 | supporting pin | MIT | LICENSE | Copyright (c) 2025 TAHRI Ahmed R. |
| [click](https://pypi.org/project/click/8.5.1/) | 8.5.1 | supporting pin | BSD-3-Clause | LICENSE.txt | Copyright 2014 Pallets |
| [colorama](https://pypi.org/project/colorama/0.4.6/) | 0.4.6 | supporting pin | BSD License | LICENSE.txt | Copyright (c) 2010 Jonathan Hartley |
| [et_xmlfile](https://pypi.org/project/et_xmlfile/2.0.0/) | 2.0.0 | supporting pin | MIT | LICENCE.python, LICENCE.rst | Copyright (c) 2001-present Python Software Foundation; All Rights Reserved; Copyright (c) 1991 - 1995, Stichting Mathematisch Centrum Amsterdam, |
| [Flask](https://pypi.org/project/Flask/3.1.3/) | 3.1.3 | direct runtime | BSD-3-Clause | LICENSE.txt | Copyright 2010 Pallets |
| [flask-cors](https://pypi.org/project/flask-cors/6.0.5/) | 6.0.5 | direct runtime | MIT | — | — |
| [h11](https://pypi.org/project/h11/0.16.0/) | 0.16.0 | supporting pin | MIT | LICENSE.txt | Copyright (c) 2016 Nathaniel J. Smith <njs@pobox.com> and other contributors |
| [httpcore2](https://pypi.org/project/httpcore2/2.18.1/) | 2.18.1 | supporting pin | BSD-3-Clause | LICENSE.md | Copyright © 2026 to present Pydantic Services Inc. and individual contributors.; Copyright © 2020, [Encode OSS Ltd](https://www.encode.io/). |
| [httpx2](https://pypi.org/project/httpx2/2.18.1/) | 2.18.1 | supporting pin | BSD-3-Clause | LICENSE.md | Copyright © 2026 to present Pydantic Services Inc. and individual contributors.; Copyright © 2019, [Encode OSS Ltd](https://www.encode.io/). |
| [idna](https://pypi.org/project/idna/3.22/) | 3.22 | supporting pin | BSD-3-Clause | LICENSE.md | Copyright (c) 2013-2026, Kim Davies and contributors. |
| [iniconfig](https://pypi.org/project/iniconfig/2.3.1/) | 2.3.1 | supporting pin | MIT | LICENSE | Copyright (c) 2010 - 2023 Holger Krekel and others |
| [itsdangerous](https://pypi.org/project/itsdangerous/2.2.0/) | 2.2.0 | supporting pin | BSD License | LICENSE.txt | Copyright 2011 Pallets |
| [Jinja2](https://pypi.org/project/Jinja2/3.1.6/) | 3.1.6 | supporting pin | BSD License | LICENSE.txt | Copyright 2007 Pallets |
| [jiter](https://pypi.org/project/jiter/0.19.0/) | 0.19.0 | supporting pin | MIT | LICENSE | Copyright (c) 2022 to present Samuel Colvin |
| [MarkupSafe](https://pypi.org/project/MarkupSafe/3.0.4/) | 3.0.4 | supporting pin | BSD-3-Clause | LICENSE.txt | Copyright 2010 Pallets |
| [numpy](https://pypi.org/project/numpy/2.5.5/) | 2.5.5 | direct runtime | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | COPYING, LICENSE, LICENSE.md, LICENSE.txt | Copyright (C) 2010 - 2019 ridiculous_fish, <libdivide@ridiculousfish.com>; Copyright (C) 2016 - 2019 Kim Walisch, <kim.walisch@gmail.com> |
| [openai](https://pypi.org/project/openai/3.69.1/) | 3.69.1 | direct runtime | Apache-2.0 | LICENSE | Copyright © 2025, Karen Petrosyan.; Copyright 2026 OpenAI |
| [openpyxl](https://pypi.org/project/openpyxl/3.1.5/) | 3.1.5 | direct runtime | MIT | LICENCE.rst | Copyright (c) 2010 openpyxl |
| [packaging](https://pypi.org/project/packaging/26.4/) | 26.4 | supporting pin | Apache-2.0 OR BSD-2-Clause | LICENSE, LICENSE.APACHE, LICENSE.BSD | — |
| [pandas](https://pypi.org/project/pandas/3.1.2/) | 3.1.2 | direct runtime | BSD-3-Clause | LICENSE, LICENSE-APACHE, LICENSE-BOOST, LICENSE-MIT | Copyright (c) 2008-2011, AQR Capital Management, LLC, Lambda Foundry, Inc. and PyData Development Team; Copyright (c) 2011-2026, Open source contributors. |
| [pip](https://pypi.org/project/pip/26.2.2/) | 26.2.2 | environment bootstrap | MIT | COPYING, LICENSE, LICENSE.APACHE, LICENSE.BSD, LICENSE.md, LICENSE.txt | Copyright 2012-2021  Eric Larson; Copyright (c) 1991 - 1995, Stichting Mathematisch Centrum Amsterdam, |
| [pluggy](https://pypi.org/project/pluggy/1.7.0/) | 1.7.0 | supporting pin | MIT | LICENSE | Copyright (c) 2015 holger krekel (rather uses bitbucket/hpk42) |
| [pyarrow](https://pypi.org/project/pyarrow/26.0.1/) | 26.0.1 | direct runtime | Apache-2.0 | LICENSE.txt, NOTICE.txt | Copyright (c) 2013 The Chromium Authors. All rights reserved.; Copyright 2015 The TensorFlow Authors. All Rights Reserved. |
| [pydantic](https://pypi.org/project/pydantic/2.14.4/) | 2.14.4 | direct runtime | MIT | LICENSE | Copyright (c) 2017 to present Pydantic Services Inc. and individual contributors. |
| [pydantic_core](https://pypi.org/project/pydantic_core/2.50.5/) | 2.50.5 | supporting pin | MIT | LICENSE | Copyright (c) 2022 Samuel Colvin |
| [Pygments](https://pypi.org/project/Pygments/2.21.0/) | 2.21.0 | supporting pin | BSD-2-Clause | LICENSE | Copyright (c) 2006-2022 by the respective authors (see AUTHORS file). |
| [pytest](https://pypi.org/project/pytest/9.2.0/) | 9.2.0 | verification | MIT | LICENSE | Copyright (c) 2004 Holger Krekel and others |
| [python-dateutil](https://pypi.org/project/python-dateutil/4.0.0/) | 4.0.0 | supporting pin | BSD-3-Clause | LICENSE | Copyright 2017- Paul Ganssle <paul@ganssle.io>; Copyright 2017- dateutil contributors (see AUTHORS file) |
| [python-dotenv](https://pypi.org/project/python-dotenv/1.2.4/) | 1.2.4 | supporting pin | BSD-3-Clause | LICENSE | Copyright (c) 2014, Saurabh Kumar (python-dotenv), 2013, Ted Tieken (django-dotenv-rw), 2013, Jacob Kaplan-Moss (django-dotenv) |
| [requests](https://pypi.org/project/requests/2.34.2/) | 2.34.2 | direct runtime | Apache-2.0 | LICENSE, NOTICE | Copyright 2019 Kenneth Reitz |
| [sniffio](https://pypi.org/project/sniffio/1.3.1/) | 1.3.1 | supporting pin | MIT OR Apache-2.0 | LICENSE, LICENSE.APACHE2, LICENSE.MIT | — |
| [truststore](https://pypi.org/project/truststore/0.10.5/) | 0.10.5 | supporting pin | MIT | LICENSE | Copyright (c) 2022 Seth Michael Larson |
| [typing-inspection](https://pypi.org/project/typing-inspection/0.4.5/) | 0.4.5 | supporting pin | MIT | LICENSE | — |
| [typing_extensions](https://pypi.org/project/typing_extensions/4.16.0/) | 4.16.0 | supporting pin | PSF-2.0 | LICENSE | Copyright (c) 1991 - 1995, Stichting Mathematisch Centrum Amsterdam, |
| [tzdata](https://pypi.org/project/tzdata/2026.6/) | 2026.6 | supporting pin | Apache-2.0 | LICENSE, LICENSE_APACHE | Copyright (c) 2020, Paul Ganssle (Google); Copyright (c) 2026, Stan Ulbrych |
| [urllib3](https://pypi.org/project/urllib3/2.8.1/) | 2.8.1 | supporting pin | MIT | LICENSE.txt | Copyright (c) 2008-2020 Andrey Petrov and contributors. |
| [waitress](https://pypi.org/project/waitress/3.0.2/) | 3.0.2 | direct runtime | ZPL 2.1 | LICENSE.txt | — |
| [Werkzeug](https://pypi.org/project/Werkzeug/3.1.9/) | 3.1.9 | direct runtime | BSD-3-Clause | LICENSE.txt | Copyright 2007 Pallets |

## Frontend lock and Windows installation

| Package | Version | Role | Windows setup status | Declared license metadata | Observed notice files | Observed copyright excerpts |
| --- | --- | --- | --- | --- | --- | --- |
| [@alloc/quick-lru](https://www.npmjs.com/package/@alloc/quick-lru/v/5.3.0) | 5.3.0 | transitive build | installed locally | MIT | license | — |
| [@babel/code-frame](https://www.npmjs.com/package/@babel/code-frame/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/compat-data](https://www.npmjs.com/package/@babel/compat-data/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/core](https://www.npmjs.com/package/@babel/core/v/7.29.19) | 7.29.19 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/generator](https://www.npmjs.com/package/@babel/generator/v/7.29.19) | 7.29.19 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-compilation-targets](https://www.npmjs.com/package/@babel/helper-compilation-targets/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-globals](https://www.npmjs.com/package/@babel/helper-globals/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-module-imports](https://www.npmjs.com/package/@babel/helper-module-imports/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-module-transforms](https://www.npmjs.com/package/@babel/helper-module-transforms/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-string-parser](https://www.npmjs.com/package/@babel/helper-string-parser/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-validator-identifier](https://www.npmjs.com/package/@babel/helper-validator-identifier/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helper-validator-option](https://www.npmjs.com/package/@babel/helper-validator-option/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/helpers](https://www.npmjs.com/package/@babel/helpers/v/7.29.19) | 7.29.19 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors; Copyright (c) 2014-present, Facebook, Inc. (ONLY ./src/helpers/regenerator* files) |
| [@babel/parser](https://www.npmjs.com/package/@babel/parser/v/7.29.19) | 7.29.19 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2012-2014 by various contributors (see AUTHORS) |
| [@babel/template](https://www.npmjs.com/package/@babel/template/v/7.29.17) | 7.29.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/traverse](https://www.npmjs.com/package/@babel/traverse/v/7.29.18) | 7.29.18 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@babel/types](https://www.npmjs.com/package/@babel/types/v/7.29.18) | 7.29.18 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present Sebastian McKenzie and other contributors |
| [@emnapi/runtime](https://www.npmjs.com/package/@emnapi/runtime/v/1.11.3) | 1.11.3 | transitive runtime/optional | lock only | MIT | — | — |
| [@eslint-community/eslint-utils](https://www.npmjs.com/package/@eslint-community/eslint-utils/v/4.10.1) | 4.10.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Toru Nagashima |
| [eslint-visitor-keys](https://www.npmjs.com/package/eslint-visitor-keys/v/3.4.3) | 3.4.3 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@eslint-community/regexpp](https://www.npmjs.com/package/@eslint-community/regexpp/v/4.12.4) | 4.12.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Toru Nagashima |
| [@eslint/config-array](https://www.npmjs.com/package/@eslint/config-array/v/0.21.2) | 0.21.2 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [balanced-match](https://www.npmjs.com/package/balanced-match/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2013 Julian Gruber &lt;julian@juliangruber.com&gt; |
| [brace-expansion](https://www.npmjs.com/package/brace-expansion/v/1.1.22) | 1.1.22 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Julian Gruber <julian@juliangruber.com> |
| [minimatch](https://www.npmjs.com/package/minimatch/v/3.1.5) | 3.1.5 | transitive build | installed locally | ISC | LICENSE | — |
| [@eslint/config-helpers](https://www.npmjs.com/package/@eslint/config-helpers/v/0.4.2) | 0.4.2 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@eslint/core](https://www.npmjs.com/package/@eslint/core/v/0.17.0) | 0.17.0 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@eslint/eslintrc](https://www.npmjs.com/package/@eslint/eslintrc/v/3.3.7) | 3.3.7 | transitive build | installed locally | MIT | LICENSE | — |
| [balanced-match](https://www.npmjs.com/package/balanced-match/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2013 Julian Gruber &lt;julian@juliangruber.com&gt; |
| [brace-expansion](https://www.npmjs.com/package/brace-expansion/v/1.1.22) | 1.1.22 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Julian Gruber <julian@juliangruber.com> |
| [globals](https://www.npmjs.com/package/globals/v/14.0.0) | 14.0.0 | transitive build | installed locally | MIT | license | — |
| [minimatch](https://www.npmjs.com/package/minimatch/v/3.1.5) | 3.1.5 | transitive build | installed locally | ISC | LICENSE | — |
| [@eslint/js](https://www.npmjs.com/package/@eslint/js/v/9.39.5) | 9.39.5 | transitive build | installed locally | MIT | LICENSE | — |
| [@eslint/object-schema](https://www.npmjs.com/package/@eslint/object-schema/v/2.1.7) | 2.1.7 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@eslint/plugin-kit](https://www.npmjs.com/package/@eslint/plugin-kit/v/0.4.1) | 0.4.1 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@humanfs/core](https://www.npmjs.com/package/@humanfs/core/v/0.19.2) | 0.19.2 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@humanfs/node](https://www.npmjs.com/package/@humanfs/node/v/0.16.8) | 0.16.8 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@humanfs/types](https://www.npmjs.com/package/@humanfs/types/v/0.15.0) | 0.15.0 | transitive build | installed locally | Apache-2.0 | — | — |
| [@humanwhocodes/module-importer](https://www.npmjs.com/package/@humanwhocodes/module-importer/v/1.0.1) | 1.0.1 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@humanwhocodes/retry](https://www.npmjs.com/package/@humanwhocodes/retry/v/0.4.3) | 0.4.3 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@img/colour](https://www.npmjs.com/package/@img/colour/v/1.1.0) | 1.1.0 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2012 Heather Arthur; Copyright (c) 2011-2016 Heather Arthur <fayearthur@gmail.com>. |
| [@img/sharp-darwin-arm64](https://www.npmjs.com/package/@img/sharp-darwin-arm64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-darwin-x64](https://www.npmjs.com/package/@img/sharp-darwin-x64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-freebsd-wasm32](https://www.npmjs.com/package/@img/sharp-freebsd-wasm32/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-libvips-darwin-arm64](https://www.npmjs.com/package/@img/sharp-libvips-darwin-arm64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-darwin-x64](https://www.npmjs.com/package/@img/sharp-libvips-darwin-x64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linux-arm](https://www.npmjs.com/package/@img/sharp-libvips-linux-arm/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linux-arm64](https://www.npmjs.com/package/@img/sharp-libvips-linux-arm64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linux-ppc64](https://www.npmjs.com/package/@img/sharp-libvips-linux-ppc64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linux-riscv64](https://www.npmjs.com/package/@img/sharp-libvips-linux-riscv64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linux-s390x](https://www.npmjs.com/package/@img/sharp-libvips-linux-s390x/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linux-x64](https://www.npmjs.com/package/@img/sharp-libvips-linux-x64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linuxmusl-arm64](https://www.npmjs.com/package/@img/sharp-libvips-linuxmusl-arm64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-libvips-linuxmusl-x64](https://www.npmjs.com/package/@img/sharp-libvips-linuxmusl-x64/v/1.3.5) | 1.3.5 | transitive runtime/optional | lock only | LGPL-3.0-or-later | — | — |
| [@img/sharp-linux-arm](https://www.npmjs.com/package/@img/sharp-linux-arm/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linux-arm64](https://www.npmjs.com/package/@img/sharp-linux-arm64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linux-ppc64](https://www.npmjs.com/package/@img/sharp-linux-ppc64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linux-riscv64](https://www.npmjs.com/package/@img/sharp-linux-riscv64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linux-s390x](https://www.npmjs.com/package/@img/sharp-linux-s390x/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linux-x64](https://www.npmjs.com/package/@img/sharp-linux-x64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linuxmusl-arm64](https://www.npmjs.com/package/@img/sharp-linuxmusl-arm64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-linuxmusl-x64](https://www.npmjs.com/package/@img/sharp-linuxmusl-x64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-wasm32](https://www.npmjs.com/package/@img/sharp-wasm32/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 AND LGPL-3.0-or-later AND MIT | — | — |
| [@img/sharp-webcontainers-wasm32](https://www.npmjs.com/package/@img/sharp-webcontainers-wasm32/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 | — | — |
| [@img/sharp-win32-arm64](https://www.npmjs.com/package/@img/sharp-win32-arm64/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 AND LGPL-3.0-or-later | — | — |
| [@img/sharp-win32-ia32](https://www.npmjs.com/package/@img/sharp-win32-ia32/v/0.35.6) | 0.35.6 | transitive runtime/optional | lock only | Apache-2.0 AND LGPL-3.0-or-later | — | — |
| [@img/sharp-win32-x64](https://www.npmjs.com/package/@img/sharp-win32-x64/v/0.35.6) | 0.35.6 | transitive runtime/optional | installed locally | Apache-2.0 AND LGPL-3.0-or-later | LICENSE | — |
| [@isaacs/nonrecursive-glob-match](https://www.npmjs.com/package/@isaacs/nonrecursive-glob-match/v/1.1.0) | 1.1.0 | transitive build | installed locally | BlueOak-1.0.0 | LICENSE.md | — |
| [@jridgewell/gen-mapping](https://www.npmjs.com/package/@jridgewell/gen-mapping/v/0.3.13) | 0.3.13 | transitive build | installed locally | MIT | LICENSE | Copyright 2024 Justin Ridgewell <justin@ridgewell.name> |
| [@jridgewell/remapping](https://www.npmjs.com/package/@jridgewell/remapping/v/2.3.5) | 2.3.5 | transitive build | installed locally | MIT | LICENSE | Copyright 2024 Justin Ridgewell <justin@ridgewell.name> |
| [@jridgewell/resolve-uri](https://www.npmjs.com/package/@jridgewell/resolve-uri/v/3.1.3) | 3.1.3 | transitive build | installed locally | MIT | LICENSE | Copyright 2019 Justin Ridgewell <jridgewell@google.com> |
| [@jridgewell/sourcemap-codec](https://www.npmjs.com/package/@jridgewell/sourcemap-codec/v/1.6.0) | 1.6.0 | transitive build | installed locally | MIT | LICENSE | Copyright 2024 Justin Ridgewell <justin@ridgewell.name> |
| [@jridgewell/trace-mapping](https://www.npmjs.com/package/@jridgewell/trace-mapping/v/0.3.31) | 0.3.31 | transitive build | installed locally | MIT | LICENSE | Copyright 2024 Justin Ridgewell <justin@ridgewell.name> |
| [@next/env](https://www.npmjs.com/package/@next/env/v/16.5.1) | 16.5.1 | transitive runtime/optional | installed locally | MIT | license.md | Copyright (c) 2025 Vercel, Inc. |
| [@next/eslint-plugin-next](https://www.npmjs.com/package/@next/eslint-plugin-next/v/16.5.1) | 16.5.1 | transitive build | installed locally | MIT | license.md | Copyright (c) 2025 Vercel, Inc. |
| [@eslint-community/eslint-utils](https://www.npmjs.com/package/@eslint-community/eslint-utils/v/4.9.1) | 4.9.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Toru Nagashima |
| [eslint-visitor-keys](https://www.npmjs.com/package/eslint-visitor-keys/v/3.4.3) | 3.4.3 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [@next/safe-image-optimization](https://www.npmjs.com/package/@next/safe-image-optimization/v/0.0.5) | 0.0.5 | transitive runtime/optional | installed locally | MIT | license.md | Copyright (c) 2026 Vercel, Inc. |
| [@next/safe-image-optimization-darwin-arm64](https://www.npmjs.com/package/@next/safe-image-optimization-darwin-arm64/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-darwin-x64](https://www.npmjs.com/package/@next/safe-image-optimization-darwin-x64/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-freebsd-wasm](https://www.npmjs.com/package/@next/safe-image-optimization-freebsd-wasm/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-linux-arm64-gnu](https://www.npmjs.com/package/@next/safe-image-optimization-linux-arm64-gnu/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-linux-arm64-musl](https://www.npmjs.com/package/@next/safe-image-optimization-linux-arm64-musl/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-linux-riscv64-gnu](https://www.npmjs.com/package/@next/safe-image-optimization-linux-riscv64-gnu/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-linux-x64-gnu](https://www.npmjs.com/package/@next/safe-image-optimization-linux-x64-gnu/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-linux-x64-musl](https://www.npmjs.com/package/@next/safe-image-optimization-linux-x64-musl/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-webcontainers-wasm](https://www.npmjs.com/package/@next/safe-image-optimization-webcontainers-wasm/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-win32-arm64-msvc](https://www.npmjs.com/package/@next/safe-image-optimization-win32-arm64-msvc/v/0.0.5) | 0.0.5 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/safe-image-optimization-win32-x64-msvc](https://www.npmjs.com/package/@next/safe-image-optimization-win32-x64-msvc/v/0.0.5) | 0.0.5 | transitive runtime/optional | installed locally | MIT | license.md | Copyright (c) 2026 Vercel, Inc. |
| [@next/swc-darwin-arm64](https://www.npmjs.com/package/@next/swc-darwin-arm64/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-darwin-x64](https://www.npmjs.com/package/@next/swc-darwin-x64/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-linux-arm64-gnu](https://www.npmjs.com/package/@next/swc-linux-arm64-gnu/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-linux-arm64-musl](https://www.npmjs.com/package/@next/swc-linux-arm64-musl/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-linux-x64-gnu](https://www.npmjs.com/package/@next/swc-linux-x64-gnu/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-linux-x64-musl](https://www.npmjs.com/package/@next/swc-linux-x64-musl/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-win32-arm64-msvc](https://www.npmjs.com/package/@next/swc-win32-arm64-msvc/v/16.5.1) | 16.5.1 | transitive runtime/optional | lock only | MIT | — | — |
| [@next/swc-win32-x64-msvc](https://www.npmjs.com/package/@next/swc-win32-x64-msvc/v/16.5.1) | 16.5.1 | transitive runtime/optional | installed locally | MIT | license.md | Copyright (c) 2025 Vercel, Inc. |
| [@nodelib/fs.scandir](https://www.npmjs.com/package/@nodelib/fs.scandir/v/2.1.5) | 2.1.5 | transitive build | installed locally | MIT | LICENSE | — |
| [@nodelib/fs.stat](https://www.npmjs.com/package/@nodelib/fs.stat/v/2.0.5) | 2.0.5 | transitive build | installed locally | MIT | LICENSE | — |
| [@nodelib/fs.walk](https://www.npmjs.com/package/@nodelib/fs.walk/v/1.2.8) | 1.2.8 | transitive build | installed locally | MIT | LICENSE | — |
| [@nolyfill/is-core-module](https://www.npmjs.com/package/@nolyfill/is-core-module/v/1.0.39) | 1.0.39 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Sukka |
| [@reduxjs/toolkit](https://www.npmjs.com/package/@reduxjs/toolkit/v/2.16.0) | 2.16.0 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2018 Mark Erikson |
| [@rtsao/scc](https://www.npmjs.com/package/@rtsao/scc/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Ryan Tsao |
| [@standard-schema/spec](https://www.npmjs.com/package/@standard-schema/spec/v/1.1.0) | 1.1.0 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2024 Colin McDonnell |
| [@standard-schema/utils](https://www.npmjs.com/package/@standard-schema/utils/v/0.3.0) | 0.3.0 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2024 Fabian Hiller |
| [@swc/helpers](https://www.npmjs.com/package/@swc/helpers/v/0.5.24) | 0.5.24 | transitive runtime/optional | installed locally | Apache-2.0 | LICENSE | Copyright 2024 SWC contributors. |
| [@tailwindcss/node](https://www.npmjs.com/package/@tailwindcss/node/v/4.3.3) | 4.3.3 | transitive build | installed locally | MIT | LICENSE | — |
| [@tailwindcss/oxide](https://www.npmjs.com/package/@tailwindcss/oxide/v/4.3.3) | 4.3.3 | transitive build | installed locally | MIT | LICENSE | — |
| [@tailwindcss/oxide-android-arm64](https://www.npmjs.com/package/@tailwindcss/oxide-android-arm64/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-darwin-arm64](https://www.npmjs.com/package/@tailwindcss/oxide-darwin-arm64/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-darwin-x64](https://www.npmjs.com/package/@tailwindcss/oxide-darwin-x64/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-freebsd-x64](https://www.npmjs.com/package/@tailwindcss/oxide-freebsd-x64/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-linux-arm-gnueabihf](https://www.npmjs.com/package/@tailwindcss/oxide-linux-arm-gnueabihf/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-linux-arm64-gnu](https://www.npmjs.com/package/@tailwindcss/oxide-linux-arm64-gnu/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-linux-arm64-musl](https://www.npmjs.com/package/@tailwindcss/oxide-linux-arm64-musl/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-linux-x64-gnu](https://www.npmjs.com/package/@tailwindcss/oxide-linux-x64-gnu/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-linux-x64-musl](https://www.npmjs.com/package/@tailwindcss/oxide-linux-x64-musl/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-wasm32-wasi](https://www.npmjs.com/package/@tailwindcss/oxide-wasm32-wasi/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-win32-arm64-msvc](https://www.npmjs.com/package/@tailwindcss/oxide-win32-arm64-msvc/v/4.3.3) | 4.3.3 | transitive build | lock only | MIT | — | — |
| [@tailwindcss/oxide-win32-x64-msvc](https://www.npmjs.com/package/@tailwindcss/oxide-win32-x64-msvc/v/4.3.3) | 4.3.3 | transitive build | installed locally | MIT | LICENSE | — |
| [@tailwindcss/turbopack](https://www.npmjs.com/package/@tailwindcss/turbopack/v/4.3.3) | 4.3.3 | direct build | installed locally | MIT | LICENSE | — |
| [@types/d3-array](https://www.npmjs.com/package/@types/d3-array/v/3.2.2) | 3.2.2 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-color](https://www.npmjs.com/package/@types/d3-color/v/3.1.3) | 3.1.3 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-ease](https://www.npmjs.com/package/@types/d3-ease/v/3.0.2) | 3.0.2 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-interpolate](https://www.npmjs.com/package/@types/d3-interpolate/v/3.0.4) | 3.0.4 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-path](https://www.npmjs.com/package/@types/d3-path/v/3.1.1) | 3.1.1 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-scale](https://www.npmjs.com/package/@types/d3-scale/v/4.0.9) | 4.0.9 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-shape](https://www.npmjs.com/package/@types/d3-shape/v/3.2.0) | 3.2.0 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-time](https://www.npmjs.com/package/@types/d3-time/v/3.0.4) | 3.0.4 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/d3-timer](https://www.npmjs.com/package/@types/d3-timer/v/3.0.2) | 3.0.2 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@types/estree](https://www.npmjs.com/package/@types/estree/v/1.0.11) | 1.0.11 | transitive build | installed locally | MIT | LICENSE | — |
| [@types/json-schema](https://www.npmjs.com/package/@types/json-schema/v/7.0.15) | 7.0.15 | transitive build | installed locally | MIT | LICENSE | — |
| [@types/json5](https://www.npmjs.com/package/@types/json5/v/0.0.29) | 0.0.29 | transitive build | installed locally | MIT | — | — |
| [@types/use-sync-external-store](https://www.npmjs.com/package/@types/use-sync-external-store/v/0.0.6) | 0.0.6 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [@typescript-eslint/eslint-plugin](https://www.npmjs.com/package/@typescript-eslint/eslint-plugin/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [ignore](https://www.npmjs.com/package/ignore/v/7.0.18) | 7.0.18 | transitive build | installed locally | MIT | LICENSE-MIT | Copyright (c) 2013 Kael Zhang <i@kael.me>, contributors |
| [@typescript-eslint/parser](https://www.npmjs.com/package/@typescript-eslint/parser/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [@typescript-eslint/project-service](https://www.npmjs.com/package/@typescript-eslint/project-service/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2025 typescript-eslint and other contributors |
| [@typescript-eslint/scope-manager](https://www.npmjs.com/package/@typescript-eslint/scope-manager/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [@typescript-eslint/tsconfig-utils](https://www.npmjs.com/package/@typescript-eslint/tsconfig-utils/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2025 typescript-eslint and other contributors |
| [@typescript-eslint/type-utils](https://www.npmjs.com/package/@typescript-eslint/type-utils/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 typescript-eslint and other contributors |
| [@typescript-eslint/types](https://www.npmjs.com/package/@typescript-eslint/types/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [@typescript-eslint/typescript-estree](https://www.npmjs.com/package/@typescript-eslint/typescript-estree/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [semver](https://www.npmjs.com/package/semver/v/7.8.6) | 7.8.6 | transitive build | installed locally | ISC | LICENSE | — |
| [@typescript-eslint/utils](https://www.npmjs.com/package/@typescript-eslint/utils/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [@typescript-eslint/visitor-keys](https://www.npmjs.com/package/@typescript-eslint/visitor-keys/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [@unrs/resolver-binding-android-arm-eabi](https://www.npmjs.com/package/@unrs/resolver-binding-android-arm-eabi/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-android-arm64](https://www.npmjs.com/package/@unrs/resolver-binding-android-arm64/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-darwin-arm64](https://www.npmjs.com/package/@unrs/resolver-binding-darwin-arm64/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-darwin-x64](https://www.npmjs.com/package/@unrs/resolver-binding-darwin-x64/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-freebsd-x64](https://www.npmjs.com/package/@unrs/resolver-binding-freebsd-x64/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-arm-gnueabihf](https://www.npmjs.com/package/@unrs/resolver-binding-linux-arm-gnueabihf/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-arm-musleabihf](https://www.npmjs.com/package/@unrs/resolver-binding-linux-arm-musleabihf/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-arm64-gnu](https://www.npmjs.com/package/@unrs/resolver-binding-linux-arm64-gnu/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-arm64-musl](https://www.npmjs.com/package/@unrs/resolver-binding-linux-arm64-musl/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-loong64-gnu](https://www.npmjs.com/package/@unrs/resolver-binding-linux-loong64-gnu/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-loong64-musl](https://www.npmjs.com/package/@unrs/resolver-binding-linux-loong64-musl/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-ppc64-gnu](https://www.npmjs.com/package/@unrs/resolver-binding-linux-ppc64-gnu/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-riscv64-gnu](https://www.npmjs.com/package/@unrs/resolver-binding-linux-riscv64-gnu/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-riscv64-musl](https://www.npmjs.com/package/@unrs/resolver-binding-linux-riscv64-musl/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-s390x-gnu](https://www.npmjs.com/package/@unrs/resolver-binding-linux-s390x-gnu/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-x64-gnu](https://www.npmjs.com/package/@unrs/resolver-binding-linux-x64-gnu/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-linux-x64-musl](https://www.npmjs.com/package/@unrs/resolver-binding-linux-x64-musl/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-openharmony-arm64](https://www.npmjs.com/package/@unrs/resolver-binding-openharmony-arm64/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-win32-arm64-msvc](https://www.npmjs.com/package/@unrs/resolver-binding-win32-arm64-msvc/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-win32-ia32-msvc](https://www.npmjs.com/package/@unrs/resolver-binding-win32-ia32-msvc/v/1.13.0) | 1.13.0 | transitive build | lock only | MIT | — | — |
| [@unrs/resolver-binding-win32-x64-msvc](https://www.npmjs.com/package/@unrs/resolver-binding-win32-x64-msvc/v/1.13.0) | 1.13.0 | transitive build | installed locally | MIT | — | — |
| [acorn](https://www.npmjs.com/package/acorn/v/8.19.2) | 8.19.2 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2012-2022 by various contributors (see AUTHORS) |
| [acorn-jsx](https://www.npmjs.com/package/acorn-jsx/v/5.3.2) | 5.3.2 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2012-2017 by Ingvar Stepanyan |
| [ajv](https://www.npmjs.com/package/ajv/v/6.15.0) | 6.15.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015-2017 Evgeny Poberezkin |
| [ansi-styles](https://www.npmjs.com/package/ansi-styles/v/4.3.0) | 4.3.0 | transitive build | installed locally | MIT | license | — |
| [argparse](https://www.npmjs.com/package/argparse/v/2.0.1) | 2.0.1 | transitive build | installed locally | Python-2.0 | LICENSE | Copyright (c) 1991 - 1995, Stichting Mathematisch Centrum Amsterdam, |
| [aria-query](https://www.npmjs.com/package/aria-query/v/5.3.2) | 5.3.2 | transitive build | installed locally | Apache-2.0 | LICENSE | Copyright 2020 A11yance |
| [array-buffer-byte-length](https://www.npmjs.com/package/array-buffer-byte-length/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Inspect JS |
| [array-includes](https://www.npmjs.com/package/array-includes/v/3.2.1) | 3.2.1 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2015 Jordan Harband |
| [array.prototype.findlast](https://www.npmjs.com/package/array.prototype.findlast/v/1.2.5) | 1.2.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 ECMAScript Shims |
| [array.prototype.findlastindex](https://www.npmjs.com/package/array.prototype.findlastindex/v/1.2.6) | 1.2.6 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 ECMAScript Shims |
| [array.prototype.flat](https://www.npmjs.com/package/array.prototype.flat/v/1.3.3) | 1.3.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 ECMAScript Shims |
| [array.prototype.flatmap](https://www.npmjs.com/package/array.prototype.flatmap/v/1.3.3) | 1.3.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 ECMAScript Shims |
| [array.prototype.tosorted](https://www.npmjs.com/package/array.prototype.tosorted/v/1.1.4) | 1.1.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 ECMAScript Shims |
| [arraybuffer.prototype.slice](https://www.npmjs.com/package/arraybuffer.prototype.slice/v/1.0.4) | 1.0.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 ECMAScript Shims |
| [ast-types-flow](https://www.npmjs.com/package/ast-types-flow/v/0.0.8) | 0.0.8 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Kyle Davis |
| [async-function](https://www.npmjs.com/package/async-function/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2016 EduardoRFS |
| [available-typed-arrays](https://www.npmjs.com/package/available-typed-arrays/v/1.0.7) | 1.0.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Inspect JS |
| [axe-core](https://www.npmjs.com/package/axe-core/v/4.14.1) | 4.14.1 | transitive build | installed locally | MPL-2.0 | LICENSE, LICENSE-3RD-PARTY.txt | Copyright (c) 2014 Yehuda Katz, Tom Dale, Stefan Penner and contributors; Copyright (c) 2010, Linden Research, Inc. |
| [axobject-query](https://www.npmjs.com/package/axobject-query/v/4.1.0) | 4.1.0 | transitive build | installed locally | Apache-2.0 | LICENSE | Copyright 2020 A11yance |
| [balanced-match](https://www.npmjs.com/package/balanced-match/v/4.0.4) | 4.0.4 | transitive build | installed locally | MIT | LICENSE.md | — |
| [baseline-browser-mapping](https://www.npmjs.com/package/baseline-browser-mapping/v/2.11.44) | 2.11.44 | transitive runtime/optional | installed locally | Apache-2.0 | LICENSE.txt | — |
| [brace-expansion](https://www.npmjs.com/package/brace-expansion/v/5.1.4) | 5.1.4 | transitive build | installed locally | MIT | LICENSE | — |
| [braces](https://www.npmjs.com/package/braces/v/3.0.3) | 3.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present, Jon Schlinkert. |
| [browserslist](https://www.npmjs.com/package/browserslist/v/4.29.6) | 4.29.6 | transitive build | installed locally | MIT | LICENSE | Copyright 2014 Andrey Sitnik <andrey@sitnik.es> and other contributors |
| [call-bind](https://www.npmjs.com/package/call-bind/v/1.0.9) | 1.0.9 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Jordan Harband |
| [call-bind-apply-helpers](https://www.npmjs.com/package/call-bind-apply-helpers/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [call-bound](https://www.npmjs.com/package/call-bound/v/1.0.4) | 1.0.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [callsites](https://www.npmjs.com/package/callsites/v/3.1.0) | 3.1.0 | transitive build | installed locally | MIT | license | — |
| [caniuse-lite](https://www.npmjs.com/package/caniuse-lite/v/1.0.30001833) | 1.0.30001833 | transitive runtime/optional | installed locally | CC-BY-4.0 | LICENSE | — |
| [chalk](https://www.npmjs.com/package/chalk/v/4.1.2) | 4.1.2 | transitive build | installed locally | MIT | license | — |
| [client-only](https://www.npmjs.com/package/client-only/v/0.0.1) | 0.0.1 | transitive runtime/optional | installed locally | MIT | — | — |
| [color-convert](https://www.npmjs.com/package/color-convert/v/2.0.1) | 2.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2011-2016 Heather Arthur <fayearthur@gmail.com> |
| [color-name](https://www.npmjs.com/package/color-name/v/1.1.4) | 1.1.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Dmitry Ivanov |
| [concat-map](https://www.npmjs.com/package/concat-map/v/0.0.1) | 0.0.1 | transitive build | installed locally | MIT | LICENSE | — |
| [convert-source-map](https://www.npmjs.com/package/convert-source-map/v/2.0.0) | 2.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright 2013 Thorsten Lorenz. |
| [cross-spawn](https://www.npmjs.com/package/cross-spawn/v/7.1.2) | 7.1.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Made With MOXY Lda <hello@moxy.studio> |
| [d3-array](https://www.npmjs.com/package/d3-array/v/3.2.5) | 3.2.5 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-color](https://www.npmjs.com/package/d3-color/v/3.1.1) | 3.1.1 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-ease](https://www.npmjs.com/package/d3-ease/v/3.0.2) | 3.0.2 | transitive runtime/optional | installed locally | BSD-3-Clause | LICENSE | Copyright 2010-2026 Mike Bostock; Copyright 2001 Robert Penner |
| [d3-format](https://www.npmjs.com/package/d3-format/v/3.1.3) | 3.1.3 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-interpolate](https://www.npmjs.com/package/d3-interpolate/v/3.0.2) | 3.0.2 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-path](https://www.npmjs.com/package/d3-path/v/3.1.1) | 3.1.1 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2015-2026 Mike Bostock |
| [d3-scale](https://www.npmjs.com/package/d3-scale/v/4.0.3) | 4.0.3 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-shape](https://www.npmjs.com/package/d3-shape/v/3.2.1) | 3.2.1 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-time](https://www.npmjs.com/package/d3-time/v/3.1.1) | 3.1.1 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-time-format](https://www.npmjs.com/package/d3-time-format/v/4.1.1) | 4.1.1 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [d3-timer](https://www.npmjs.com/package/d3-timer/v/3.0.2) | 3.0.2 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2010-2026 Mike Bostock |
| [damerau-levenshtein](https://www.npmjs.com/package/damerau-levenshtein/v/1.0.8) | 1.0.8 | transitive build | installed locally | BSD-2-Clause | LICENSE | Copyright (c) 2018, Tadeusz Łazurski |
| [data-view-buffer](https://www.npmjs.com/package/data-view-buffer/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Jordan Harband |
| [data-view-byte-length](https://www.npmjs.com/package/data-view-byte-length/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [data-view-byte-offset](https://www.npmjs.com/package/data-view-byte-offset/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [debug](https://www.npmjs.com/package/debug/v/4.4.3) | 4.4.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-2017 TJ Holowaychuk <tj@vision-media.ca>; Copyright (c) 2018-2021 Josh Junon |
| [decimal.js-light](https://www.npmjs.com/package/decimal.js-light/v/2.5.1) | 2.5.1 | transitive runtime/optional | installed locally | MIT | LICENCE.md | Copyright (c) 2020 Michael Mclaughlin |
| [deep-is](https://www.npmjs.com/package/deep-is/v/0.1.4) | 0.1.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2012, 2013 Thorsten Lorenz <thlorenz@gmx.de>; Copyright (c) 2012 James Halliday <mail@substack.net> |
| [define-data-property](https://www.npmjs.com/package/define-data-property/v/1.1.4) | 1.1.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Jordan Harband |
| [define-properties](https://www.npmjs.com/package/define-properties/v/1.2.1) | 1.2.1 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2015 Jordan Harband |
| [detect-libc](https://www.npmjs.com/package/detect-libc/v/2.1.2) | 2.1.2 | transitive runtime/optional | installed locally | Apache-2.0 | LICENSE | — |
| [doctrine](https://www.npmjs.com/package/doctrine/v/2.1.0) | 2.1.0 | transitive build | installed locally | Apache-2.0 | LICENSE, LICENSE.closure-compiler, LICENSE.esprima | — |
| [dunder-proto](https://www.npmjs.com/package/dunder-proto/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 ECMAScript Shims |
| [electron-to-chromium](https://www.npmjs.com/package/electron-to-chromium/v/1.5.507) | 1.5.507 | transitive build | installed locally | ISC | LICENSE | Copyright 2018 Kilian Valkhof |
| [emoji-regex](https://www.npmjs.com/package/emoji-regex/v/9.2.2) | 9.2.2 | transitive build | installed locally | MIT | LICENSE-MIT.txt | — |
| [enhanced-resolve](https://www.npmjs.com/package/enhanced-resolve/v/5.27.3) | 5.27.3 | transitive build | installed locally | MIT | LICENSE | — |
| [es-abstract](https://www.npmjs.com/package/es-abstract/v/1.24.2) | 1.24.2 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2015 Jordan Harband |
| [es-abstract-get](https://www.npmjs.com/package/es-abstract-get/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2026 Jordan Harband |
| [es-define-property](https://www.npmjs.com/package/es-define-property/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [es-errors](https://www.npmjs.com/package/es-errors/v/1.3.0) | 1.3.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [es-iterator-helpers](https://www.npmjs.com/package/es-iterator-helpers/v/1.4.0) | 1.4.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 ECMAScript Shims |
| [es-object-atoms](https://www.npmjs.com/package/es-object-atoms/v/1.1.2) | 1.1.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [es-set-tostringtag](https://www.npmjs.com/package/es-set-tostringtag/v/2.1.0) | 2.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 ECMAScript Shims |
| [es-shim-unscopables](https://www.npmjs.com/package/es-shim-unscopables/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Jordan Harband |
| [es-to-primitive](https://www.npmjs.com/package/es-to-primitive/v/1.3.4) | 1.3.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [es-toolkit](https://www.npmjs.com/package/es-toolkit/v/1.54.0) | 1.54.0 | transitive runtime/optional | installed locally | MIT | LICENSE, NOTICE | Copyright (c) 2024 Viva Republica, Inc. |
| [escalade](https://www.npmjs.com/package/escalade/v/3.2.0) | 3.2.0 | transitive build | installed locally | MIT | license | — |
| [escape-string-regexp](https://www.npmjs.com/package/escape-string-regexp/v/4.0.0) | 4.0.0 | transitive build | installed locally | MIT | license | — |
| [eslint](https://www.npmjs.com/package/eslint/v/9.39.5) | 9.39.5 | direct build | installed locally | MIT | LICENSE | — |
| [eslint-config-next](https://www.npmjs.com/package/eslint-config-next/v/16.5.1) | 16.5.1 | direct build | installed locally | MIT | license.md | Copyright (c) 2025 Vercel, Inc. |
| [balanced-match](https://www.npmjs.com/package/balanced-match/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2013 Julian Gruber &lt;julian@juliangruber.com&gt; |
| [brace-expansion](https://www.npmjs.com/package/brace-expansion/v/1.1.22) | 1.1.22 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Julian Gruber <julian@juliangruber.com> |
| [eslint-import-resolver-typescript](https://www.npmjs.com/package/eslint-import-resolver-typescript/v/3.10.1) | 3.10.1 | transitive build | installed locally | ISC | LICENSE | Copyright 2021 Alex Gorbatchev <alex.gorbatchev@gmail.com> |
| [eslint-plugin-import](https://www.npmjs.com/package/eslint-plugin-import/v/2.32.0) | 2.32.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Ben Mosher |
| [debug](https://www.npmjs.com/package/debug/v/3.2.7) | 3.2.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 TJ Holowaychuk <tj@vision-media.ca> |
| [eslint-plugin-jsx-a11y](https://www.npmjs.com/package/eslint-plugin-jsx-a11y/v/6.10.2) | 6.10.2 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2016 Ethan Cohen |
| [eslint-plugin-react](https://www.npmjs.com/package/eslint-plugin-react/v/7.37.5) | 7.37.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 Yannick Croissant |
| [minimatch](https://www.npmjs.com/package/minimatch/v/3.1.5) | 3.1.5 | transitive build | installed locally | ISC | LICENSE | — |
| [eslint-import-resolver-node](https://www.npmjs.com/package/eslint-import-resolver-node/v/0.3.10) | 0.3.10 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Ben Mosher |
| [debug](https://www.npmjs.com/package/debug/v/3.2.7) | 3.2.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 TJ Holowaychuk <tj@vision-media.ca> |
| [eslint-module-utils](https://www.npmjs.com/package/eslint-module-utils/v/2.14.0) | 2.14.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Ben Mosher |
| [debug](https://www.npmjs.com/package/debug/v/3.2.7) | 3.2.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 TJ Holowaychuk <tj@vision-media.ca> |
| [eslint-plugin-react-hooks](https://www.npmjs.com/package/eslint-plugin-react-hooks/v/7.1.1) | 7.1.1 | transitive build | installed locally | MIT | LICENSE | — |
| [eslint-scope](https://www.npmjs.com/package/eslint-scope/v/8.4.0) | 8.4.0 | transitive build | installed locally | BSD-2-Clause | LICENSE | Copyright (C) 2012-2013 Yusuke Suzuki (twitter: @Constellation) and other contributors. |
| [eslint-visitor-keys](https://www.npmjs.com/package/eslint-visitor-keys/v/5.0.1) | 5.0.1 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [balanced-match](https://www.npmjs.com/package/balanced-match/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2013 Julian Gruber &lt;julian@juliangruber.com&gt; |
| [brace-expansion](https://www.npmjs.com/package/brace-expansion/v/1.1.22) | 1.1.22 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Julian Gruber <julian@juliangruber.com> |
| [eslint-visitor-keys](https://www.npmjs.com/package/eslint-visitor-keys/v/4.2.1) | 4.2.1 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [minimatch](https://www.npmjs.com/package/minimatch/v/3.1.5) | 3.1.5 | transitive build | installed locally | ISC | LICENSE | — |
| [espree](https://www.npmjs.com/package/espree/v/10.4.0) | 10.4.0 | transitive build | installed locally | BSD-2-Clause | LICENSE | — |
| [eslint-visitor-keys](https://www.npmjs.com/package/eslint-visitor-keys/v/4.2.1) | 4.2.1 | transitive build | installed locally | Apache-2.0 | LICENSE | — |
| [esquery](https://www.npmjs.com/package/esquery/v/1.7.0) | 1.7.0 | transitive build | installed locally | BSD-3-Clause | license.txt | Copyright (c) 2013, Joel Feenstra |
| [esrecurse](https://www.npmjs.com/package/esrecurse/v/4.3.0) | 4.3.0 | transitive build | installed locally | BSD-2-Clause | — | — |
| [estraverse](https://www.npmjs.com/package/estraverse/v/5.3.0) | 5.3.0 | transitive build | installed locally | BSD-2-Clause | LICENSE.BSD | — |
| [esutils](https://www.npmjs.com/package/esutils/v/2.0.3) | 2.0.3 | transitive build | installed locally | BSD-2-Clause | LICENSE.BSD | — |
| [eventemitter3](https://www.npmjs.com/package/eventemitter3/v/5.0.4) | 5.0.4 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2014 Arnout Kazemier |
| [fast-deep-equal](https://www.npmjs.com/package/fast-deep-equal/v/3.1.3) | 3.1.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 Evgeny Poberezkin |
| [fast-glob](https://www.npmjs.com/package/fast-glob/v/3.3.1) | 3.3.1 | transitive build | installed locally | MIT | LICENSE | — |
| [glob-parent](https://www.npmjs.com/package/glob-parent/v/5.1.2) | 5.1.2 | transitive build | installed locally | ISC | LICENSE | Copyright (c) 2015, 2019 Elan Shanker |
| [fast-json-stable-stringify](https://www.npmjs.com/package/fast-json-stable-stringify/v/2.1.0) | 2.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 Evgeny Poberezkin; Copyright (c) 2013 James Halliday |
| [fast-levenshtein](https://www.npmjs.com/package/fast-levenshtein/v/2.0.6) | 2.0.6 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2013 [Ramesh Nair](http://www.hiddentao.com/) |
| [fastq](https://www.npmjs.com/package/fastq/v/1.20.5) | 1.20.5 | transitive build | installed locally | ISC | LICENSE | Copyright (c) 2015-2020, Matteo Collina <matteo.collina@gmail.com> |
| [file-entry-cache](https://www.npmjs.com/package/file-entry-cache/v/8.0.0) | 8.0.0 | transitive build | installed locally | MIT | LICENSE | — |
| [fill-range](https://www.npmjs.com/package/fill-range/v/7.1.1) | 7.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present, Jon Schlinkert. |
| [find-up](https://www.npmjs.com/package/find-up/v/5.0.0) | 5.0.0 | transitive build | installed locally | MIT | license | — |
| [flat-cache](https://www.npmjs.com/package/flat-cache/v/4.0.1) | 4.0.1 | transitive build | installed locally | MIT | LICENSE | — |
| [flatted](https://www.npmjs.com/package/flatted/v/3.6.1) | 3.6.1 | transitive build | installed locally | ISC | LICENSE | Copyright (c) 2018-2020, Andrea Giammarchi, @WebReflection |
| [for-each](https://www.npmjs.com/package/for-each/v/0.3.5) | 0.3.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2012 Raynos. |
| [framer-motion](https://www.npmjs.com/package/framer-motion/v/15.0.3) | 15.0.3 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2018 Framer B.V. |
| [function-bind](https://www.npmjs.com/package/function-bind/v/1.1.2) | 1.1.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Raynos. |
| [function.prototype.name](https://www.npmjs.com/package/function.prototype.name/v/1.2.0) | 1.2.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2016 Jordan Harband |
| [functions-have-names](https://www.npmjs.com/package/functions-have-names/v/1.2.3) | 1.2.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [generator-function](https://www.npmjs.com/package/generator-function/v/2.0.1) | 2.0.1 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2015 Tiancheng “Timothy” Gu |
| [gensync](https://www.npmjs.com/package/gensync/v/1.0.0-beta.2) | 1.0.0-beta.2 | transitive build | installed locally | MIT | LICENSE | Copyright 2018 Logan Smyth <loganfsmyth@gmail.com> |
| [get-intrinsic](https://www.npmjs.com/package/get-intrinsic/v/1.3.0) | 1.3.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Jordan Harband |
| [get-proto](https://www.npmjs.com/package/get-proto/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2025 Jordan Harband |
| [get-symbol-description](https://www.npmjs.com/package/get-symbol-description/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 Inspect JS |
| [get-tsconfig](https://www.npmjs.com/package/get-tsconfig/v/4.14.7) | 4.14.7 | transitive build | installed locally | MIT | LICENSE | — |
| [glob-parent](https://www.npmjs.com/package/glob-parent/v/6.0.2) | 6.0.2 | transitive build | installed locally | ISC | LICENSE | Copyright (c) 2015, 2019 Elan Shanker, 2021 Blaine Bublitz <blaine.bublitz@gmail.com>, Eric Schoffstall <yo@contra.io> and other contributors |
| [globals](https://www.npmjs.com/package/globals/v/16.4.0) | 16.4.0 | transitive build | installed locally | MIT | license | — |
| [globalthis](https://www.npmjs.com/package/globalthis/v/1.0.4) | 1.0.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2016 Jordan Harband |
| [gopd](https://www.npmjs.com/package/gopd/v/1.2.0) | 1.2.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Jordan Harband |
| [graceful-fs](https://www.npmjs.com/package/graceful-fs/v/4.2.12) | 4.2.12 | transitive build | installed locally | BlueOak-1.0.0 | LICENSE.md | — |
| [has-bigints](https://www.npmjs.com/package/has-bigints/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [has-flag](https://www.npmjs.com/package/has-flag/v/4.0.0) | 4.0.0 | transitive build | installed locally | MIT | license | — |
| [has-property-descriptors](https://www.npmjs.com/package/has-property-descriptors/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Inspect JS |
| [has-proto](https://www.npmjs.com/package/has-proto/v/1.2.0) | 1.2.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Inspect JS |
| [has-symbols](https://www.npmjs.com/package/has-symbols/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2016 Jordan Harband |
| [has-tostringtag](https://www.npmjs.com/package/has-tostringtag/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 Inspect JS |
| [hasown](https://www.npmjs.com/package/hasown/v/2.0.4) | 2.0.4 | transitive build | installed locally | MIT | LICENSE | — |
| [hermes-estree](https://www.npmjs.com/package/hermes-estree/v/0.25.1) | 0.25.1 | transitive build | installed locally | MIT | LICENSE | — |
| [hermes-parser](https://www.npmjs.com/package/hermes-parser/v/0.25.1) | 0.25.1 | transitive build | installed locally | MIT | LICENSE | — |
| [ignore](https://www.npmjs.com/package/ignore/v/5.3.2) | 5.3.2 | transitive build | installed locally | MIT | LICENSE-MIT | Copyright (c) 2013 Kael Zhang <i@kael.me>, contributors |
| [immer](https://www.npmjs.com/package/immer/v/11.2.14) | 11.2.14 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2017 Michel Weststrate |
| [import-fresh](https://www.npmjs.com/package/import-fresh/v/3.3.1) | 3.3.1 | transitive build | installed locally | MIT | license | — |
| [imurmurhash](https://www.npmjs.com/package/imurmurhash/v/0.1.4) | 0.1.4 | transitive build | installed locally | MIT | — | — |
| [internal-slot](https://www.npmjs.com/package/internal-slot/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [internmap](https://www.npmjs.com/package/internmap/v/2.0.3) | 2.0.3 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright 2021 Mike Bostock |
| [is-array-buffer](https://www.npmjs.com/package/is-array-buffer/v/3.0.5) | 3.0.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Chen Gengyuan, Inspect JS |
| [is-async-function](https://www.npmjs.com/package/is-async-function/v/2.1.1) | 2.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 Jordan Harband |
| [is-bigint](https://www.npmjs.com/package/is-bigint/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Jordan Harband |
| [is-boolean-object](https://www.npmjs.com/package/is-boolean-object/v/1.2.2) | 1.2.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-bun-module](https://www.npmjs.com/package/is-bun-module/v/2.0.0) | 2.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 SunsetTechuila |
| [semver](https://www.npmjs.com/package/semver/v/7.8.6) | 7.8.6 | transitive build | installed locally | ISC | LICENSE | — |
| [is-callable](https://www.npmjs.com/package/is-callable/v/1.2.7) | 1.2.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-core-module](https://www.npmjs.com/package/is-core-module/v/2.18.0) | 2.18.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 Dave Justice |
| [is-data-view](https://www.npmjs.com/package/is-data-view/v/1.0.3) | 1.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Inspect JS |
| [is-date-object](https://www.npmjs.com/package/is-date-object/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-document.all](https://www.npmjs.com/package/is-document.all/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2026 Inspect JS |
| [is-extglob](https://www.npmjs.com/package/is-extglob/v/2.1.1) | 2.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-2016, Jon Schlinkert |
| [is-finalizationregistry](https://www.npmjs.com/package/is-finalizationregistry/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Inspect JS |
| [is-generator-function](https://www.npmjs.com/package/is-generator-function/v/1.1.2) | 1.1.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 Jordan Harband |
| [is-glob](https://www.npmjs.com/package/is-glob/v/4.0.3) | 4.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-2017, Jon Schlinkert. |
| [is-map](https://www.npmjs.com/package/is-map/v/2.0.3) | 2.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Inspect JS |
| [is-negative-zero](https://www.npmjs.com/package/is-negative-zero/v/2.0.3) | 2.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 Jordan Harband |
| [is-number](https://www.npmjs.com/package/is-number/v/7.0.0) | 7.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present, Jon Schlinkert. |
| [is-number-object](https://www.npmjs.com/package/is-number-object/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-regex](https://www.npmjs.com/package/is-regex/v/1.2.1) | 1.2.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 Jordan Harband |
| [is-set](https://www.npmjs.com/package/is-set/v/2.0.3) | 2.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Inspect JS |
| [is-shared-array-buffer](https://www.npmjs.com/package/is-shared-array-buffer/v/1.0.4) | 1.0.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 Inspect JS |
| [is-string](https://www.npmjs.com/package/is-string/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-symbol](https://www.npmjs.com/package/is-symbol/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-typed-array](https://www.npmjs.com/package/is-typed-array/v/1.1.15) | 1.1.15 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [is-weakmap](https://www.npmjs.com/package/is-weakmap/v/2.0.2) | 2.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Inspect JS |
| [is-weakref](https://www.npmjs.com/package/is-weakref/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Inspect JS |
| [is-weakset](https://www.npmjs.com/package/is-weakset/v/2.0.4) | 2.0.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Inspect JS |
| [isarray](https://www.npmjs.com/package/isarray/v/2.0.5) | 2.0.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Julian Gruber <julian@juliangruber.com> |
| [isexe](https://www.npmjs.com/package/isexe/v/2.0.0) | 2.0.0 | transitive build | installed locally | ISC | LICENSE | — |
| [iterator.prototype](https://www.npmjs.com/package/iterator.prototype/v/1.1.5) | 1.1.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Jordan Harband |
| [jiti](https://www.npmjs.com/package/jiti/v/2.7.0) | 2.7.0 | transitive build | installed locally | MIT | LICENSE | — |
| [js-tokens](https://www.npmjs.com/package/js-tokens/v/4.0.0) | 4.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014, 2015, 2016, 2017, 2018 Simon Lydell |
| [js-yaml](https://www.npmjs.com/package/js-yaml/v/4.3.3) | 4.3.3 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2011-2015 by Vitaly Puzrin |
| [jsesc](https://www.npmjs.com/package/jsesc/v/3.1.0) | 3.1.0 | transitive build | installed locally | MIT | LICENSE-MIT.txt | — |
| [json-buffer](https://www.npmjs.com/package/json-buffer/v/3.0.1) | 3.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 Dominic Tarr |
| [json-schema-traverse](https://www.npmjs.com/package/json-schema-traverse/v/0.4.1) | 0.4.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 Evgeny Poberezkin |
| [json-stable-stringify-without-jsonify](https://www.npmjs.com/package/json-stable-stringify-without-jsonify/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | — |
| [json5](https://www.npmjs.com/package/json5/v/2.2.3) | 2.2.3 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2012-2018 Aseem Kishore, and [others]. |
| [jsx-ast-utils](https://www.npmjs.com/package/jsx-ast-utils/v/3.3.5) | 3.3.5 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2016 Ethan Cohen |
| [keyv](https://www.npmjs.com/package/keyv/v/4.5.4) | 4.5.4 | transitive build | installed locally | MIT | — | — |
| [language-subtag-registry](https://www.npmjs.com/package/language-subtag-registry/v/0.3.23) | 0.3.23 | transitive build | installed locally | CC0-1.0 | — | — |
| [language-tags](https://www.npmjs.com/package/language-tags/v/1.0.9) | 1.0.9 | transitive build | installed locally | MIT | — | — |
| [levn](https://www.npmjs.com/package/levn/v/0.4.1) | 0.4.1 | transitive build | installed locally | MIT | LICENSE | — |
| [lightningcss](https://www.npmjs.com/package/lightningcss/v/1.32.0) | 1.32.0 | transitive build | installed locally | MPL-2.0 | LICENSE | — |
| [lightningcss-android-arm64](https://www.npmjs.com/package/lightningcss-android-arm64/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-darwin-arm64](https://www.npmjs.com/package/lightningcss-darwin-arm64/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-darwin-x64](https://www.npmjs.com/package/lightningcss-darwin-x64/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-freebsd-x64](https://www.npmjs.com/package/lightningcss-freebsd-x64/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-linux-arm-gnueabihf](https://www.npmjs.com/package/lightningcss-linux-arm-gnueabihf/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-linux-arm64-gnu](https://www.npmjs.com/package/lightningcss-linux-arm64-gnu/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-linux-arm64-musl](https://www.npmjs.com/package/lightningcss-linux-arm64-musl/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-linux-x64-gnu](https://www.npmjs.com/package/lightningcss-linux-x64-gnu/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-linux-x64-musl](https://www.npmjs.com/package/lightningcss-linux-x64-musl/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-win32-arm64-msvc](https://www.npmjs.com/package/lightningcss-win32-arm64-msvc/v/1.32.0) | 1.32.0 | transitive build | lock only | MPL-2.0 | — | — |
| [lightningcss-win32-x64-msvc](https://www.npmjs.com/package/lightningcss-win32-x64-msvc/v/1.32.0) | 1.32.0 | transitive build | installed locally | MPL-2.0 | LICENSE | — |
| [locate-path](https://www.npmjs.com/package/locate-path/v/6.0.0) | 6.0.0 | transitive build | installed locally | MIT | license | — |
| [lodash.merge](https://www.npmjs.com/package/lodash.merge/v/4.6.2) | 4.6.2 | transitive build | installed locally | MIT | LICENSE | — |
| [loose-envify](https://www.npmjs.com/package/loose-envify/v/1.4.0) | 1.4.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Andres Suarez <zertosh@gmail.com> |
| [lru-cache](https://www.npmjs.com/package/lru-cache/v/5.1.1) | 5.1.1 | transitive build | installed locally | ISC | LICENSE | — |
| [lucide-react](https://www.npmjs.com/package/lucide-react/v/1.92.0) | 1.92.0 | direct runtime | installed locally | ISC | LICENSE | Copyright (c) 2026 Lucide Icons and Contributors; Copyright (c) 2013-present Cole Bemis |
| [magic-string](https://www.npmjs.com/package/magic-string/v/0.30.21) | 0.30.21 | transitive build | installed locally | MIT | LICENSE | Copyright 2018 Rich Harris |
| [math-intrinsics](https://www.npmjs.com/package/math-intrinsics/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 ECMAScript Shims |
| [merge2](https://www.npmjs.com/package/merge2/v/1.4.1) | 1.4.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-2020 Teambition |
| [micromatch](https://www.npmjs.com/package/micromatch/v/4.0.8) | 4.0.8 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-present, Jon Schlinkert. |
| [minimatch](https://www.npmjs.com/package/minimatch/v/11.0.13) | 11.0.13 | transitive build | installed locally | BlueOak-1.0.0 | LICENSE.md | — |
| [minimist](https://www.npmjs.com/package/minimist/v/1.2.8) | 1.2.8 | transitive build | installed locally | MIT | LICENSE | — |
| [motion](https://www.npmjs.com/package/motion/v/15.0.3) | 15.0.3 | direct runtime | installed locally | MIT | LICENSE.md | Copyright (c) 2024 [Motion](https://motion.dev) B.V. |
| [motion-dom](https://www.npmjs.com/package/motion-dom/v/15.0.3) | 15.0.3 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2024 [Motion](https://motion.dev) B.V. |
| [motion-utils](https://www.npmjs.com/package/motion-utils/v/15.0.0) | 15.0.0 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2024 [Motion](https://motion.dev) B.V. |
| [ms](https://www.npmjs.com/package/ms/v/2.1.3) | 2.1.3 | transitive build | installed locally | MIT | license.md | Copyright (c) 2020 Vercel, Inc. |
| [nanoid](https://www.npmjs.com/package/nanoid/v/3.3.20) | 3.3.20 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright 2017 Andrey Sitnik <andrey@sitnik.ru> |
| [napi-postinstall](https://www.npmjs.com/package/napi-postinstall/v/0.3.8) | 0.3.8 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021-present UnTS |
| [natural-compare](https://www.npmjs.com/package/natural-compare/v/1.4.0) | 1.4.0 | transitive build | installed locally | MIT | — | — |
| [next](https://www.npmjs.com/package/next/v/16.5.1) | 16.5.1 | direct runtime | installed locally | MIT | license.md | Copyright (c) 2025 Vercel, Inc. |
| [node-exports-info](https://www.npmjs.com/package/node-exports-info/v/1.6.2) | 1.6.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Inspect JS |
| [node-releases](https://www.npmjs.com/package/node-releases/v/2.0.69) | 2.0.69 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 Sergey Rubanov (https://github.com/chicoxyzzy) |
| [object-assign](https://www.npmjs.com/package/object-assign/v/4.1.1) | 4.1.1 | transitive build | installed locally | MIT | license | — |
| [object-inspect](https://www.npmjs.com/package/object-inspect/v/1.14.0) | 1.14.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013 James Halliday |
| [object-keys](https://www.npmjs.com/package/object-keys/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2013 Jordan Harband |
| [object.assign](https://www.npmjs.com/package/object.assign/v/4.1.7) | 4.1.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014 Jordan Harband |
| [object.entries](https://www.npmjs.com/package/object.entries/v/1.1.9) | 1.1.9 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [object.fromentries](https://www.npmjs.com/package/object.fromentries/v/2.0.8) | 2.0.8 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2018 Jordan Harband |
| [object.groupby](https://www.npmjs.com/package/object.groupby/v/1.0.3) | 1.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 ECMAScript Shims |
| [object.values](https://www.npmjs.com/package/object.values/v/1.2.1) | 1.2.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [optionator](https://www.npmjs.com/package/optionator/v/0.9.4) | 0.9.4 | transitive build | installed locally | MIT | LICENSE | — |
| [own-keys](https://www.npmjs.com/package/own-keys/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [p-limit](https://www.npmjs.com/package/p-limit/v/3.1.0) | 3.1.0 | transitive build | installed locally | MIT | license | — |
| [p-locate](https://www.npmjs.com/package/p-locate/v/5.0.0) | 5.0.0 | transitive build | installed locally | MIT | license | — |
| [parent-module](https://www.npmjs.com/package/parent-module/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | license | — |
| [path-exists](https://www.npmjs.com/package/path-exists/v/4.0.0) | 4.0.0 | transitive build | installed locally | MIT | license | — |
| [path-key](https://www.npmjs.com/package/path-key/v/3.1.1) | 3.1.1 | transitive build | installed locally | MIT | license | — |
| [path-parse](https://www.npmjs.com/package/path-parse/v/1.0.7) | 1.0.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Javier Blanco |
| [picocolors](https://www.npmjs.com/package/picocolors/v/1.1.1) | 1.1.1 | transitive runtime/optional | installed locally | ISC | LICENSE | Copyright (c) 2021-2024 Oleksii Raspopov, Kostiantyn Denysov, Anton Verinov |
| [picomatch](https://www.npmjs.com/package/picomatch/v/2.3.2) | 2.3.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017-present, Jon Schlinkert. |
| [possible-typed-array-names](https://www.npmjs.com/package/possible-typed-array-names/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [postcss](https://www.npmjs.com/package/postcss/v/8.5.23) | 8.5.23 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright 2013 Andrey Sitnik <andrey@sitnik.es> |
| [prelude-ls](https://www.npmjs.com/package/prelude-ls/v/1.2.1) | 1.2.1 | transitive build | installed locally | MIT | LICENSE | — |
| [prop-types](https://www.npmjs.com/package/prop-types/v/15.8.1) | 15.8.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2013-present, Facebook, Inc. |
| [punycode](https://www.npmjs.com/package/punycode/v/2.3.1) | 2.3.1 | transitive build | installed locally | MIT | LICENSE-MIT.txt | — |
| [queue-microtask](https://www.npmjs.com/package/queue-microtask/v/1.2.3) | 1.2.3 | transitive build | installed locally | MIT | LICENSE | — |
| [react](https://www.npmjs.com/package/react/v/19.3.1) | 19.3.1 | direct runtime | installed locally | MIT | LICENSE | — |
| [react-dom](https://www.npmjs.com/package/react-dom/v/19.3.1) | 19.3.1 | direct runtime | installed locally | MIT | LICENSE | — |
| [react-is](https://www.npmjs.com/package/react-is/v/16.13.1) | 16.13.1 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [react-redux](https://www.npmjs.com/package/react-redux/v/9.3.1) | 9.3.1 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2015-present Dan Abramov |
| [recharts](https://www.npmjs.com/package/recharts/v/3.11.3) | 3.11.3 | direct runtime | installed locally | MIT | LICENSE | Copyright (c) 2015-present recharts |
| [redux](https://www.npmjs.com/package/redux/v/5.0.1) | 5.0.1 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2015-present Dan Abramov |
| [redux-thunk](https://www.npmjs.com/package/redux-thunk/v/3.1.0) | 3.1.0 | transitive runtime/optional | installed locally | MIT | LICENSE.md | Copyright (c) 2015-present Dan Abramov |
| [reflect.getprototypeof](https://www.npmjs.com/package/reflect.getprototypeof/v/1.0.10) | 1.0.10 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2021 ECMAScript Shims |
| [regexp.prototype.flags](https://www.npmjs.com/package/regexp.prototype.flags/v/1.5.4) | 1.5.4 | transitive build | installed locally | MIT | LICENSE | Copyright (C) 2014 Jordan Harband |
| [reselect](https://www.npmjs.com/package/reselect/v/5.2.0) | 5.2.0 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2015-2018 Reselect Contributors |
| [resolve](https://www.npmjs.com/package/resolve/v/2.0.0-next.7) | 2.0.0-next.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2012 James Halliday |
| [resolve-from](https://www.npmjs.com/package/resolve-from/v/4.0.0) | 4.0.0 | transitive build | installed locally | MIT | license | — |
| [resolve-pkg-maps](https://www.npmjs.com/package/resolve-pkg-maps/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | — |
| [reusify](https://www.npmjs.com/package/reusify/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015-2024 Matteo Collina |
| [run-parallel](https://www.npmjs.com/package/run-parallel/v/1.2.0) | 1.2.0 | transitive build | installed locally | MIT | LICENSE | — |
| [safe-array-concat](https://www.npmjs.com/package/safe-array-concat/v/1.1.4) | 1.1.4 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Jordan Harband |
| [safe-push-apply](https://www.npmjs.com/package/safe-push-apply/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [safe-regex-test](https://www.npmjs.com/package/safe-regex-test/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Jordan Harband |
| [scheduler](https://www.npmjs.com/package/scheduler/v/0.28.0) | 0.28.0 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [semver](https://www.npmjs.com/package/semver/v/6.3.2) | 6.3.2 | transitive build | installed locally | ISC | LICENSE | — |
| [set-function-length](https://www.npmjs.com/package/set-function-length/v/1.2.2) | 1.2.2 | transitive build | installed locally | MIT | LICENSE | — |
| [set-function-name](https://www.npmjs.com/package/set-function-name/v/2.0.2) | 2.0.2 | transitive build | installed locally | MIT | LICENSE | — |
| [set-proto](https://www.npmjs.com/package/set-proto/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [sharp](https://www.npmjs.com/package/sharp/v/0.35.6) | 0.35.6 | transitive runtime/optional | installed locally | Apache-2.0 | LICENSE | — |
| [semver](https://www.npmjs.com/package/semver/v/7.8.6) | 7.8.6 | transitive runtime/optional | installed locally | ISC | LICENSE | — |
| [shebang-command](https://www.npmjs.com/package/shebang-command/v/2.0.0) | 2.0.0 | transitive build | installed locally | MIT | license | — |
| [shebang-regex](https://www.npmjs.com/package/shebang-regex/v/3.0.0) | 3.0.0 | transitive build | installed locally | MIT | license | — |
| [side-channel](https://www.npmjs.com/package/side-channel/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [side-channel-list](https://www.npmjs.com/package/side-channel-list/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [side-channel-map](https://www.npmjs.com/package/side-channel-map/v/1.0.1) | 1.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Jordan Harband |
| [side-channel-weakmap](https://www.npmjs.com/package/side-channel-weakmap/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [source-map-js](https://www.npmjs.com/package/source-map-js/v/1.3.0) | 1.3.0 | transitive runtime/optional | installed locally | BSD-3-Clause | LICENSE | Copyright (c) 2009-2011, Mozilla Foundation and contributors |
| [stable-hash](https://www.npmjs.com/package/stable-hash/v/0.0.5) | 0.0.5 | transitive build | installed locally | MIT | — | — |
| [stop-iteration-iterator](https://www.npmjs.com/package/stop-iteration-iterator/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Jordan Harband |
| [string.prototype.includes](https://www.npmjs.com/package/string.prototype.includes/v/2.0.1) | 2.0.1 | transitive build | installed locally | MIT | LICENSE | — |
| [string.prototype.matchall](https://www.npmjs.com/package/string.prototype.matchall/v/4.1.0) | 4.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [string.prototype.repeat](https://www.npmjs.com/package/string.prototype.repeat/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE-MIT.txt | — |
| [string.prototype.trim](https://www.npmjs.com/package/string.prototype.trim/v/1.2.11) | 1.2.11 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [string.prototype.trimend](https://www.npmjs.com/package/string.prototype.trimend/v/1.0.10) | 1.0.10 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 Khaled Al-Ansari |
| [string.prototype.trimstart](https://www.npmjs.com/package/string.prototype.trimstart/v/1.0.8) | 1.0.8 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017 Khaled Al-Ansari |
| [strip-bom](https://www.npmjs.com/package/strip-bom/v/3.0.0) | 3.0.0 | transitive build | installed locally | MIT | license | — |
| [strip-json-comments](https://www.npmjs.com/package/strip-json-comments/v/3.1.1) | 3.1.1 | transitive build | installed locally | MIT | license | — |
| [styled-jsx](https://www.npmjs.com/package/styled-jsx/v/5.1.6) | 5.1.6 | transitive runtime/optional | installed locally | MIT | license.md | Copyright (c) 2016-present Vercel, Inc. |
| [supports-color](https://www.npmjs.com/package/supports-color/v/7.2.0) | 7.2.0 | transitive build | installed locally | MIT | license | — |
| [supports-preserve-symlinks-flag](https://www.npmjs.com/package/supports-preserve-symlinks-flag/v/1.0.0) | 1.0.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2022 Inspect JS |
| [tailwindcss](https://www.npmjs.com/package/tailwindcss/v/4.3.3) | 4.3.3 | direct build | installed locally | MIT | LICENSE | — |
| [tapable](https://www.npmjs.com/package/tapable/v/2.3.6) | 2.3.6 | transitive build | installed locally | MIT | LICENSE | — |
| [tiny-invariant](https://www.npmjs.com/package/tiny-invariant/v/1.3.3) | 1.3.3 | transitive runtime/optional | installed locally | MIT | LICENSE | Copyright (c) 2019 Alexander Reardon |
| [tinyglobby](https://www.npmjs.com/package/tinyglobby/v/0.2.17) | 0.2.17 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2024 Madeline Gurriarán |
| [fdir](https://www.npmjs.com/package/fdir/v/6.5.0) | 6.5.0 | transitive build | installed locally | MIT | LICENSE | Copyright 2023 Abdullah Atta |
| [picomatch](https://www.npmjs.com/package/picomatch/v/4.0.7) | 4.0.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2017-present, Jon Schlinkert. |
| [to-regex-range](https://www.npmjs.com/package/to-regex-range/v/5.0.1) | 5.0.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015-present, Jon Schlinkert. |
| [ts-api-utils](https://www.npmjs.com/package/ts-api-utils/v/2.5.0) | 2.5.0 | transitive build | installed locally | MIT | LICENSE.md | — |
| [tsconfig-paths](https://www.npmjs.com/package/tsconfig-paths/v/3.15.0) | 3.15.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2016 Jonas Kello |
| [json5](https://www.npmjs.com/package/json5/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE.md | Copyright (c) 2012-2018 Aseem Kishore, and [others]. |
| [tslib](https://www.npmjs.com/package/tslib/v/2.9.1) | 2.9.1 | transitive runtime/optional | lock only | 0BSD | — | — |
| [type-check](https://www.npmjs.com/package/type-check/v/0.4.0) | 0.4.0 | transitive build | installed locally | MIT | LICENSE | — |
| [typed-array-buffer](https://www.npmjs.com/package/typed-array-buffer/v/1.0.3) | 1.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2023 Jordan Harband |
| [typed-array-byte-length](https://www.npmjs.com/package/typed-array-byte-length/v/1.0.3) | 1.0.3 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Inspect JS |
| [typed-array-byte-offset](https://www.npmjs.com/package/typed-array-byte-offset/v/1.0.5) | 1.0.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Inspect JS |
| [typed-array-length](https://www.npmjs.com/package/typed-array-length/v/1.0.8) | 1.0.8 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 Inspect JS |
| [typescript](https://www.npmjs.com/package/typescript/v/6.0.3) | 6.0.3 | transitive build | installed locally | Apache-2.0 | LICENSE.txt | — |
| [typescript-eslint](https://www.npmjs.com/package/typescript-eslint/v/8.76.0) | 8.76.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 typescript-eslint and other contributors |
| [unbox-primitive](https://www.npmjs.com/package/unbox-primitive/v/1.1.0) | 1.1.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [unrs-resolver](https://www.npmjs.com/package/unrs-resolver/v/1.13.0) | 1.13.0 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2025-present UnRS & Contributors; Copyright (c) 2024 VoidZero Inc. & Contributors |
| [update-browserslist-db](https://www.npmjs.com/package/update-browserslist-db/v/1.4.0) | 1.4.0 | transitive build | installed locally | MIT | LICENSE | Copyright 2022 Andrey Sitnik <andrey@sitnik.es> and other contributors |
| [uri-js](https://www.npmjs.com/package/uri-js/v/4.4.1) | 4.4.1 | transitive build | installed locally | BSD-2-Clause | LICENSE | Copyright 2011 Gary Court. All rights reserved. |
| [use-sync-external-store](https://www.npmjs.com/package/use-sync-external-store/v/1.7.0) | 1.7.0 | transitive runtime/optional | installed locally | MIT | LICENSE | — |
| [victory-vendor](https://www.npmjs.com/package/victory-vendor/v/38.2.0) | 38.2.0 | transitive runtime/optional | installed locally | MIT AND ISC AND BSD-3-Clause | LICENSE.txt | Copyright (c) 2015-2026 Nearform.; Copyright (c) 2016-2020 Alexey Svetliakov <https://github.com/asvetliakov>, |
| [which](https://www.npmjs.com/package/which/v/2.0.2) | 2.0.2 | transitive build | installed locally | ISC | LICENSE | — |
| [which-boxed-primitive](https://www.npmjs.com/package/which-boxed-primitive/v/1.1.1) | 1.1.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Jordan Harband |
| [which-builtin-type](https://www.npmjs.com/package/which-builtin-type/v/1.2.1) | 1.2.1 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2020 ECMAScript Shims |
| [which-collection](https://www.npmjs.com/package/which-collection/v/1.0.2) | 1.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2019 Inspect JS |
| [which-typed-array](https://www.npmjs.com/package/which-typed-array/v/1.1.24) | 1.1.24 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2015 Jordan Harband |
| [word-wrap](https://www.npmjs.com/package/word-wrap/v/1.2.5) | 1.2.5 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2014-2016, Jon Schlinkert |
| [yallist](https://www.npmjs.com/package/yallist/v/3.1.1) | 3.1.1 | transitive build | installed locally | ISC | LICENSE | — |
| [yocto-queue](https://www.npmjs.com/package/yocto-queue/v/0.1.0) | 0.1.0 | transitive build | installed locally | MIT | license | — |
| [zod](https://www.npmjs.com/package/zod/v/4.6.7) | 4.6.7 | transitive build | installed locally | MIT | LICENSE | Copyright (c) 2025 Colin McDonnell |
| [zod-validation-error](https://www.npmjs.com/package/zod-validation-error/v/4.0.2) | 4.0.2 | transitive build | installed locally | MIT | LICENSE | Copyright 2022 Causaly, Inc <front-end@causaly.com> |

# ZoneSwitch V2 Stable Studionet evidence

Chain ID `61999` · [V2 contract](https://explorer-studio.genlayer.com/address/0x4d7911dFCf9C3a7b9Eb231C11D7a45Ef775E702F) · [Raw evidence](EVIDENCE_V2.json)

## Finalized release plans

| Plan | Candidate | Result | DNS verdicts (Google / Cloudflare) | HTTPS observation | Active route | Revision |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | www.ietf.org | SWITCHED | AUTHENTICATED / AUTHENTICATED | MATCH | www.ietf.org | 1 |
| 2 | www.cloudflare.com | BLOCKED | AUTHENTICATED / AUTHENTICATED | MISMATCH | www.ietf.org | 1 |
| 3 | dnssec-failed.org | BLOCKED | SERVFAIL / SERVFAIL | DNS_BLOCKED | www.ietf.org | 1 |
| 4 | www.cloudflare.com | SWITCHED | AUTHENTICATED / AUTHENTICATED | MATCH | www.cloudflare.com | 2 |
| 5 | www.ietf.org | CANCELLED | — / — | — | www.cloudflare.com | 2 |

The raw evidence records the maintainer and resolver addresses, marker paths, expected and observed digests, and final state. The funded observer is a distinct wallet from the maintainer. The two successful switches advanced the revision. Each blocked or cancelled plan preserved it.

## Transaction receipts

| Scenario | Transaction | Finality | Execution | Consensus |
| --- | --- | --- | --- | --- |
| Deploy V2 directory | [`0xbd1779cc2a…0d4dc4`](https://explorer-studio.genlayer.com/tx/0xbd1779cc2a2e6e5630b2b9a81831764b344945333877e8dcc858f636300d4dc4) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Stage first release | [`0x6be361030e…00d802`](https://explorer-studio.genlayer.com/tx/0x6be361030e1c0a4a4d70df77c4e4b31ed42150736402b112018dbc0c8100d802) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Activate first release | [`0x475750d145…a740b3`](https://explorer-studio.genlayer.com/tx/0x475750d1459b51e7c842b393854290f9239d48ecbb52b933fbc8267240a740b3) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Stage wrong digest | [`0xe10129c197…50b74f`](https://explorer-studio.genlayer.com/tx/0xe10129c197fdfc485b1ed2b87db2b01d739564b2c459be7143a690fe3750b74f) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Block on digest mismatch | [`0xcfa71eb327…998687`](https://explorer-studio.genlayer.com/tx/0xcfa71eb327d58ecedfa628585368402ebae7d5612b962b3939bf46e0dc998687) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Stage DNSSEC failure | [`0xfc2074ab71…f405ba`](https://explorer-studio.genlayer.com/tx/0xfc2074ab711af9e3d79f478f962b45c741fd2a778bb67796ed550ce5cef405ba) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Block on DNS | [`0x4a652adf74…363d11`](https://explorer-studio.genlayer.com/tx/0x4a652adf741971f4fda5868baf7117f2d85a9608a6a80051df8685d71f363d11) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Stage corrected digest | [`0x4259ecca70…dc6bdc`](https://explorer-studio.genlayer.com/tx/0x4259ecca705c5803965498491478096b9691e72033705a3fdae792ffa0dc6bdc) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Activate corrected release | [`0xef9100b582…23d743`](https://explorer-studio.genlayer.com/tx/0xef9100b582ba92f79f9c42c964928e17177b00330f89cf34ec8af5a9c823d743) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Stage a plan for cancellation | [`0xf79aeaa031…e44c58`](https://explorer-studio.genlayer.com/tx/0xf79aeaa03125cb564b1acb607e42c327a4903cc1ac06027ae2fcd07ebde44c58) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Reject cancellation by observer | [`0x4aede05a39…9ecf60`](https://explorer-studio.genlayer.com/tx/0x4aede05a397a45695c16a82ba83f1359036c6f7250367181f5357e06cf9ecf60) | FINALIZED | ERROR | MAJORITY_AGREE |
| Maintainer cancels plan | [`0x4f78e364b8…fc367e`](https://explorer-studio.genlayer.com/tx/0x4f78e364b8f5914c29a73c79df4652976d3225d59edad5cd5de42a59dbfc367e) | FINALIZED | SUCCESS | MAJORITY_AGREE |
| Reject verification of closed plan | [`0x2fcdebcc6f…561dfc`](https://explorer-studio.genlayer.com/tx/0x2fcdebcc6f36c9ecbe8bafd69dcc286a654349c84d31e00adba35e2ff2561dfc) | FINALIZED | ERROR | MAJORITY_AGREE |
| Reject stale revision | [`0xb3b1a962d6…3a7695`](https://explorer-studio.genlayer.com/tx/0xb3b1a962d6e4717ea7af8cec7412576c3f41a6759788eef0d315b6fd333a7695) | FINALIZED | ERROR | MAJORITY_AGREE |

## Reproduce the read-only checks

Source SHA-256: `2222acd7ac813ae1587902adb3430a4d479fa49e68f038729e0b9cfc8ee0393f`.

Run `npm run verify:v2` to compare the deployed contract bytes, confirm the lint record, independently retrieve the finalized receipts and equivalence outputs, and read the finalized route and history. The previous deployment and its evidence remain available in [V1 evidence](EVIDENCE.md).

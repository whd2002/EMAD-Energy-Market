# Baseline literature and code search

This document identifies the five baseline publications and explains which DOI and repository-search evidence supports each source attribution.

Search performed during repository preparation on 2026-12-13 (user-local date). Sources: the supplied manuscript's references [13], [45]-[48], Crossref DOI metadata, and GitHub repository search.

## Verified bibliographic matches

| Baseline | Manuscript reference | Independently matched DOI | Publication metadata |
|---|---|---|---|
| ODB | [45] | https://doi.org/10.1109/EEM.2019.8916532 | Dreher, Liebehentze, Wickert, Schuett; EEM 2019 |
| OA | [13] | https://doi.org/10.1016/j.apenergy.2023.120689 | Bevin K.C., Ashu Verma; Applied Energy 334, 120689, 2023 |
| DPN | [46] | https://doi.org/10.1109/TSG.2020.2997956 | Amrit Paudel, L. P. M. I. Sampath, Jiawei Yang, Hoay Beng Gooi; IEEE TSG, 2020 |
| DA | [47] | https://doi.org/10.1016/j.apenergy.2024.124543 | Jisu Sim, Deok-Joo Lee, Kiho Yoon; Applied Energy 377, 124543, 2025 |
| ADMM | [48] | https://doi.org/10.1016/j.apenergy.2026.128852 | Robert Steven, Oleksiy V. Klymenko, Michael Short; Applied Energy 427, 128852, January 2027 |

DOI metadata verifies bibliographic identity. It does not mean publisher full texts or supplemental implementation details were retrieved and validated. Local baseline implementations are based primarily on the descriptions in the supplied manuscript, with independent algorithm reconstruction where necessary.

## Code search strategy and outcomes

Initial exact-title repository searches returned no repositories for OA and DA; some requests were rate limited. A second authenticated search used broader terms for every baseline:

| Method | Query | Outcome |
|---|---|---|
| ODB | `"limit order book" "energy"` | One unrelated energy market-microstructure repository; no verified original implementation |
| OA | `"automated market maker" "energy"` | Three conceptually related repositories; none verified as the cited paper's author code |
| DPN | `"Paudel" "energy trading"` | No matching repository returned |
| DA | `"double auction" "heterogeneous"` | Four mostly financial-market repositories; no verified original implementation |
| ADMM | `"ADMM" "unbalanced"` | One unrelated optimal-transport repository; no verified original implementation |

The OA-related candidates included [INTELLIGENT-UoC/ammba_uoc](https://github.com/INTELLIGENT-UoC/ammba_uoc), [MJZ-31/EnergyAMM](https://github.com/MJZ-31/EnergyAMM), and [OmkarPatolee/Blockchain-and-Crypto-Peer-and-Peer-Trading](https://github.com/OmkarPatolee/Blockchain-and-Crypto-Peer-and-Peer-Trading). These are discovery leads only; their existence does not establish a relationship to K.C. and Verma's paper. No source code from them was copied.

These searches are scoped evidence, not proof that official code does not exist. Repository search does not index all supplementary archives or private author repositories. An equation-complete reproduction of DA and three-phase ADMM remains dependent on the original methods and data.

## Evidence files

`research/baseline-search.json` preserves the initial title searches and any rate-limit failures. `research/github-search.json` preserves the broader queries and returned candidates. DOI metadata files preserve the verified title/author/publication identities; the DPN metadata is included in the initial search record.

## Source-use policy

No baseline is labeled official or author-provided. No license is invented for third-party code. When verified author implementations become available, preserve their license and commit reference, document how inputs and outputs are adapted, and update `IMPLEMENTATION_STATUS.md` before comparing results as reproductions.

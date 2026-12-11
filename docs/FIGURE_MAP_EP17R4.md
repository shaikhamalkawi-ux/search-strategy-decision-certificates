# Figure-to-claim and evidence map — R32 / editorial EP17R4

**Scope:** This is the current figure crosswalk for the 20-page journal manuscript *Minimax regret certificates for systematic review search revisions under incomplete screening*. It replaces the **figure-specific** EP7 crosswalk for EP17R4 only. Mathematical science R32, frozen numerical results, 48 bibliography entries and the twelve-page Supplement are unchanged. The five figure PDFs and their generator are in the author-controlled editable LaTeX package; this public Markdown document does **not** distribute that private package or third-party records.

| Figure (manuscript page) | Manuscript links | Data / mathematical anchors | Public computational evidence and limits |
|---|---|---|---|
| **1. Decision architecture** (p. 6, `fig:architecture`) | Methods 3.2–3.3; Practical 5.1 | Propositions 1–2; Eqs. (2)–(5), (9). Online safeguarded decision **versus** offline realized-label multicover. | [Portfolio](../reproduction/portfolio_full/README.md), [conformance](../reproduction/conformance/README.md). Conceptual figure, not an empirical effect. |
| **2. Total adjudication workload** (p. 12, `fig:cost`) | Results 4.2; **Table 3** | Development n=78 and SYNERGY+ n=45 portfolio cases; common incumbent and added judgments; separate baseline, Greedy, two target policies, development-only hindsight. | [Portfolio source replay](../reproduction/portfolio_full/README.md), [verified run](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47684911526). Added/total savings have different denominators; scales differ between panels. |
| **3A. Review heterogeneity** (p. 12, `fig:review`) | Results 4.2; Supplement **Table S4** | Fifteen SYNERGY+ reviews; Greedy minus Target-winner across three caps; thirteen wins, one tie **Wijnen=0**, one loss **Brons=-1**. | [Cost/dependence source replay](../reproduction/cost_dependence/README.md), [verified run](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47682273737). Not 15 statistically independent screening experiments. |
| **3B. CLEF dependence** (same figure) | Results 4.4; Supplement **Table S14** | All 28 topics: added 5,454→2,625; largest 24-topic component 5,445→2,613; other four 9→12 (adverse). | [CLEF source replay](../reproduction/clef/README.md), [verified run](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47661300122). Component removal is exploratory and is not an independent cohort. |
| **4. Half-addition endpoint** (p. 14, `fig:half`) | Results 4.5; **Table 6**, Supplement Tables S2–S3 | Development n=55 and external n=29 nontrivial cases; independent adaptive replay at τ=0,1,3,5; τ positions use **numeric**, not ordinal, horizontal spacing. | [Portfolio replay](../reproduction/portfolio_full/README.md). An offline witness is not a prospective policy; connecting lines are visual guides, not a continuous fitted model. |
| **5. Count/category/known-identity protection** (p. 16, `fig:categories`) | Results 4.7; **Table 7**, Supplement **Table S6** | Panel A fixed retrospective PV example: matched 418→234, included 11→14, physiology 1→0. Panel B partitions strict-count C gains *hierarchically*: (i) any category loss, (ii) among CA no-category-loss gains, known incumbent-positive ID loss, (iii) among CA gains, known positive IDs retained. | [Boolean source replay](../reproduction/boolean/README.md), [verified run](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47680793158). Aggregate cells are derived from Table 7 and Table S6, **not** observations from a new experiment. |

## Exact Figure 5 partition and limitations

For the four archive/revision groups, the three mutually exclusive display segments (category loss / **CA** with known-identity loss / **CA** with known identities retained) are:

- PV source-term comparisons: **477 / 19 / 2 = 498** C gains (5,900 total pairs).
- PV matched expansion: **839 / 203 / 817 = 1,859** C gains (5,900 total pairs).
- BDD source-term comparisons: **0 / 0 / 0 = 0** C gains (675 total pairs).
- BDD matched expansion: **2 / 0 / 11 = 13** C gains (675 total pairs).

The category-loss segment **may also lose study identities**; its identities are not further partitioned. CA protects *coded category counts*, not all known included incumbent identities. Preserved identities in this conditional chart do not establish complete search recall, quality, or prospective preservation of all evidence. The PV/BDD rows are repeated goal–fold–budget cases rather than independent reviews.

## Asset and provenance boundaries

The EP17R4 vector-PDF SHA-256 values are: Figure 1 `11f1484e35074ca8d333aa647731bde9862af7dd18a82d0bcb8d7700f562044d`; Figure 2 `645de0de01de656d93059b4f0d439f74ad2acbf5f219b463ca54c04864cdb394`; Figure 3 `06dac781e5fdfceeb414516e154c4d7a03657b96120b89178df1bf575a592540`; Figure 4 `278e156fd680f415f97cfc9db099bbe38795ce58f9fbf35b837c54f4a22887cf`; Figure 5 `2e2f183c63efca86df8189fe470a61bcd2a7e1c8c38aba60b3fd6f37816559cb`. The EP17R4 editorial figure-input JSON SHA-256 is `1fb3ff20c671a6502e394c90ab9fa834afea8e6426788df6ef0a3b57b70e99c7`.

These SHA values identify the **editorial drawing files in the private submission package**, not public GitHub assets. Public CI checks reconstruct the **mapped scientific numerical results** from source locators with controlled versioning; separate private QA regenerates the vector drawings and checks the manuscript PDFs. The repository does not provide a public full source-to-typeset-PDF release. A byte-identical redraw checks provenance and production consistency, not label validity or external validation.

The [historical EP7 figure map](FIGURE_MAP_EP7.md) and the [historical EP4 table/figure inventory](MANUSCRIPT_COVERAGE.md) remain preserved for their original editions. In those files, numbered table citations predate the insertion of EP17R4 **Table 1 (prior-work positioning)**. The present main manuscript has **seven numbered tables (Tables 1–7)** and the Supplement has **Tables S1–S15**. No earlier figure/table files were deleted.

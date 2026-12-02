# Guided partitioning for metabarcoding

*An ensemble of region-specific Naive Bayes classifiers for combining V1–V2 and V3–V4*  
Course project · Microbial Omics · 5 min

## Slide 1 — Problem

### Metabarcoding, and why one profile is not enough

**Metabarcoding** sequences a marker gene (16S rRNA) to profile a whole microbial
community. Modern studies routinely sequence **several hypervariable regions in
parallel** — e.g. V1–V2 (27F/338R) and V3–V4 (341F/806R) — for better coverage.

**The standard practice is to annotate each region separately.** That leaves two
community profiles that often disagree, with no principled way to reconcile them:

```mermaid
flowchart LR
    S(["Sample"]) --> V1["V1–V2 reads"]
    S --> V3["V3–V4 reads"]
    V1 --> C1["Classifier A"]
    V3 --> C2["Classifier B"]
    C1 --> P1["Profile A"]
    C2 --> P2["Profile B"]
    P1 -->|conflict| Q{{"Which profile<br/>to trust?"}}
    P2 -->|conflict| Q
```

### Why the regions disagree

Different regions have **different taxonomic resolution**. A pair of species can be
*identical* in one region but perfectly separable in the other:

| species pair | V1–V2 | V3–V4 |
|---|---|---|
| *Listeria innocua* / *L. monocytogenes* | distinct (98.6 %) | **identical** |
| *Vibrio parahaemolyticus* / *V. antiquarius* | **identical** | distinct (77.1 %) |

Neither region alone can resolve **both** pairs — the information is *complementary*.

### General idea to solve it

1. Train **one classifier per region**, and keep the full **posterior distribution**
   over taxa (the *predicted profile distribution*), not just the argmax.
2. **Combine** the two distributions into a single community profile.
3. **Guide** each region with the combined profile, so a region that cannot separate
   a pair inherits the other region's split.

This is the same spirit as **SMURF** and **q2-sidle** (joint reconstruction from
multiple regions), implemented here as a lightweight ensemble of Naive Bayes models.

---

## Slide 2 — Methods

### Pipeline

```mermaid
flowchart TD
    A(["SILVA 138 NR99<br/>full-length 16S"]) --> B["Curated reference<br/>38 species × 2 regions"]
    B --> C["In silico communities<br/>10 × 3 depths × 10 seeds<br/>0.5 % error"]
    C --> D["Naive Bayes per region<br/>8-mers · Laplace α = 1"]
    D --> E["Soft posteriors<br/>θ_A and θ_B"]
    E --> F["Average / ensemble /<br/>guided refinement"]
    F --> G["Score vs known truth<br/>Bray–Curtis · precision/recall"]
```

### Guided refinement (the proposed method)

```mermaid
flowchart TD
    R1["V1–V2 reads"] --> NB1["NB model A"]
    R2["V3–V4 reads"] --> NB2["NB model B"]
    NB1 --> P1["posterior θ_A"]
    NB2 --> P2["posterior θ_B"]
    P1 --> CMB["combine<br/>θ = (θ_A + θ_B) / 2"]
    P2 --> CMB
    CMB --> RE["re-score every read<br/>with prior log θ"]
    RE --> UP["updated θ_A, θ_B"]
    UP -->|repeat 3×| CMB
    RE --> FIN["final profile"]
```

**Intuition.** For a pair that is identical in one region, that region's likelihood is
flat, so the **prior dominates** and it inherits the other region's confident split.
For informative pairs, the likelihood dominates and the region keeps its own call.

### Setup at a glance

- **Reference:** 38 species from SILVA 138 NR99, V1–V2 + V3–V4 extracted by primer matching.
- **Classifier:** multinomial Naive Bayes on 8-mers, Laplace smoothing α = 1.
- **Benchmark:** 10 communities × 3 depths × 10 seeds × 2 regions = **1.24 M reads**, 0.5 % substitution error.
- **Fair budget:** single-region methods use N reads; combined methods use N/2 + N/2.
- **Baselines:** V1–V2, V3–V4 (soft and hard), naive `average`, early-fusion `ensemble`.

**Code & data:** <https://github.com/danila-zol/itmo-microbial-omics-course-metagenetics-part3>

---

## Slide 3 — Results

### The guided ensemble is the most accurate method at every depth

Median species-level **Bray–Curtis distance to truth** (lower is better):

| depth | V1–V2 | V3–V4 | naive average | **guided** |
|---:|---:|---:|---:|---:|
| 200 | 0.0659 | 0.0679 | 0.0659 | **0.0657** |
| 1 000 | 0.0300 | 0.0337 | 0.0321 | **0.0299** |
| 5 000 | 0.0133 | 0.0134 | 0.0134 | **0.0133** |

At depth 1 000 that is **−11 % vs V3–V4** and **−7 % vs naive averaging**. Averaging
the two separate annotations is *worse* than the stronger region alone, because it
propagates the weaker region's false positives — the guided step removes them.

### Complementary resolution: the mechanism, on real data

![Complementary-pair resolution](results/benchmark/complementary.png)

**Figure 1.** Relative abundance of the two ambiguous pairs in the `complementary`
community (depth 1 000, seed 0). *Left:* the *Vibrio* pair is identical in V1–V2, so
**V1–V2 reports a flat 50/50 split (0.125/0.125)** while the truth is 0.150/0.100;
V3–V4 and the guided ensemble recover the correct 60/40 split. *Right:* the mirror
case — the *Listeria* pair is identical in V3–V4, so **V3–V4 reports 0.098/0.098**
against a truth of 0.120/0.080, while V1–V2 and the guided ensemble recover it.
No single region gets both pairs right; the guided ensemble does.

### Guided vs baselines, paired over all communities

![Paired differences](results/benchmark/paired.png)

**Figure 2.** Paired difference `guided − baseline` in species-level Bray–Curtis,
one point per community × depth × seed (negative = guided is closer to the truth).
The box is the interquartile range, the line the median. The guided ensemble is never
systematically worse than any baseline and is dramatically better than hard
single-region assignment (`V3-V4_hard`, mean −0.039), i.e. it fixes the case where
an argmax classifier dumps all reads of an indistinguishable pair into one species.

### Soft posteriors matter

On the `complementary` community (depth 1 000), hard (argmax) assignment is far worse
than the soft posterior it throws away:

| region | soft (posterior) | hard (argmax) |
|---|---:|---:|
| V1–V2 | **0.045** | 0.170 |
| V3–V4 | **0.045** | 0.104 |

Using the predicted *profile distribution* — not just the top label — is what makes
both the combination and the guided refinement work.

### Takeaways

- The guided ensemble is **best at every depth** and is at least as good as the
  best single-region / naive-average profile in **64 %** of individual benchmarks
  (strictly better in 31 %).
- It **beats naive combination** of the two annotations (the obvious baseline).
- It **resolves taxa that neither region can resolve alone**, thanks to complementary
  resolution — demonstrated on two real SILVA pairs.
- **Limitation:** one reference sequence per species, a simple substitution-only error
  model, and a closed reference containing every simulated taxon. Conclusions are
  scoped to these regions and this simulation.

**Repository:** <https://github.com/danila-zol/itmo-microbial-omics-course-metagenetics-part3>

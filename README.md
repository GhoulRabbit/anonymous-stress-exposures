# Linking Anonymous Exposures in Cross-Market Stress Tests

Zirun Nie · Qiuzhen College, Tsinghua University · 13 December 2026 · Version 1.0

[Paper (PDF)](paper.pdf) · [Paper page](https://ghoulrabbit.github.io/anonymous-stress-exposures/) · [TeX source](paper.tex)

## Which markets should be linked in a common-service stress test?

In a two-service stress with unknown relative signs, a tree on the largest squared exposures is simultaneously optimal for three reporting decisions. One additional comparison buys protection against one known missing answer when a cycle is feasible.

For a uniform quadratic variance forecast, let W sum the largest eigenvalues of the known covariance blocks and M be the largest of those weights. The worst absolute error is W/2 up to M = W/2 and √(M(W−M)) thereafter. We derive the full asymmetric error test under local reporting restrictions and distinguish a fitted covariance matrix from a conservative schedule.

On 574 weeks of public US futures reports, the main conditional stress design needs a median of two comparisons for the first improvement and thirteen for a halving. Service assignments are hypothetical. The CFTC does not report them.

## 跨市场压力测试应该优先核对哪些市场的共同服务商？

在两家服务商的压力情景下，把平方敞口最大的市场连成一棵树，能同时优化三种报告标准。对一张供所有组合共用、允许调整局部方差的矩阵，只有最大连通组的权重超过一半，最坏误差才开始下降。文中区分了逐组合回答、严格复现已知方差和保守覆盖，并用美国 22 个期货市场的 574 期周报比较方案。持仓集中度来自公开数据，服务商分配属于情景假设。

## Relation to earlier work

Johnston, Li and Plosker obtained the same scalar curve under a different trace-distance objective. We relate the two formulas explicitly. The matrix reduction connects arbitrary block ranks to a signed conditional stress, then derives information designs for several reporting rules.

[Modified trace distance, Theorem 2](https://arxiv.org/abs/1708.06967) · [Correlation matrices, Theorem 3.4](https://arxiv.org/abs/1204.1220) · [Financial Stability Board](https://www.fsb.org/2025/10/monitoring-adoption-of-artificial-intelligence-and-related-vulnerabilities-in-the-financial-sector/) · [CFTC annual data](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm) · [Definitions](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ExplanatoryNotes/index.htm) · [Public reporting endpoint](https://publicreporting.cftc.gov/Commitments-of-Traders/Legacy-Futures-Only/6dca-aqww) · [CFTC public-domain terms](https://www.cftc.gov/WebPolicy/index.htm)

## Verification and scope

Data courtesy of the US Commodity Futures Trading Commission, Legacy Futures Only, 2015–2025. The 24,682 market-weeks in weekly.csv were checked against a second CFTC channel on all eleven numeric fields. sources.json records source files, receipts and sample selection. The optional commands python extract.py --retrieve and python crosscheck.py require network access. The local replication regenerates the weekly results, policy comparisons, tables and figure coordinates. Use python verify.py --export rebuilt to write a fresh copy. Tested in a clean Python 3.12 environment with no site packages. The finite tests cover 1,276 signed matrices and 59,764 graphs. No trader or provider identities are inferred.

Run `python verify.py` with Python 3.10 or later with its standard library. [Verification code](verify.py) · [Recorded output](verification.txt). To build the paper, run XeLaTeX twice on `paper.tex` with Times New Roman and TeX Gyre Termes Math installed.

Astra, the OpenAI Codex assistant, proposed the question, developed the proofs and scenarios, retrieved and checked the data, wrote the paper and replication software and ran the checks. The author set the research and replication objectives. This is a research preprint without peer review or Lean verification.

PDF SHA-256 `5d9e21b5e224fcc9cfa6de5195c55da8ee9ce3d2956dbfc519b2f9f4adada779`.

## Citation

Zirun Nie. Linking Anonymous Exposures in Cross-Market Stress Tests. Preprint, version 1.0, 13 December 2026. https://ghoulrabbit.github.io/anonymous-stress-exposures/

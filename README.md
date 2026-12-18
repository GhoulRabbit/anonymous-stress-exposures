# Linking Anonymous Exposures in Cross-Market Stress Tests

Zirun Nie · Qiuzhen College, Tsinghua University · 13 December 2026 · Version 2.0

[Paper (PDF)](paper.pdf) · [Paper page](https://ghoulrabbit.github.io/anonymous-stress-exposures/) · [TeX source](paper.tex)

[First version](https://github.com/GhoulRabbit/anonymous-stress-exposures/blob/e3988d07002549caf4cf74ac15781bc7abff2838/paper.pdf) · [Original code and date](https://github.com/GhoulRabbit/anonymous-stress-exposures/tree/e3988d07002549caf4cf74ac15781bc7abff2838)

## Measure a local exposure or establish a common service?

In a common-service stress, a supervisor can ask for a directional exposure in one market or compare the service labels of two markets. How should it divide a limited information budget? The loss is the largest absolute variance error of a single positive semidefinite report over unit portfolios and feasible exposures.

For an orientation group with nonnegative lower and upper endpoints, take the inner product of these vectors. An improvement over half the total upper weight is possible exactly when one group’s inner product exceeds the total squared upper exposure outside it. The two endpoints determine the exact error even when the admissible set omits intermediate values. Committing to a matrix instead of answering separately for each portfolio costs at most a factor 13/12, sharply.

Measure the largest exposures and connect a possibly longer prefix by a tree. If funding can end after any question, optimal plans at successive budgets can be incompatible. We solve for the best sequence by dynamic programming. Among rules scoring each action by market size, the sharp factor on residual error is about 1.11987. Give a link to the largest market about 2.18953 times the score of a measurement at the same market.

The conditional exercise uses 574 CFTC reports, 2015–2025. On a 22-market panel, halving the initial error costs a median of 13 comparisons with magnitudes given and 26 equal-cost inquiries with only their upper bounds. In 87 weeks no one order attains every budget optimum. The stress assignments are hypothetical. No actual service identifiers are observed.

## 跨市场压力测试中，应该先查敞口大小，还是核对共同服务商？

两个市场依赖同一家服务商，出事时也可能一买一卖，彼此抵消。文章计算匿名条件下，一张协方差表面对所有投资组合的最坏方差误差。只知道敞口上界时，先查上界最大的若干市场的金额，再在相同或更长的名单内连成一棵树，就能达到固定预算下的最优值。随时可能停止时，最优次序有时需要折中。美国商品期货交易委员会的 574 周公开持仓数据提供了压力情景的上界。服务商分配是假设，计算结果衡量该情景下的信息价值。

## Relation to earlier work

Johnston, Li and Plosker obtained the same scalar curve under a different trace-distance objective. We relate the two formulas explicitly. The matrix reduction connects arbitrary block ranks to a signed conditional stress, then derives information designs for several reporting rules.

[Modified trace distance, Theorem 2](https://arxiv.org/abs/1708.06967) · [Correlation matrices, Theorem 3.4](https://arxiv.org/abs/1204.1220) · [Financial Stability Board](https://www.fsb.org/2025/10/monitoring-adoption-of-artificial-intelligence-and-related-vulnerabilities-in-the-financial-sector/) · [CFTC annual data](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm) · [Definitions](https://www.cftc.gov/MarketReports/CommitmentsofTraders/ExplanatoryNotes/index.htm) · [Public reporting endpoint](https://publicreporting.cftc.gov/Commitments-of-Traders/Legacy-Futures-Only/6dca-aqww) · [CFTC public-domain terms](https://www.cftc.gov/WebPolicy/index.htm)

## Verification and scope

A clean Python 3.12 run used the standard library only. The seven generated files matched byte for byte. Compiling the manuscript twice on regenerated inputs reproduced the layout text of all 31 pages of the original v2.0 PDF. Independent checks covered 6,888 cost decisions, 574 sequences, 68,860 dated error values and 3,882 exact matrix inequalities.

Run from this directory with Python 3.10 or newer, with assertions enabled.

~~~sh
python verify.py
python collection.py
python collection_audit.py
~~~

To regenerate the files, run both generators with **--export rebuilt**. To rebuild the PDF, run XeLaTeX twice on paper.tex with both generated TeX files present and Times New Roman and TeX Gyre Termes Math installed.

- [Weekly positions and concentrations](weekly.csv) and [archive metadata](sources.json). Data courtesy of the US Commodity Futures Trading Commission. Source definitions and reuse terms are linked above. The original extract was checked against a second delivery channel of the same agency. The optional **python extract.py --retrieve** and **python crosscheck.py** use the network. Run them in a scratch directory.
- [Known magnitudes](verify.py), [estimates](results.csv), [policies](policies.csv) and [tables](tables.tex).
- [Joint collection](collection.py), [optimal costs](collection.csv), [sequences](sequences.csv), [dated comparisons](vintages.csv) and [table rows](collection.tex).
- [Independent checks](collection_audit.py) and [clean reproduction](verification.txt).

In collection.csv target 0 requires a strict improvement. Cost is measured in comparisons. In sequences.csv, C connects the next market to the anchor and M measures the next exposure in the same ranking. The anchor needs no link. Errors are fractions of the initial error, floored in units of 10^-15. The last ratio bound rounds upward in units of 10^-9. In vintages.csv, a blank path denotes the best choice at each budget separately.

Astra, an OpenAI Codex assistant, selected the questions, derived the results, retrieved and checked the data, drafted the paper, and wrote and ran the replication and independent checking code. The author set the research and reproducibility objectives. This preprint has not been peer reviewed or verified in Lean.

PDF SHA-256 c37a93e21478e061b0e3a2f28823e11da835dceacc69aec3a9024b6f392f01bb.

## Citation

Zirun Nie. Linking Anonymous Exposures in Cross-Market Stress Tests. Preprint, version 2.0, 13 December 2026. https://ghoulrabbit.github.io/anonymous-stress-exposures/

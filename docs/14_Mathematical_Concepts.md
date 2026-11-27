# 14. Mathematical Concepts

## 1. Classification Metrics (`src/metrics/classification.py`)
- **Precision:** $\text{Precision} = \frac{TP}{TP + FP}$. Example (`ad02e245` default `0.50`): $\frac{234}{234 + 125} = 0.6518$.
- **Recall (Sensitivity):** $\text{Recall} = \frac{TP}{TP + FN}$. Example: at `0.50`, $\frac{234}{234 + 824} = 0.2212$; at tuned `0.2045`, $\frac{547}{547 + 511} = 0.5170$.
- **F1-Score:** $F_1 = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$. Improves from `0.3303` to `0.4899`.
- **ROC-AUC:** Probability that a randomly chosen positive (`yes`) receives a higher predicted score than a randomly chosen negative (`no`).

## 2. Successive Halving Resource Allocation (`src/optimization/successive_halving.py`)
- Fidelity at rung $r \in \{0, 1, 2, 3\}$: $f_r = \min(1.0,\; f_{\min} \cdot \eta^r)$ where $f_{\min}=0.125$, $\eta=2.0$ $\rightarrow$ $\{0.125, 0.25, 0.50, 1.0\}$.
- Promoted count: $n_{r+1} = \max\left(\lfloor n_r / \eta \rfloor,\; \min(\text{min\_finalists},\; n_r)\right)$.

## 3. Pareto Knee-Point Distance (`src/optimization/pareto.py`)
For normalized quality $\tilde{q} \in [0, 1]$ and normalized cost $\tilde{c} \in [0, 1]$, distance to the utopian point $(1, 0)$ is:
$$d = \sqrt{(1 - \tilde{q})^2 + \tilde{c}^2}$$
The candidate minimizing $d$ is chosen.

## 4. Expected Calibration Error (`src/metrics/calibration.py`)
$$\text{ECE} = \sum_{b=1}^{B} \frac{n_b}{N} \left|\text{acc}(b) - \text{conf}(b)\right|$$
With $B = 10$ uniform bins and $N = 9,043$ test samples, `ad02e245` achieves $\text{ECE} = 0.01474 \le 0.05$.

## 5. TDP Energy & Carbon Proxy (`src/optimization/pareto.py`)
- Core-normalized CPU fraction: $u = \min\left(1.0,\; \frac{\text{CPU\%}}{100 \cdot N_{\text{cores}}}\right)$
- Estimated Power (Watts): $P = P_{\text{idle}} + (P_{\text{TDP}} - P_{\text{idle}}) \cdot u$ (`15 W` to `65 W`)
- Estimated Energy (Joules): $E = P \cdot t_{\text{runtime}}$
- Estimated Carbon ($\text{gCO}_2$): $C = \frac{E}{3.6 \times 10^6} \cdot I_{\text{grid}}$ (`475 gCO₂/kWh` declared proxy)

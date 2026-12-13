# EMAD：面向跨区域能源市场的自动做市商交易机制

**论文：Unlocking Liquidity in Cross-Regional Energy Markets with an Automated Market Maker-Based Exchange Mechanism**

作者：Hengdi Wang、Yebo Feng、Konglin Zhu、Lin Zhang、Jiahua Xu。

EMAD 面向跨区域能源交易中的流动性分散问题，将区域自动做市商的连续报价与能源交付约束结合。本项目按数学机制、方法实现、对比基线和实验图组织论文配套研究代码。

<p align="center">
  <a href="docs/assets/paper/figure-01.png">
    <img src="docs/assets/paper/figure-01.png" alt="论文图 1：区域能源市场、流动性池和物理／代币交付" width="480">
  </a>
</p>

**图 1：系统场景。** 每个区域维护本地池，买家可跨区域访问满足交付约束的能源；物理能源流与代币结算通过链下、链上两层协调。点击可查看完整原图。

> **项目范围。** 页面展示论文原图，并明确区分论文报告结果、独立适配实现与本地历史记录。逐图代码未经执行或验证；实验、测试与 CI 均保留为手动执行。原始方法图位于[方法文档](docs/METHOD.md)，实验图和代码位于[实验索引](docs/experiments/README.md)。

[English research overview](README.md) · [实现范围](docs/IMPLEMENTATION_STATUS.md) · [基线检索](docs/BASELINE_SOURCES.md) · [复现说明](docs/REPRODUCIBILITY.md)

> 本项目根据作者提供的论文重新编写，包含 EMAD、五个独立基线目录、统一实验接口和逐图文档。本次已扩充算法主体，但严格按作者要求仅编写源代码，没有运行代码、实验、测试、编译或静态检查；历史测试不适用于此次改动。原始实验数据和官方实现尚不齐全，不能宣称已复现全部实验。DA 的局部 Clarke-pivot 实现不等于原文改进 VCG/MTR，三相物理筛选也不等于完整的 ADMM 交流投资设计优化。

## 本次算法扩充

代码按机制职责拆分，较短的 `market.py` 负责统一入口，实际流程和求解器位于对应模块：

- **EMAD**：新增时隙状态机、多 LP 出资、用户与池账户、卖家收益托管、原子回滚、损耗账户、跨区域选择记录、退款和固定初始资产的反事实重放。
- **ODB**：新增有状态订单簿、撤单与改单、部分成交、GTC/IOC/FOK，以及包含启停、爬坡、最短开停机约束的多时段组合 MILP。
- **OA**：独立定义统一价格区间和流动性聚合策略，保留实际卖家节点与 LP 贡献归属。
- **DPN**：消费者凹效用最优响应、生产者和网络乘子更新、多类收敛残差、受约束的可行分配恢复。
- **DA**：联合福利分配、逐参与者移除的反事实优化、Clarke-pivot 支付、运营者收支与可选交易削减。
- **ADMM**：参与者局部近端问题、网络共识投影、过松弛、自适应罚参数、原始与对偶残差停止准则。

公共模块增加了资产转移账本、物理可行性重放、径向 OC-PF 和三相不平衡潮流后端。详细公式、接口、参数和模型边界见[算法实现指南](docs/ALGORITHM_IMPLEMENTATION.md)，配置示例见[expanded.json](experiments/configs/expanded.json)。本次没有生成任何实验结果图，文档继续使用论文原图。

## 研究背景

可再生能源、分布式储能和产消者的普及，使电力交易不再局限于少数大型发电主体与集中式消费者。不同地区同时出现富余电量和用电缺口，而局部交易市场往往受限于参与者数量、交易频率和流动性深度。如果买卖双方只能在本区域寻找对手方，可能出现一边弃电或低价上网、另一边高价购电的情况。

论文提出 Energy Market via AMM-based DEX，简称 EMAD。每个区域维护一个能源与货币的流动性池，用户可以利用自动做市商进行价格发现。卖家向所在区域的池提交能源承诺，买家可以跨区域选择交易池及实际供能卖家，在满足传输约束的前提下减少总付款。池内储备的变化形成价格变化，使交易价格能够反映供需关系。

EMAD 的核心在于把金融层面的流动性与物理层面的能源交付联系起来。交易需要考虑传输损耗、线路容量和电压等约束，能源代币不能简单等同于可以无损转移的金融资产。论文采用链上结算与链下计算相结合的架构：资产记录与交易结果属于结算层，潮流计算和匹配选择属于计算层。

## 方法模型与完整流程

<p align="center">
  <a href="docs/assets/paper/figure-03.png">
    <img src="docs/assets/paper/figure-03.png" alt="论文图 3：初始化、交易与结算三个阶段" width="900">
  </a>
</p>

**图 3：EMAD 方法架构。** 在每个时隙中，系统先初始化区域池，再进行卖家承诺与买家匹配，最后退还未成交部分并分配 LP 资产。[完整方法原图 1–4](docs/METHOD.md)。

### 变量、单位与状态

以 $i$ 表示区域池，$k$ 表示时隙内交易序号。区域上网电价与零售电价分别为 $p_i^{\mathrm{lo}}$、$p_i^{\mathrm{up}}$。真实储备 $E_{i,k}^{r},M_{i,k}^{r}$ 是可结算资产；虚拟储备 $E_i^{v},M_i^{v}$ 只用于构造集中流动性价格曲线，不能作为真实电量或现金分配。

| 符号 | 含义 |
|---|---|
| $X_{i,k},Y_{i,k}$ | 真实储备加虚拟储备之后的有效储备 |
| $L_i,K_{i,k}$ | 初始流动性参数、当前有效储备乘积 |
| $\tau$ | 手续费率，论文采用 0.003 |
| $d_b$ | 买家需要的净交付能源 |
| $\ell_{bs}$ | 从卖家 $s$ 向买家 $b$ 交付产生的损耗 |
| $e_{bs}=d_b+\ell_{bs}$ | 卖家需要提供的总能源 |
| $q_s^{\mathrm{rem}}$ | 卖家的剩余可用能源承诺 |
| $\Delta t$ | 时隙长度，能量通过 $e/\Delta t$ 转换为平均功率 |

代码统一采用 MWh 与货币/MWh。论文的 1 E-token = 1 kWh 对应 1 MWh = 1,000 E-token。讨论单个时隙时省略时间下标，但不同时间的电价和初始池状态不能默认相同。

### 第一阶段：确定价格区间并建立集中流动性

有效储备、当前乘积与池价格满足：

```math
\begin{aligned}
X_{i,k}&=E_{i,k}^{r}+E_i^{v},&
Y_{i,k}&=M_{i,k}^{r}+M_i^{v},\\
K_{i,k}&=X_{i,k}Y_{i,k},&
p_{i,k}&=\frac{Y_{i,k}}{X_{i,k}}.
\end{aligned}
```

依据论文公式 (9)–(10)，虚拟储备为

```math
E_i^{v}=\frac{L_i}{\sqrt{p_i^{\mathrm{up}}}},
\qquad
M_i^{v}=L_i\sqrt{p_i^{\mathrm{lo}}},
\qquad
K_{i,0}=L_i^2.
```

初始无手续费曲线上，价格 $p$ 对应的真实储备为

```math
E_i^{r}(p)=L_i\left(\frac{1}{\sqrt p}-\frac{1}{\sqrt{p_i^{\mathrm{up}}}}\right),
\qquad
M_i^{r}(p)=L_i\left(\sqrt p-\sqrt{p_i^{\mathrm{lo}}}\right).
```

因此，价格达到上界时真实能源储备耗尽，达到下界时真实货币储备耗尽。真实储备是否充足与虚拟储备大小是两回事；大虚拟储备不能替代真实供能。

为了让池在价格上涨、下降两个方向上可释放和吸收的能源量相同，初始平衡价格满足

```math
\frac{1}{\sqrt{p_i^{\mathrm{eq}}}}-\frac{1}{\sqrt{p_i^{\mathrm{up}}}}
=
\frac{1}{\sqrt{p_i^{\mathrm{lo}}}}-\frac{1}{\sqrt{p_i^{\mathrm{eq}}}}.
```

由此得到公式 (13)：

```math
p_i^{\mathrm{eq}}
=
\frac{4p_i^{\mathrm{lo}}p_i^{\mathrm{up}}}
{\left(\sqrt{p_i^{\mathrm{lo}}}+\sqrt{p_i^{\mathrm{up}}}\right)^2}.
```

给定 LP 投入的真实能源 $E_{i,0}^{r}$，可进一步确定

```math
L_i=
\frac{E_{i,0}^{r}}
{1/\sqrt{p_i^{\mathrm{eq}}}-1/\sqrt{p_i^{\mathrm{up}}}},
\qquad
M_{i,0}^{r}=L_i\left(\sqrt{p_i^{\mathrm{eq}}}-\sqrt{p_i^{\mathrm{lo}}}\right).
```

所有 LP 在同一初始价格下按比例加入流动性；若 LP $l$ 对应流动性贡献 $L_{il}$，其结算份额为 $c_{il}=L_{il}/\sum_j L_{ij}$。这将初始化存款比例与最终资产分配联系起来。

### 第二阶段：报价、手续费与跨区域匹配

**买入报价。** 从池中取出能源 $e$ 时，买家支付的基础金额和手续费分别为

```math
m_i^{\mathrm{buy}}(e)
=\frac{K_{i,k}}{X_{i,k}-e}-Y_{i,k}
=\frac{Y_{i,k}e}{X_{i,k}-e},
\qquad
F_i^{\mathrm{buy}}=\tau m_i^{\mathrm{buy}}(e).
```

相对于交易前池价格的无手续费滑点为

```math
\frac{\bar p_i^{\mathrm{buy}}-p_{i,k}}{p_{i,k}}
=\frac{e}{X_{i,k}-e},
\qquad
\bar p_i^{\mathrm{buy}}=\frac{m_i^{\mathrm{buy}}(e)}{e}.
```

对于相同交易量，更深的有效储备可以降低滑点，但报价仍需满足真实储备、价格上限和供能约束。

**卖出报价。** 卖家向本地池提交能源 $q$ 时，

```math
m_i^{\mathrm{sell}}(q)
=Y_{i,k}-\frac{K_{i,k}}{X_{i,k}+q}
=\frac{Y_{i,k}q}{X_{i,k}+q},
\qquad
F_i^{\mathrm{sell}}=\tau m_i^{\mathrm{sell}}(q).
```

卖家的实际净收入为 $m_i^{\mathrm{sell}}-F_i^{\mathrm{sell}}$。系统保存该承诺的原始数量、金额与手续费，以便在最终结算时按比例退回未执行部分。

**储备更新。** 按照公式 (20)、(24)：

```math
\begin{aligned}
\text{买入：}\quad E_{i,k+1}^{r}&=E_{i,k}^{r}-e,&
M_{i,k+1}^{r}&=M_{i,k}^{r}+m_i^{\mathrm{buy}}+F_i^{\mathrm{buy}},\\
\text{卖出：}\quad E_{i,k+1}^{r}&=E_{i,k}^{r}+q,&
M_{i,k+1}^{r}&=M_{i,k}^{r}-m_i^{\mathrm{sell}}+F_i^{\mathrm{sell}}.
\end{aligned}
```

手续费留存在真实货币储备中，所以交易后的有效乘积会增加。代码按当前储备重新计算 $K_{i,k}$，不会把初始化时的 $L_i^2$ 错误地当作所有含手续费交易之后仍不变的量。

**跨区域优化。** 买家实际需要从某一卖家承诺中取出的能源，以及对应总付款为

```math
e_{bs}=d_b+\ell_{bs},
\qquad
C_{bs}=m_{i(s)}^{\mathrm{buy}}(e_{bs})+F_{i(s)}^{\mathrm{buy}}(e_{bs}).
```

依据公式 (31)–(32)，系统选择总付款最小的可行卖家：

```math
\begin{aligned}
s^\star\in\arg\min_{s\in\mathcal S_b}\quad &C_{bs}\\
\mathrm{s.t.}\quad
&e_{bs}\le q_s^{\mathrm{rem}},\\
&\mathbf F_{\min}^{p}\le\mathbf F^{p}-\mathbf S_f\Delta\mathbf P_{bs}\le\mathbf F_{\max}^{p},\\
&\mathbf V_{\min}\le\mathbf V+\mathbf S_v\Delta\mathbf P_{bs}\le\mathbf V_{\max}.
\end{aligned}
```

灵敏度矩阵和功率变化的符号采用论文定义。实际实现还要求池内储备充足、交易后池价格处于区间内，且买家的含手续费及损耗总付款不超过其当地零售电价和限价：

```math
C_{bs}\le d_b\min\left(p_{\mathrm{home}(b)}^{\mathrm{up}},p_b^{\mathrm{limit}}\right).
```

**单笔订单不拆分。** 每个买单选择一个卖家和一个池；多个较小卖家的剩余量不会被拼接为一个 EMAD 买单。当前代码枚举候选卖家，不冒充论文附录中的对偶次梯度求解器。没有完整可行匹配时，需求进入未成交及电网兜底统计。

### 物理模型与损耗账户

论文公式 (25)–(29) 使用辅助变量计算潮流和电压，其核心固定点关系为

```math
\mathbf V
=\mathbf V_{\mathrm{ref}}
-\mathbf H_v\left(\mathbf r\odot\mathbf A_f(\mathbf P\oslash\mathbf V)\right)
-\mathbf H_v\left(\mathbf x\odot\mathbf A_f(\mathbf Q\oslash\mathbf V)\right).
```

其中，$\mathbf A_f$ 表示节点需求到馈线的映射，$\mathbf H_v$ 表示馈线到节点的路径关系，$\mathbf r,\mathbf x$ 分别为电阻和电抗，$\odot,\oslash$ 表示逐元素乘除。电压同时出现在等式两侧，因此需要迭代计算及明确的收敛条件，不能把一次线性计算等同于完成交流潮流求解。

代码提供独立 OC-PF 函数供调用者传入径向网络矩阵。市场默认后端采用 DC PTDF 与增量电阻损耗近似，没有复现完整网状 AC 潮流；默认电压也是标称值，除非另行提供电压灵敏度。此处明确区分论文模型与当前代码边界。

交付完成后，净需求计入买家，损耗则按公式 (21) 单独进入零账户：

```math
E_{\mathrm{zero}}^{k+1}=E_{\mathrm{zero}}^k+\ell_{bs}.
```

### 第三阶段：未成交承诺退回与 LP 结算

对原始承诺为 $q_s$ 的卖家，设最终售出量为 $q_s^{\mathrm{sold}}$，则

```math
r_s=q_s-q_s^{\mathrm{sold}},
\qquad
\theta_s=\frac{r_s}{q_s}.
```

按照公式 (35)，卖家收回 $r_s$ 能源，退回相同比例的原始货币收入，同时收回相同比例的手续费：

```math
E_s^{\mathrm{return}}=r_s,\qquad
M_s^{\mathrm{return}}=\theta_sM_s^{\mathrm{sell}},\qquad
F_s^{\mathrm{return}}=\theta_sF_s^{\mathrm{sell}}.
```

这一过程使用提交承诺时记录的金额，而不是按最终池价格重新交易。完成退回后的可分配资产为

```math
\begin{aligned}
E_i^{\mathrm{dist}}&=E_i^{r,\mathrm{end}}-\sum_sE_s^{\mathrm{return}},\\
M_i^{\mathrm{dist}}&=M_i^{r,\mathrm{end}}+\sum_s\left(M_s^{\mathrm{return}}-F_s^{\mathrm{return}}\right).
\end{aligned}
```

再依据 LP 份额分配：

```math
E_{il}^{\mathrm{left}}=c_{il}E_i^{\mathrm{dist}},
\qquad
M_{il}^{\mathrm{left}}=c_{il}M_i^{\mathrm{dist}}.
```

虚拟储备不参与分配，手续费已经包含在真实货币中，不能再重复支付。池在结算后关闭，下一个时隙重新初始化。

### 经济指标与实现对应关系

论文从买家、卖家和 LP 的外部选择机会成本出发定义效用。卖家效用需扣除上网机会成本、手续费和罚项；LP 效用比较最终真实资产与初始投入。当前 runner 的买家效用采用“净交付能源对应的零售支出减去实际总付款”的口径，完整复现需进一步与论文公式 (40) 中的含损耗能源记号对齐。

| 操作 | 关键输入／输出 | 代码位置 |
|---|---|---|
| 初始化 | 电价边界、LP 投入、平衡价格、虚拟储备 | <code>emad/pool.py</code> |
| 卖家提交 | 原始承诺、剩余能源、金额与手续费 | <code>emad/market.py</code> |
| 买家匹配 | 总付款、供能约束、线路和电压约束 | <code>emad/market.py</code>、<code>common/grid.py</code> |
| 潮流计算接口 | 径向网络矩阵、固定点电压计算 | <code>common/ocpf.py</code> |
| 结算 | 未成交退回、LP 剩余资产分配 | <code>ConcentratedPool.finalize</code> |
| 实验统计 | 能源量、效用、集中度与价格记录 | <code>common/metrics.py</code> |
| 原图对应代码 | 六张实验图、22 个子图的数据处理与绘图 | <code>experiments/figures/</code> |

上述流程说明金融储备与物理交付如何相互约束。真实部署还需要计量认证、预言机、签名和结算合约；这些服务不包含在当前 Python 研究实现中。

## 六种方法与独立文件夹

| 方法 | 文件夹 | 内容与范围 |
|---|---|---|
| EMAD | `emad/` | 集中流动性、跨区域原子匹配、损耗账户、卖家退款及 LP 结算 |
| ODB | `baselines/odb/` | 有状态价格—时间优先订单簿，以及需单独提供机组数据的多时段组合 MILP |
| OA | `baselines/oa/` | 将各区域流动性合并为单池，保留实际卖家物理位置 |
| DPN | `baselines/dpn/` | 受约束的凹效用响应、价格与网络乘子更新、残差和可行恢复 |
| DA | `baselines/da/` | 福利 LP、参与者外部性支付、预算核算及削减启发式；不是原文改进 VCG/MTR |
| ADMM | `baselines/admm/` | 局部近端求解、网络共识、自适应罚参数；不包含原始交流投资设计模型 |

五个基线均已主动检索对应论文并核对 DOI，同时通过 GitHub 检索可能的代码仓库。检索得到的相关项目不能直接认定为原作者代码，目前没有确认可直接纳入的官方实现。检索记录保存在 `docs/research/`，每个基线目录包含来源和差异说明。

## 论文实验设置

| 项目 | 论文报告配置 |
|---|---|
| 数据来源 | PyPSA-Eur |
| 日期 | 2019 年 7 月 10 日至 16 日 |
| 时间分辨率 | 1 小时，共 168 个时隙 |
| 用户数量 | 512 |
| 用户组成 | 192 个生产者、160 个消费者、160 个产消者 |
| 区域池 | 37 |
| 交易总数 | 论文报告 86,794 |
| 买单规模 | 均值 286 MWh，标准差 118 MWh |
| 卖单规模 | 均值 273 MWh，标准差 129 MWh |
| 电网 | 3,803 座变电站，7,072 条高压线路 |
| 线路容量均值 | 1,250 MVA |
| 电压范围 | 标称值 ±10% |
| 手续费 | 0.3% |
| 区块时间 | 模拟设置 12 秒 |
| 用户规模变化 | 0.5×、1×、1.5×、2× |

代码统一采用 MWh 和货币/MWh。论文规定 1 E-token 对应 1 kWh，因此 1 MWh 对应 1,000 E-token。这里实现的是浮点数经济仿真，不是生产级 ERC-20 代币。

原文还有需要确认的细节：512 × 168 = 86,016，与报告的 86,794 笔交易不同；用户到母线的映射、区域逐小时电价、LP 初始投入和随机种子均未提供。项目明确记录这些问题，不会擅自补造数据来让数字一致。

## 论文报告结果

所有实验原图均放在对应文档中，并附有独立代码：

| 论文图 | 原图与实验说明 | 实现代码 |
|---|---|---|
| 图 5(a–d) | [四种方法的成交分布](docs/experiments/figure05.md) | [figure05.py](experiments/figures/figure05.py) |
| 图 6(a–d) | [DA/ADMM、完成率和运行时间](docs/experiments/figure06.md) | [figure06.py](experiments/figures/figure06.py) |
| 图 7(a–d) | [用户规模、效用、HHI 和价格](docs/experiments/figure07.md) | [figure07.py](experiments/figures/figure07.py) |
| 图 8(a–b) | [价格操纵成本和供需响应](docs/experiments/figure08.md) | [figure08.py](experiments/figures/figure08.py) |
| 图 9(a–d) | [压力测试的效用和完成率](docs/experiments/figure09.md) | [figure09.py](experiments/figures/figure09.py) |
| 图 10(a–d) | [压力测试的价格变化](docs/experiments/figure10.md) | [figure10.py](experiments/figures/figure10.py) |

以下数值来自论文第 16 页图 6(c)，属于**论文报告值，而非本项目已经跑出的复现值**。

| 方法 | 订单能源完成率 |
|---|---:|
| EMAD | 86% |
| ADMM | 75% |
| DA | 70% |
| ODB | 62% |
| DPN | 57% |
| OA | 45% |

EMAD 相对最强基线增加 11 个百分点；若使用相对提升口径，则为约 14.7%。两种说法不能混用。

论文图 6(d) 报告的平均单次匹配时间分别为 1.21、1.37、1.64、1.98 秒，对应 0.5×、1×、1.5×、2× 用户规模。项目本地 runner 统计的是整个时隙清算时间，两者不是同一种计时口径。

论文还讨论买卖双方效用、市场集中度 HHI、价格离散性、价格操纵成本和供需响应。一些图只有归一化曲线而没有完整原始数值，因此首页进行定性说明，不编造具体结果表。

## 压力测试

| 场景 | 设置 |
|---|---|
| EDR | 需求 ×2 |
| DL | 需求 ×0.5 |
| GC | 供给 ×0.5 |
| RCA | 供给 ×2 |

默认演示把冲击施加于 R0 区域，其余区域保持不变。论文 EDR 描述存在“负荷下降”与“需求翻倍”的文字不一致，代码遵循明确给出的数值倍数 2，并保留解释。

## 安装与运行

```bash
git clone https://github.com/whd2002/EMAD-Energy-Market.git
cd EMAD-Energy-Market
python -m pip install -e ".[test]"
python -m experiments.run --users 48 --regions 4 --slots 4 --seed 42 --output results/runs/my-demo
```

运行压力测试：

```bash
python -m experiments.sweep --users 48 --regions 4 --slots 4 --seeds 7 42 2026 --output results/runs/my-sweep
```

读取自己的数据：

```bash
python -m experiments.run --data data/example --output results/runs/from-files
```

每个已完成的输出目录都会保护已有结果，重复运行请换一个目录。项目记录输入哈希、参数、种子、运行环境、逐时隙指标、逐笔交易及收敛诊断。

## 逐图代码与结果边界

`experiments/figures/figure05.py` 至 `figure10.py` 按照原论文对应图的全部子图编写数据处理和绘图逻辑，包括热力图、分组柱状图、折线图、箱线图、断轴和局部放大。输入数据格式及空表头模板位于 `data/paper_figures/`。原始数据缺失时不会自动生成模拟数值或反推不存在的实验样本。

以上命令仅作为未来手动使用的说明，本轮没有执行。此前运行过的合成数据数值文件保留为历史记录，自行生成的图已经删除。新逐图代码未经执行、测试或验证，之前的测试记录不代表本轮新增代码经过验证。

要完成论文级复现，仍需原始数据、明确的网络参数与评估口径，并补齐原始基线的完整算法。当前版本适合检查论文公式、开发实验数据管线和继续扩展研究，不适合直接宣称所有原文结论已被独立验证。

## 引用与授权

论文文件标注为提交给 Elsevier 的预印本。本项目不擅自声称论文已被接收或给 EMAD 添加不存在的 DOI。完整引文见 `references.bib` 与 `CITATION.cff`。

项目原创代码及配套仓库文档采用 [MIT 开源许可证](LICENSE)。论文原图不包含在软件的 MIT 授权范围内，仍保留原有版权；第三方论文、数据及其他单独授权材料遵循各自条款，详见 [NOTICE.md](NOTICE.md)。完整论文 PDF、账号密码和任何私密数据未放入项目。

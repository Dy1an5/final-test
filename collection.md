RLE-NOC:

1. gem5里已有的实现: xy, random_oblivious, west_first (三种路由算法, 动作表)
2. RL更新方式: Q-learning, SARSA, Expected SARSA (学习器, 怎么根据仿真结果调整选择)
  最终都是做同一件事: 学出一张Q表, 表里每个"注入率"对应三个动作的评分, 训练完选择每个注入率评分最高的路由

共同目标:

状态s: 注入率 (0.05 - 0.60, 共12个)
动作a: 三种路由之一
奖励r: 平均包延迟
Q[s][a]: 注入率s下选路由a分数

目的: 程序自己从仿真反馈里发现“低负载时选哪个、高负载时选哪个”，而不是人工写死固定路由。

Q(s,a) and Q(s',a')都不是现场算出来的,而是直接从Q表里读出来的的当前值,仿真只负责提供奖励r

Q表初始化: Q = defaultdict(lambda: np.zeros(3))
每个状态第一次被访问时,会自动得到[0,0,0],分别对应xy, random_oblivious, west_first三个动作

所以在第一次到达 0.05 时：

Q[0.05] = [0, 0, 0]
Q[0.10] = [0, 0, 0]   ← 还没有任何估计

以 Q-learning 第一轮为例：
1. 根据epsilon_greedy_probs(), 返回的概率数组应为[2/3, 1/6, 1/6], 大概率选动作a:xy
2. 仿真跑上面所选的路由, 跑一次 0.05 的gem5, 平均延迟15.590671
3. 得到奖励, r=-15.590671, 负延迟
4. 找Q(s',a'), s'=0.10, Q[0.10] = [0, 0, 0], max Q[0.10] = 0
5. 更新 Q[0.05][a] <- 0 + 0.01 * [-15.590671 + 0.999*0 - 0] = -0.1559

三者共用同一条更新公式:(alpha和gamma在三个脚本的注入都是一样的)
update_Q: Q(s,a) <- Q(s,a) + alpha * [r + gamma * 目标 - Q(s,a)]  gamma: 折扣因子,范围0到1,越接近1,越重视未来

# icn_gym.py:44
def update_Q(Qsa, Qsa_next, reward, alpha=0.01, gamma=0.9):
    return Qsa + (alpha * (reward + (gamma * Qsa_next) - Qsa))

区别: 目标怎么取
- Q-learning：不管下一步实际会选什么，直接取 max Q[s']，相当于假设“到了下一个注入率，我一定选最好的路由”。
- SARSA：现在就按 ε-greedy 在 s' 下选一个实际动作 a'，用 Q[s'][a']。这个 a' 会在下一次内层循环、也就是下一个注入率的仿真里真正执行。
- Expected SARSA：不押某一个 a'，而是把 s' 下三个动作的 Q 值按选择概率加权平均。

为什么项目要写三个

它们不是流水线，也不是三个一起投票；一次实验只运行其中一个，得到一张 Q 表和一条奖励曲线，然后互相比较：

- 哪种学习方法更快把 Q 值调整到合理方向；
- 哪种方法的奖励曲线更稳定；
- 同一套仿真数据下，三者最终选出的路由策略是否一致。

rl_QLearning_example.py / rl_sarsa_example.py / rl_expected_sarsa_example.py
        │  传 state、action、topology
        ▼
icn_gym.py: icn_routing_gym()   ← 分析入口，把 gem5 当黑盒
        │  启动仿真、读 stats
        ▼
extract_network_stats.py         ← 只当作“读 stats 的工具”
        │  network_stats.txt
        ▼
dicts（内存中的累计记录）
        │
        ├─ reward = -平均包延迟
        ├─ update_Q()
        └─ 输出 Tables / Rewards_Hist / Figures

解读outputs结构:train-20261127T154140Z-20194为例

1. figures/QL_xy_12_50_RLNOC.PNG: 学习曲线,结论所在
横轴:episode(1-50)
纵轴:reward, 负值, 每一轮12个注入率的负平均包延迟之和, 越接近0越好

分析: 

- ep1 = -9346，ep3 掉到 -12217（最差），ep5 以后基本在 -293 ~ -310，说明约 5 轮就收敛到接近最优。
- 偶尔掉点（ep13 约 -3457、ep25 约 -2963、ep38/40 约 -1742/-3158）是 ε-greedy 还在探索：epsilon = 1/(i_episode+1)，第 50 轮仍有约 2% 概率随机选动作，恰好选到差动作。
- 不要用最后一轮（ep50=-1466）代表训练效果，它正好撞上一次探索。看后段均值更合理：ep41–50 均值约 -415，ep31–50 均值约 -586，而 ep1–10 是 -3555。
- 平台值约 -293 对应 12 次仿真的平均包延迟约 24.4；单看纵轴 -12500~0 会把 -293 和 -300 的差别压扁，要比较细微差异就放大 y 轴。

2. Reward_Hist/Reward_history_qlearning_xy.csv
图的原始数字,和上图完全对应

3. Table/QL_xy_12_50.csv
每次仿真的明细表, 第一列是指标名, 后面600列 - 50 episode * 12 注入率, 按episode优先排列, 
9 个指标行: latency、flits_received、sim_seconds、injrate、throughput、action、episode、average_packet_latency、topology。
该表适合看"单个注入率延迟多少,策略选择了什么,吞吐量怎么样",而不是只看一条汇总reward.

4. 日志与单次仿真文件(排查时需要)
run.log: 完整运行日志
network_stats.txt 和 m5out/ :只保存最后一次仿真(episode 50, 注入率0.60)的gem5原始统计和配置
executed_script.py / executed_icn_gym.py：当时真正执行的代码快照
run.json：算法、episode 数、seed、启动时间
build-info.json：gem5 版本与构建信息

注意:
- 这是 seed=0 的单次运行，没有方差；三个算法之间的比较最好每个算法多跑几个 seed，再比较后段（如 ep31–50 或 ep41–50）均值，而不是最后一轮。
- reward 只反映延迟；如果要说“吞吐量更好/更差”，要另看 throughput、flits_received，高注入率下还要注意收包数下降（拒收/未完成）会让延迟看起来变好。
- 图中的掉点是探索造成的，不是训练失败；不要把它当成收敛后的性能。

分析sarsa和expected_sarsa:
两条线几乎重合,但是数据不是完全相同

原因: 1. expected_sarsa的目标就是sarsa目标的期望
Expected SARSA 只是把“下一步采样哪个动作”的随机性换成了期望，两者更新的期望方向相同，区别是 Expected SARSA 方差更小。训练后期探索率 ε = 1/(i_episode+1) 已经很小（第 10 轮约 0.1，最后一轮 0.02），98% 的情况下采样到的 a' 就是贪心动作；这时 Σ π·Q ≈ max Q，两个目标几乎一样。再加上学习率 α=0.01，每次 Q 只往目标挪 1%，所以 Q 表差异一直很小。

2. 种子, 随机数流, 脚本结构几乎完全一样
3. 三个脚本运行时,很多状态本就等价

可改实验设置:
- 多个 seed 取平均、看方差：Expected SARSA 的理论优势是降低方差，单条确定性曲线不一定更好；
- 提高探索率或放慢 ε 衰减，让下一步动作真的有随机性；
- 用随机流量 / 不同 gem5 seed，制造环境随机性；
- 在高注入率（路由选择真正影响延迟）下比较；
- 顺带修复两边共有的问题：update_Q(..., .01, epsilon) 把全局 epsilon（从 1.0 衰减到约 0.55）当成了 γ，默认的 0.9 从未生效。两边都有这个 bug，也会进一步压平差异。

对比论文差异:

- 固定gamma=0.9, alpha=0.01
- 注入率网格为0.05-0.40
- 多seed

按照论文设置gamma=0.9, 没有很大区别
在期望意义上，同一状态各动作的 Q 差值更新是：
Δ ← (1-α)Δ + α(r_a - r_b)
不含gamma, gamma只改变Q的绝对数值大小,但Q远没有收敛.

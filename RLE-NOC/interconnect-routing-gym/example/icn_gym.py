# -*- coding: utf-8 -*-
##
# Author: Tung Thanh Le
# ttungl@gmail.com
##

from extract_network_stats import Extract_Network
from collections import defaultdict, deque

import numpy as np
import random
import csv
import os

# featslist = ['sim_seconds','packets_injected::total', 'packets_received::total', 'average_packet_queueing_latency', \
#              'average_packet_network_latency', 'average_packet_latency', \
#              'flits_injected::total', 'flits_received::total', \
#              'average_flit_queueing_latency', 'average_flit_network_latency', \
#              'average_flit_latency', 'average_hops']

# 从gem5的m5out/stats.txt里要提取哪几个统计量的清单
# sim_seconds: 这次仿真模拟了多少秒, 算吞吐量时分母
# average_packet_latency: 平均数据包延迟, 奖励reward_f(), 也记录到CSV
# flits_received::total: 全网收到的flit总数, 算吞吐量时分子
featslist = ['sim_seconds', 'average_packet_latency', 'flits_received::total']

# synthetic_traffic = ['uniform_random', 'tornado', 'bit_complement', \
#                            'bit_reverse', 'bit_rotation', 'neighbor', \
#                             'shuffle', 'transpose']

path = '/home/tungthanhle/gem5/'
extnet = Extract_Network(path) # TL added 072520 # 自己写的一个统计读取器

# topologies = ["Mesh_XY", "Mesh_XY", "Mesh_westfirst"]
topologies = ["Mesh_XY", "Mesh_XY", "Mesh_XY"]
actions = ["xy", "random_oblivious", "west_first"]

a_size = len(actions) # space size of action
dicts = defaultdict(list)
# action_index = random.randint(0, 100)%3
# action = actions[action_index]

## hyperparameters
# alpha: learning rate.
# gamma: discount factor; [1.0; 0.9; 0.8]; the higher value, the less discounting.
# Max[Q(s/, A)] gives a maximum value of Q for all possible actions in the next state.
##

# Q表更新
def update_Q(Qsa, Qsa_next, reward, alpha = 0.01, gamma = 0.9):
	""" updates the action-value function estimate using the most recent time step """
	return Qsa + (alpha * (reward + (gamma * Qsa_next) - Qsa))

# ε-greedy 就是一句话：大多数时候按当前 Q 值选最好的动作，偶尔随机试一个别的动作。
# ε(epsilon):随机尝试的概率,通常是一个0到1之间的小数. greedy:贪心,选当前Q值最高的动作.
def epsilon_greedy_probs( Q_s, i_episode, eps = None): # Q_s: 某一状态的一行Q值, 例如Q[0.05]: [-0.1559, 0, 0], i_episode: 第几轮,用来计算探索率, eps: 可选,直接指定探索率,目前三个脚本都没有使用到
	""" obtains the action probabilities corresponding to epsilon-greedy policy """
	epsilon = 1.0 / (i_episode+1) # 计算探索率, 前期多探索(试试别的,收集新信息), 后期多利用(用已学到的经验)
	# eps在目前基本没用,未来可以自己设置探索率
	if eps is not None:
		epsilon = eps
	policy_s = np.ones(a_size) * epsilon / a_size
	policy_s[np.argmax(Q_s)] = 1 - epsilon + (epsilon / a_size)
	return abs(policy_s) #返回概率数组

def reward_f(d):
	"""最小化延迟的奖励函数"""
	return -round(float(d['average_packet_latency'][-1]), 2) ## mininize latency

def reward_uf(d):
	"""
    最大化吞吐量的奖励函数
    但是三个主脚本这里是注销的,默认实验使用的是延迟奖励
    """
	return round(throughput_f(d), 2) ## maximize throughput

def throughput_f(d): ## TL added 090620
	"""吞吐量 = 收到的 flit 数 × 16 字节/flit × 8 bit/字节 ÷ 仿真秒数 ÷ 10^9"""
	throughput = float(d["flits_received"][-1]) * 16.0 * 8.0 / float(d["sim_seconds"][-1]) / 1e+9
	return throughput # 单位是 Gbit/s, 这里16字节是代码假设的flit宽度, 是否与真实配置一致需要核对.

def latency_f(d): ## TL added 090620
	"""取最新延迟, 方便后面记录"""
	latency = float(d["average_packet_latency"][-1])
	return latency

def icn_routing_gym(ith_eps, injrate, action, topology): # ith_eps（第几轮）、injrate（注入率）、action（选哪种路由）、topology

    #拼gem5命令
	os_command = "/home/tungthanhle/gem5/build/NULL/gem5.debug \
	                /home/tungthanhle/gem5/configs/example/garnet_synth_traffic.py \
					--network=garnet2.0 \
					--num-cpus=64 \
					--num-dirs=64 \
					--topology={} \
					--mesh-rows=8 \
					--sim-cycles=20000 \
					--inj-vnet=0 \
					--injectionrate={:f} \
					--synthetic=uniform_random \
					--routing-algorithm={}".format(topology, injrate, action)
	## 'uniform_random', 'tornado', 'bit_complement', 'bit_reverse', 'bit_rotation', 'neighbor', 'shuffle', 'transpose'
	os.system(os_command)

    # 提取统计, 从 m5out/stats.txt 取3个量,写到 network_stats.txt. 这个文件每次都被覆盖一次, 只保留最新一次.
	extnet.parse_features(feat_list=featslist) # TL added 072420
	extnet.write_to_file() # TL added 072520

	# 读回内存
	with open(path + "interconnect-routing-gym/network_stats.txt", "r") as fd:
		for line in fd:
			key, val = line.split(" = ")
			val = val.strip()
			dicts[key].append(float(val))

	## for analysis ## TL added 090620
	# 追加元数据和派生指标
	dicts["injrate"].append(float(injrate))
	dicts["action"].append(action)
	dicts["topology"].append(topology)
	dicts["episode"].append(ith_eps)
	dicts["throughput"].append(throughput_f(dicts))
	dicts["latency"].append(latency_f(dicts))

	return dicts # dicts —— 不是这一次的结果，而是本进程内所有仿真的累计记录, 返回的是整个累计字典

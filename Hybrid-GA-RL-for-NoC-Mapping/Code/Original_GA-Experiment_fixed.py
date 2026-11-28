# Extracted from Code/Original_GA-Experiment.ipynb
# FIXED CROSSOVER VERSION: duplicate repair keeps first-occurrence positions.
# Code cells only; saved outputs are omitted.
# Cell numbers below are 0-based positions in the notebook (markdown cells included).
#
# Note: the notebook loads a relative CSV path (e.g. 'vopd.csv').
# The datasets in this repo live in Data_set/, so run this file from there
# or change file_path accordingly.

# %% Cell 0 (code)
import numpy as np
import pandas as pd
import math
import random
import time

# %% Cell 1 (markdown)
# # Change dataset file Here

# %% Cell 2 (code)
# Load the dataset
file_path = 'Data_set/vopd.csv'
df = pd.read_csv(file_path)

# %% Cell 3 (code)
# Define CoreGraph class
class CoreGraph:
    def __init__(self, cores, edges, bandwidths):
        self.cores = cores
        self.edges = edges
        self.bandwidths = bandwidths

    def get_bandwidth(self, core1, core2):
        try:
            index = self.edges.index((core1, core2))
            return self.bandwidths[index]
        except ValueError:
            return 0

# Define helper function to extract core graph information from the dataset
def initialize_core_graph(df):
    source_column = 'source'
    target_column = 'target'
    bandwidth_column = 'weight'

    cores = list(set(df[source_column]).union(set(df[target_column])))
    edges = list(zip(df[source_column], df[target_column]))
    bandwidths = list(df[bandwidth_column])

    core_graph = CoreGraph(cores, edges, bandwidths)
    return core_graph

# Initialize CoreGraph
core_graph = initialize_core_graph(df)

# Display the core graph details
print("Cores:", core_graph.cores)
print("Edges:", core_graph.edges)
print("Bandwidths:", core_graph.bandwidths)

# %% Cell 4 (code)
# Define helper functions to calculate coordinates and hops
def get_coordinates(router_id, X, Y):
    """Convert router ID to (x, y) coordinates."""
    return (router_id // X, router_id % X)

def get_hops(router1, router2):
    """Calculate the Manhattan distance (hops) between two routers."""
    x1, y1 = router1
    x2, y2 = router2
    return abs(x1 - x2) + abs(y1 - y2)

# %% Cell 5 (code)

def calculate_grid_dimensions(num_cores):
    """Calculate the grid dimensions (X, Y) for the given number of cores."""
    X = int(math.ceil(math.sqrt(num_cores)))
    Y = int(math.ceil(num_cores / X))
    return X, Y

# Calculate grid dimensions based on the highest core number in the dataset
def calculate_grid_size(df):
    source_column = 'source'
    target_column = 'target'

    highest_number = max(df[source_column].max(), df[target_column].max())
    num_cores = highest_number + 1  # Core numbers are 0-based, so add 1

    X, Y = calculate_grid_dimensions(num_cores)

    return highest_number, num_cores, X, Y

# Calculate the grid dimensions
highest_number, num_cores, X, Y = calculate_grid_size(df)

# Print grid dimensions
print(f"Highest Core Number: {highest_number}")
print(f"Number of Cores: {num_cores}")
print(f"Grid Dimensions: {X} x {Y}")

# %% Cell 6 (code)
def get_coordinates(router_id, X, Y):
    """Convert router ID to (x, y) coordinates."""
    return (router_id // X, router_id % X)

def verify_router_coordinates(mapping, X, Y):
    for router, core in enumerate(mapping):
        router_coords = get_coordinates(router, X, Y)
        print(f"Core: {core}, Router ID: {router}, Router Coordinates: {router_coords}")

# Test with a sample mapping array
sample_mapping_array = np.array([5, 6, 3, 4, 7, 8, 0, 1, 2])

# Verify router coordinates
verify_router_coordinates(sample_mapping_array, X, Y)

# %% Cell 7 (code)
def compute_communication_cost(mapping, core_graph, X, Y):
    """Compute the total communication cost for a given mapping."""
    cost = 0
    for (core1, core2) in core_graph.edges:
        # Get the router indices from the mapping array
        router_id1 = np.where(mapping == core1)[0][0]
        router_id2 = np.where(mapping == core2)[0][0]
        # Get the router coordinates
        router1 = get_coordinates(router_id1, X, Y)
        router2 = get_coordinates(router_id2, X, Y)
        # Calculate hops between the routers
        hops = get_hops(router1, router2)
        # Get the bandwidth for the edge
        bandwidth = core_graph.get_bandwidth(core1, core2)
        # Calculate the cost as hops * bandwidth
        cost += hops * bandwidth
    return cost

def evaluate_population(population, core_graph, X, Y):
    fitness_scores = []
    for mapping in population:
        cost = compute_communication_cost(mapping, core_graph, X, Y)
        fitness_scores.append(cost)
    return fitness_scores

# # Example usage
# population_ex = [np.array([0, 1, 2, 3, 4, 5, 6, 7, 8]), np.array([5, 6, 3, 4, 7, 8, 0, 1, 2])]
# fitness_scores_ex = evaluate_population(population_ex, core_graph, X, Y)

# # Print fitness scores
# for i, score in enumerate(fitness_scores_ex):
#     print(f"Individual {i}: Communication Cost = {score}")

# %% Cell 8 (code)
import numpy as np

def initialize_population(pop_size, num_routers):
    population = []
    for _ in range(pop_size):
        mapping = np.random.permutation(num_routers)
        population.append(mapping)
    return population

# %% Cell 9 (code)
# Define the population size and number of routers
pop_size = 50
num_routers = X*Y

# Initialize the population
population = initialize_population(pop_size, num_routers)

# Print the initialized population
for i, individual in enumerate(population):
    print(f"Individual {i}: {individual}")

# %% Cell 10 (code)
num_routers

# %% Cell 11 (code)
fitness_scores = evaluate_population(population, core_graph, X, Y)

# %% Cell 12 (code)
# Print fitness scores
for i, score in enumerate(fitness_scores):
    print(f"Individual {i}: Communication Cost = {score}")

# %% Cell 13 (code)


def tournament_selection(population, fitness_scores, tournament_size):
    """Perform tournament selection to choose one individual."""
    tournament = random.sample(range(len(population)), tournament_size)
    best_individual = min(tournament, key=lambda i: fitness_scores[i])
    return population[best_individual]

# %% Cell 14 (code)
# Define the tournament size
tournament_size = 3

# Perform tournament selection
selected_individual = tournament_selection(population, fitness_scores, tournament_size)

# Print the selected individual
print("Selected Individual:", selected_individual)

# %% Cell 15 (code)
selected_individual

# %% Cell 16 (code)
compute_communication_cost(selected_individual, core_graph, X, Y)

# %% Cell 17 (code)
def crossover(parent1, parent2):
    size = len(parent1)
    crossover_point = np.random.randint(1, size - 1)
    child1 = np.concatenate((parent1[:crossover_point], parent2[crossover_point:]))
    child2 = np.concatenate((parent2[:crossover_point], parent1[crossover_point:]))

    # Resolve duplicates in child1 while keeping the positions of the first
    # occurrence of each value. Duplicate positions are filled with the
    # values that are missing from the child.
    _, first_pos1 = np.unique(child1, return_index=True)
    duplicate_pos1 = np.setdiff1d(np.arange(size), first_pos1)
    missing1 = np.setdiff1d(np.arange(size), child1[first_pos1])
    child1[duplicate_pos1] = missing1

    # Same repair for child2.
    _, first_pos2 = np.unique(child2, return_index=True)
    duplicate_pos2 = np.setdiff1d(np.arange(size), first_pos2)
    missing2 = np.setdiff1d(np.arange(size), child2[first_pos2])
    child2[duplicate_pos2] = missing2

    return child1, child2

# %% Cell 18 (code)
# Example parent solutions
parent1 = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8])
parent2 = np.array([8, 7, 6, 5, 4, 3, 2, 1, 0])

# Perform crossover
child1, child2 = crossover(parent1, parent2)

# Print the resulting children
print("Child 1:", child1)
print("Child 2:", child2)

# %% Cell 19 (code)
# compute_communication_cost(child2, core_graph, X, Y)

# %% Cell 20 (code)
def mutate(mapping, mutation_rate=0.1):
    if np.random.rand() < mutation_rate:
        idx1, idx2 = np.random.choice(len(mapping), size=2, replace=False)
        mapping[idx1], mapping[idx2] = mapping[idx2], mapping[idx1]
    return mapping

# %% Cell 21 (code)
# Example mapping
mapping = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8])

# Perform mutation
mutated_mapping = mutate(mapping, mutation_rate=1)

# Print the mutated mapping
print("Mutated Mapping:", mutated_mapping)

# %% Cell 22 (code)

def run_genetic_algorithm(pop_size, grid_size, core_graph, X, Y, generations, tournament_size, mutation_rate):
    """Run the genetic algorithm with detailed debugging output and track best solutions per generation."""
    # Initialize population
    population = initialize_population(pop_size, grid_size)

    all_mappings = []
    all_costs = []
    best_mappings_per_gen = []
    best_costs_per_gen = []
    runtimes_per_gen = []

    for generation in range(generations):
        print(f"\nGeneration {generation}")

        # Record start time
        start_time = time.time()

        # Evaluate population
        fitness_scores = evaluate_population(population, core_graph, X, Y)

        # Store mappings and costs
        all_mappings.append(population.copy())
        all_costs.append(fitness_scores.copy())

        # Select the next generation
        new_population = []
        for _ in range(pop_size // 2):
            parent1 = tournament_selection(population, fitness_scores, tournament_size)
            parent2 = tournament_selection(population, fitness_scores, tournament_size)
            child1, child2 = crossover(parent1, parent2)
            child1 = mutate(child1, mutation_rate)
            child2 = mutate(child2, mutation_rate)
            new_population.append(child1)
            new_population.append(child2)

        # Evaluate new population
        new_fitness_scores = evaluate_population(new_population, core_graph, X, Y)

        # Combine old and new populations
        combined_population = population + new_population
        combined_fitness_scores = fitness_scores + new_fitness_scores

        # Select the best individuals to form the next generation
        sorted_indices = np.argsort(combined_fitness_scores)
        population = [combined_population[i] for i in sorted_indices[:pop_size]]
        fitness_scores = [combined_fitness_scores[i] for i in sorted_indices[:pop_size]]

        best_cost = min(fitness_scores)
        best_mapping = population[np.argmin(fitness_scores)]

        # Store best mapping and cost for this generation
        best_mappings_per_gen.append(best_mapping)
        best_costs_per_gen.append(best_cost)

        print(f"Best Cost This Generation: {best_cost}")

        # Record end time and calculate duration
        end_time = time.time()
        generation_runtime = end_time - start_time
        runtimes_per_gen.append(generation_runtime)
#         print(f"Runtime This Generation: {generation_runtime} seconds")

    # Final evaluation
    fitness_scores = evaluate_population(population, core_graph, X, Y)
    best_mapping = population[np.argmin(fitness_scores)]
    best_cost = min(fitness_scores)

    best_mappings_per_gen.append(best_mapping)
    best_costs_per_gen.append(best_cost)

    return best_mapping, best_cost, best_mappings_per_gen, best_costs_per_gen, runtimes_per_gen

# %% Cell 23 (markdown)
# # For run multiple trial

# %% Cell 24 (code)
# Example usage
highest_number, num_cores, X, Y = calculate_grid_size(df)
core_graph = initialize_core_graph(df)
pop_size = 200 # 种群大小
grid_size = X * Y
# original: generations = 1000
generations = 1000 # 代数
tournament_size = 4
mutation_rate = 0.5

# Variables to store results
best_costs = []
total_runtimes = []
all_best_costs_per_gen = []
convergence_points = []

# Run the genetic algorithm 10 times and record results
# original: for i in range(10):
for i in range(10):
    print(f"Run {i + 1}/10")


    best_mapping, best_cost, best_mappings_per_gen, best_costs_per_gen, runtimes_per_gen = run_genetic_algorithm(
        pop_size, grid_size, core_graph, X, Y, generations, tournament_size, mutation_rate
    )


    total_runtime = sum(runtimes_per_gen)

    best_costs.append(best_cost)
    total_runtimes.append(total_runtime)
    # Find convergence point
    min_index = best_costs_per_gen.index(min(best_costs_per_gen))
    convergence_points.append(min_index)
    all_best_costs_per_gen.append(best_costs_per_gen.copy())

# %% Cell 25 (code)
# Create a DataFrame
results_df = pd.DataFrame({
    'Best Cost': best_costs,
    'Total Runtime': total_runtimes,
    'Convergence Point': convergence_points
})

# %% Cell 26 (code)
results_df

# %% Cell 27 (code)
# Convert the list of lists to a DataFrame
df_all_cost = pd.DataFrame(all_best_costs_per_gen).transpose()
# Add headers
df_all_cost.columns = [f'Run {i+1}' for i in range(df_all_cost.shape[1])]

# %% Cell 28 (code)
df_all_cost[0:5]

# %% Cell 29 (code)
df_all_cost.shape

# %% Cell 30 (markdown)
# # Export to excel

# %% Cell 31 (code)
results_df.to_excel('Summary_Org_fixed.xlsx', index=False)

# %% Cell 32 (code)
df_all_cost.to_excel('rawdata_Org_fixed.xlsx', index=False)

# %% Cell 33 (code)

# %% Cell 34 (markdown)
# # For single run

# %% Cell 35 (code)
# # Example usage
# highest_number, num_cores, X, Y = calculate_grid_size(df)
# core_graph = initialize_core_graph(df)
# pop_size = 200
# grid_size = X * Y
# generations = 1000
# tournament_size = 4
# mutation_rate = 0.5

# best_mapping, best_cost, best_mappings_per_gen, best_costs_per_gen,runtimes_per_gen = run_genetic_algorithm(pop_size, grid_size, core_graph, X, Y, generations, tournament_size, mutation_rate)

# # Print the best mapping and cost
# print("Best Mapping:", best_mapping)
# print("Best Cost:", best_cost)
# # print("Best Mappings per Generation:", best_mappings_per_gen)
# # print("Best Costs per Generation:", best_costs_per_gen)

# %% Cell 36 (code)
min_index = best_costs_per_gen.index(min(best_costs_per_gen))

# %% Cell 37 (code)
min_index

# %% Cell 38 (code)
best_mappings_per_gen[min_index]

# %% Cell 39 (code)
best_cost

# %% Cell 40 (code)
best_mapping

# %% Cell 41 (code)
compute_communication_cost(best_mapping, core_graph, X, Y)

# %% Cell 42 (code)
best_costs_per_gen[min_index]

# %% Cell 43 (code)
sum(runtimes_per_gen)

# %% Cell 44 (code)
sum(runtimes_per_gen)/len(runtimes_per_gen)

# %% Cell 45 (code)
len(runtimes_per_gen)

# %% Cell 46 (code)
